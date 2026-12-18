"""Đi dây tự động bằng Freerouting, rồi phủ GND 2 mặt và khâu via.

Chạy bằng Python của KiCad sau build_board.py:
    "C:\\Users\\admin\\AppData\\Local\\Programs\\KiCad\\10.0\\bin\\python.exe" route_board.py

1. Xóa đường/via/vùng phủ cũ (giữ rule area), xuất build/board.dsn
2. java -jar tools/freerouting-2.6.0.jar -de board.dsn -do board.ses (không GUI)
3. Nạp board.ses, thêm vùng GND F.Cu + B.Cu, khâu via GND theo lưới, fill, lưu.
"""
import json
import os
import re
import shutil
import subprocess
import sys

import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import variant as VAR  # noqa: E402  (--1layer: bản 1 lớp)

HW, PCB_DIR, BOARD, BUILD = VAR.HW, VAR.PCB_DIR, VAR.BOARD, VAR.BUILD
JAR = os.path.join(PCB_DIR, "tools", "freerouting-2.6.0.jar")
OX, OY, W, H = 100.0, 100.0, 90.0, 70.0

ZONE_CLEARANCE = 0.4 if VAR.ONE_LAYER else 0.3   # khe phủ đồng tới đồng khác net
ZONE_MIN_W = 0.5 if VAR.ONE_LAYER else 0.3       # > luật bề rộng nối tối thiểu: bỏ eo đồng hẹp
STITCH_PITCH = 6.0       # lưới via khâu GND (mm), chỉ bản 2 lớp
VIA_D, VIA_DRILL = VAR.VIA_D, VAR.VIA_DRILL

# Bản 1 lớp: F.Cu = dây nối hàn tay. Freerouting vẫn được dùng F.Cu nhưng đắt gấp
# nhiều lần B.Cu, via (= 2 lỗ dây nối) cũng đắt -> ít dây nối nhất có thể.
# Chi phí được điền theo từng bước trong freeroute().
AUTOROUTE_1L = """    (autoroute_settings
      (fanout off) (autoroute on) (postroute on) (vias on)
      (via_costs {via}) (plane_via_costs 5) (start_ripup_costs 100)
      (layer_rule F.Cu (active on) (preferred_direction horizontal)
        (preferred_direction_trace_costs {top}) (against_preferred_direction_trace_costs {top}))
      (layer_rule B.Cu (active on) (preferred_direction vertical)
        (preferred_direction_trace_costs 1.0) (against_preferred_direction_trace_costs 1.0))
    )
"""


def mm(v):
    return P.FromMM(v)


def V(x, y):
    return P.VECTOR2I(mm(OX + x), mm(OY + y))


def strip(board):
    for t in list(board.GetTracks()):
        board.Remove(t)
    for z in list(board.Zones()):
        if not z.GetIsRuleArea():
            board.Remove(z)


# Các hàm dọn dưới đây dùng chung 1 danh sách `items` lấy từ board.GetTracks() MỘT lần:
# sau board.Remove(), pcbnew 10 có lúc trả GetTracks() về SwigPyObject không lặp được.
def _remove(board, items, t):
    board.Remove(t)
    items.remove(t)


def dedupe(board, items):
    """Sau khi nạp SES, bỏ bản sao trùng (nếu có dây/via khóa sẵn trước khi route)."""
    def key(t):
        a, b = (t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)
        return (t.GetClass(), t.GetLayer() if t.GetClass() == "PCB_TRACK" else -1,
                t.GetNetCode(), min(a, b), max(a, b))
    seen = {}
    n = 0
    for t in sorted(items, key=lambda t: not t.IsLocked()):   # đã khóa đứng trước
        k = key(t)
        if k in seen:
            _remove(board, items, t)
            n += 1
        else:
            seen[k] = t
    return n


def merge_tiny(board, items, lim=0.1):
    """Gộp đoạn dây < lim mm (Freerouting hay để lại khi nối chữ T) vào đoạn kề."""
    n = 0
    for t in [t for t in items if t.GetClass() == "PCB_TRACK" and not t.IsLocked()]:
        if P.ToMM(t.GetLength()) >= lim:
            continue
        a, b = t.GetStart(), t.GetEnd()
        for o in items:
            if (o is t or o.GetClass() != "PCB_TRACK" or o.IsLocked()
                    or o.GetNetCode() != t.GetNetCode() or o.GetLayer() != t.GetLayer()):
                continue
            if o.GetStart() == b:
                o.SetStart(a)
            elif o.GetEnd() == b:
                o.SetEnd(a)
            else:
                continue
            _remove(board, items, t)
            n += 1
            break
    return n


def _drop_top_pad_shapes(txt):
    """Bỏ hình F.Cu trong padstack của chân linh kiện (giữ nguyên padstack via).

    Mạch 1 mặt: chân linh kiện chỉ hàn ở mặt dưới. Không có hình F.Cu thì Freerouting
    không nối được dây mặt trên vào chân -> dây mặt trên (dây nối) luôn có lỗ riêng."""
    out, i = [], 0
    while True:
        j = txt.find("(padstack ", i)
        if j < 0:
            out.append(txt[i:])
            return "".join(out)
        out.append(txt[i:j])
        depth, k = 0, j
        while True:
            depth += {"(": 1, ")": -1}.get(txt[k], 0)
            k += 1
            if depth == 0:
                break
        block = txt[j:k]
        if "Via[" not in block.split("\n", 1)[0]:
            lines = block.split("\n")
            keep, skip = [], 0
            for ln in lines:
                if skip == 0 and ln.strip().startswith("(shape") and " F.Cu" in ln:
                    skip = ln.count("(") - ln.count(")")
                    continue
                if skip > 0:
                    skip += ln.count("(") - ln.count(")")
                    continue
                keep.append(ln)
            block = "\n".join(keep)
        out.append(block)
        i = k


def _top_pad_keepouts(board, margin=0.35):
    """Vùng cấm F.Cu phủ lên mọi pad xuyên lỗ (thay cho hình F.Cu đã bỏ)."""
    ko = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetAttribute() != P.PAD_ATTRIB_PTH:
                continue
            bb = pad.GetBoundingBox()
            x1, x2 = P.ToMM(bb.GetLeft()) - margin, P.ToMM(bb.GetRight()) + margin
            y1, y2 = P.ToMM(bb.GetTop()) - margin, P.ToMM(bb.GetBottom()) + margin
            pts = "  ".join(f"{x * 1000:.0f} {-y * 1000:.0f}" for x, y in
                            ((x1, y1), (x2, y1), (x2, y2), (x1, y2)))
            ko.append(f'    (keepout "" (polygon F.Cu 0  {pts}))\n')
    return "".join(ko)


def _ses_score(path, log):
    """Chấm 1 kết quả Freerouting: (chưa nối, số dây mảnh hơn luật, số via, dài dây F.Cu mm)."""
    txt = open(path, encoding="utf-8").read()
    m = re.search(r"\(resolution um (\d+)\)", txt)
    unit = 1000.0 * (int(m.group(1)) if m else 1)
    unr = re.findall(r"\((\d+) unrouted", log)
    thin = sum(1 for w in re.findall(r"\(path [FB]\.Cu (\d+)", txt) if int(w) / unit < VAR.TRACK_SIG - 1e-3)
    top = 0.0
    for pm in re.finditer(r"\(path F\.Cu \d+((?:\s+-?\d+)+)\s*\)", txt):
        v = [int(x) for x in pm.group(1).split()]
        pts = list(zip(v[0::2], v[1::2]))
        top += sum(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 for (x1, y1), (x2, y2) in zip(pts, pts[1:])) / unit
    return (int(unr[-1]) if unr else 99, thin, len(re.findall(r"\(via ", txt)), round(top, 1))


def _dsn(board, tag):
    """Xuất DSN của board và chỉnh chung cho Freerouting. Trả về nội dung DSN."""
    os.makedirs(BUILD, exist_ok=True)
    dsn = os.path.join(BUILD, f"{tag}.dsn")
    if not P.ExportSpecctraDSN(board, dsn):
        raise SystemExit("Xuất DSN thất bại")
    # Freerouting làm tròn hình học nên đôi khi để khe 0.196 mm < 0.2 mm. Cho nó
    # dùng khe rộng hơn 0.02 mm (biên an toàn); DRC của KiCad vẫn kiểm theo luật gốc.
    with open(dsn, encoding="utf-8") as f:
        txt = f.read()
    txt = re.sub(r"\(clearance (\d+)\)", lambda m: f"(clearance {int(m.group(1)) + 20})", txt)
    if VAR.ONE_LAYER:
        txt = _drop_top_pad_shapes(txt)
        # đặt cuối khối (structure ...): layer_rule tham chiếu tên lớp đã khai báo ở trên
        txt = txt.replace("  )\n  (placement", _top_pad_keepouts(board) + "@AUTOROUTE@  )\n  (placement", 1)
    return txt


def _route(txt, tag, top_cost=None, via_cost=None, threads=4):
    """Chạy Freerouting trên nội dung DSN. Trả về (log, đường dẫn .ses)."""
    if VAR.ONE_LAYER:
        txt = txt.replace("@AUTOROUTE@", AUTOROUTE_1L.format(top=top_cost, via=via_cost))
    dsn = os.path.join(BUILD, f"{tag}.dsn")
    ses = os.path.join(BUILD, f"{tag}.ses")
    with open(dsn, "w", encoding="utf-8") as f:
        f.write(txt)
    if os.path.exists(ses):
        os.remove(ses)
    cmd = ["java", "-jar", JAR, "-de", dsn, "-do", ses, "-mp", "100", "-mt", str(threads),
           "--gui.enabled=false"]
    print("Chạy:", " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1500, cwd=BUILD)
    log = r.stdout + "\n" + r.stderr
    with open(os.path.join(BUILD, f"freerouting_{tag}.log"), "w", encoding="utf-8") as f:
        f.write(log)
    if not os.path.exists(ses):
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit("Freerouting không tạo ra file .ses")
    return log, ses


def _import(board, ses):
    if not P.ImportSpecctraSES(board, ses):
        raise SystemExit("Nạp SES thất bại")


# Bước B của bản 1 lớp: (chi phí dây mặt trên, chi phí via). Via đắt -> ít dây nối;
# dây nối là dây bọc giữa 2 lỗ nên đường vẽ dài cũng không sao.
STAGE_B_COSTS = [(20.0, 2000), (5.0, 1000), (10.0, 400), (40.0, 400), (3.0, 200)]
ROUNDS_1L = 3        # số vòng (A + B) tối đa nếu chưa có ứng viên nào đạt DRC


def drop_dangling(board, items, pads):
    """Xóa đoạn dây cụt (một đầu không chạm pad/via/dây cùng net) Freerouting đôi khi để
    lại; lặp tới khi hết. Kiểm bằng hình học vì GetConnectivity() của pcbnew 10 cũng
    mất kiểu sau Remove()."""
    n = 0
    while True:
        segs = [t for t in items if t.GetClass() == "PCB_TRACK"]
        vias = [t for t in items if t.GetClass() == "PCB_VIA"]

        def joined(t, e):
            net, lay = t.GetNetCode(), t.GetLayer()
            return (any(v.GetNetCode() == net and v.HitTest(e) for v in vias)
                    or any(o is not t and o.GetNetCode() == net and o.GetLayer() == lay
                           and o.HitTest(e, 0) for o in segs)
                    or any(p.GetNetCode() == net and p.IsOnLayer(lay) and p.HitTest(e) for p in pads))
        dead = [t for t in segs if not (joined(t, t.GetStart()) and joined(t, t.GetEnd()))]
        if not dead:
            return n
        for t in dead:
            _remove(board, items, t)
        n += len(dead)


def freeroute(board, rnd=0):
    """2 lớp: đi dây (board.ses), trả về []. 1 lớp: trả về danh sách ứng viên
    (tên, file SES, log, board để nạp SES lên)."""
    if not VAR.ONE_LAYER:
        _route(_dsn(board, "board"), "board")
        return []
    # Bản 1 lớp, 2 bước:
    #  A. mặt trên đắt tới mức Freerouting không dùng: đi hết những gì đi được ở mặt dưới;
    #  B. từ kết quả A, cho phép mặt trên (= dây nối) để nối nốt phần còn lại, thử vài mức
    #     chi phí. (Khóa dây của A trước bước B đã thử: kết quả y hệt, nên bỏ.)
    # Freerouting đếm cả GND là "chưa nối" dù vùng phủ GND sẽ nối nó, nên không chọn ở
    # đây: main() hoàn thiện từng ứng viên rồi chấm bằng DRC.
    # Vòng 1 chạy 1 luồng (lặp lại được); vòng sau 4 luồng để Freerouting ra kết quả khác.
    th = 1 if rnd == 0 else 4
    clean = os.path.join(BUILD, "unrouted.kicad_pcb")
    # Ứng viên dự phòng: đi 1 bước, mặt trên rẻ hơn -> luôn đi đủ nhưng nhiều dây nối hơn.
    log, ses = _route(_dsn(board, f"board_D{rnd}"), f"board_D{rnd}", top_cost=40.0,
                      via_cost=400, threads=4)
    out = [(f"vòng {rnd + 1}, 1 bước 40/400", ses, log, clean)]
    log, ses = _route(_dsn(board, f"board_A{rnd}"), f"board_A{rnd}", top_cost=1000.0,
                      via_cost=400, threads=th)
    unr = re.findall(r"\((\d+) unrouted", log)
    print(f"  vòng {rnd + 1}, bước A (chỉ mặt dưới): Freerouting báo {unr[-1] if unr else '?'} "
          "đường chưa nối")
    _import(board, ses)
    base = _dsn(board, f"board_B{rnd}")
    for k, (top, via) in enumerate(STAGE_B_COSTS):
        log, ses = _route(base, f"board_B{rnd}_{k}", top_cost=top, via_cost=via, threads=th)
        out.append((f"vòng {rnd + 1}, chi phí {top:g}/{via}", ses, log, clean))
    return out


def gnd_zone(board, layer, gnd):
    z = P.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(gnd)
    z.SetZoneName(f"GND_{'TOP' if layer == P.F_Cu else 'BOT'}")
    z.SetLocalClearance(mm(ZONE_CLEARANCE))
    z.SetMinThickness(mm(ZONE_MIN_W))
    # 1 lớp: nối pad GND thẳng vào vùng phủ (nan nhiệt dễ bị cụt thành đảo khi khe rộng 0.4)
    z.SetPadConnection(P.ZONE_CONNECTION_FULL if VAR.ONE_LAYER else P.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.5))
    z.SetThermalReliefSpokeWidth(mm(0.5))
    # Lần fill đầu giữ cả đảo để via khâu có thể "cứu" đảo (vd. dưới module ESP32);
    # sau khi khâu xong mới bật xóa đảo — không để lại đồng trôi nổi.
    z.SetIslandRemovalMode(P.ISLAND_REMOVAL_MODE_NEVER)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((0, 0), (W, 0), (W, H), (0, H)):
        o.Append(mm(OX + x), mm(OY + y))
    board.Add(z)
    return z


def fill(board):
    P.ZONE_FILLER(board).Fill(board.Zones())


def stitch(board, zones, gnd):
    """Đặt via GND ở các điểm lưới nằm sâu trong vùng phủ của CẢ 2 lớp."""
    r = VIA_D / 2 + 0.2                         # bán kính kiểm tra quanh tâm via
    ring = [(0, 0), (r, 0), (-r, 0), (0, r), (0, -r), (r * .7, r * .7), (-r * .7, r * .7),
            (r * .7, -r * .7), (-r * .7, -r * .7)]
    polys = [z.GetFilledPolysList(z.GetLayer()) for z in zones]
    n = 0
    y = 3.0
    while y < H - 2.0:
        x = 3.0
        while x < W - 2.0:
            if all(p.Contains(V(x + dx, y + dy)) for p in polys for dx, dy in ring):
                v = P.PCB_VIA(board)
                v.SetPosition(V(x, y))
                v.SetWidth(mm(VIA_D))
                v.SetDrill(mm(VIA_DRILL))
                v.SetNet(gnd)
                board.Add(v)
                n += 1
            x += STITCH_PITCH
        y += STITCH_PITCH
    return n


def cleanup(board):
    """Dọn dây trùng / quá ngắn / cụt sau khi nạp SES. Trả về số phần tử đã xóa."""
    # lấy mọi danh sách TRƯỚC lần Remove() đầu tiên (sau đó GetFootprints() có thể crash)
    items = list(board.GetTracks())
    pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
    return dedupe(board, items) + merge_tiny(board, items) + drop_dangling(board, items, pads)


def pour(board):
    """Phủ GND (+ khâu via ở bản 2 lớp), đổ đồng. Trả về số via khâu."""
    gnd = board.FindNet("GND")
    # Bản 1 lớp: chỉ phủ GND mặt dưới (mặt trên không có đồng)
    zones = ([] if VAR.ONE_LAYER else [gnd_zone(board, P.F_Cu, gnd)]) + [gnd_zone(board, P.B_Cu, gnd)]
    fill(board)
    n = 0 if VAR.ONE_LAYER else stitch(board, zones, gnd)
    for z in zones:
        z.SetIslandRemovalMode(P.ISLAND_REMOVAL_MODE_ALWAYS)
    fill(board)
    return n


# pcbnew 10: sau board.Remove(), API của board đang mở hỏng dần (GetTracks/Zones/
# GetConnectivity trả SwigPyObject hoặc truy cập bộ nhớ sai). Vì vậy mỗi bước có xóa được
# chạy trong tiến trình con riêng và lưu ra file; bước sau nạp lại file sạch.
def _child(*args):
    r = subprocess.run([sys.executable, "-X", "faulthandler", os.path.abspath(__file__)]
                       + (["--1layer"] if VAR.ONE_LAYER else []) + list(args),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-2000:])
        raise SystemExit(f"Tiến trình con lỗi: {args[0]}")
    return r.stdout


def finish_file(pcb_in, ses, out):
    """--finish: board + SES -> dọn dây -> lưu out (chưa phủ đồng)."""
    board = P.LoadBoard(pcb_in)
    _import(board, ses)
    d = cleanup(board)
    P.SaveBoard(out, board)
    if d:
        print(f"Dọn {d} dây/via trùng, quá ngắn hoặc cụt sau khi nạp SES")


def pour_file(pcb):
    """--pour: nạp board đã đi dây, phủ đồng, lưu đè."""
    board = P.LoadBoard(pcb)
    n = pour(board)
    P.SaveBoard(pcb, board)
    print(f"STITCH {n}")


CLI = r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"


def drc_score(pcb):
    """(lỗi DRC + chưa nối) của 1 file board, bằng kicad-cli. Bỏ qua cảnh báo thư viện
    footprint (file ứng viên nằm trong build/, không có bảng thư viện bên cạnh)."""
    shutil.copyfile(VAR.PRO, pcb[:-len(".kicad_pcb")] + ".kicad_pro")   # cùng luật thiết kế
    js = pcb[:-len(".kicad_pcb")] + "_drc.json"
    env = dict(os.environ, KICAD_CONFIG_HOME=os.path.join(PCB_DIR, "tools", "kicad_config"))
    subprocess.run([CLI, "pcb", "drc", "--severity-all", "--format", "json", "-o", js, pcb],
                   env=env, capture_output=True, check=False)
    d = json.load(open(js, encoding="utf-8"))
    viol = [v for v in d.get("violations", []) if not v["type"].startswith("lib_footprint")]
    return len(viol) + len(d.get("unconnected_items", []))


def main():
    if "--finish" in sys.argv:
        k = sys.argv.index("--finish")
        return finish_file(*sys.argv[k + 1:k + 4])
    if "--pour" in sys.argv:
        return pour_file(sys.argv[sys.argv.index("--pour") + 1])
    board = P.LoadBoard(BOARD)
    strip(board)
    os.makedirs(BUILD, exist_ok=True)
    clean = os.path.join(BUILD, "unrouted.kicad_pcb")
    P.SaveBoard(clean, board)
    best = None
    for rnd in range(ROUNDS_1L if VAR.ONE_LAYER else 1):
        if rnd:
            board = P.LoadBoard(clean)     # vòng mới: bắt đầu lại từ board chưa đi dây
        cands = freeroute(board, rnd)
        if not VAR.ONE_LAYER:
            cands = [("2 lớp", os.path.join(BUILD, "board.ses"), "", clean)]
        for i, (name, ses, log, pcb_in) in enumerate(cands):
            out = os.path.join(BUILD, f"cand{rnd}_{i}.kicad_pcb")
            msg = _child("--finish", pcb_in, ses, out)
            n = int(re.search(r"STITCH (\d+)", _child("--pour", out)).group(1))
            if not VAR.ONE_LAYER:
                print(msg.strip())
                best = (None, out, name, n)
                break
            # Chấm: (lỗi DRC + chưa nối, dây mảnh, số lỗ dây nối, dài dây nối)
            sc = (drc_score(out),) + _ses_score(ses, log)[1:]
            print(f"  {name}: lỗi+chưa nối {sc[0]}, dây mảnh {sc[1]}, "
                  f"{sc[2]} lỗ dây nối, {sc[3]:.0f} mm")
            if best is None or sc < best[0]:
                best = (sc, out, name, n)
        if not VAR.ONE_LAYER or not (best[0][0] or best[0][1]):
            break
    if VAR.ONE_LAYER:
        if best[0][0] or best[0][1]:
            raise SystemExit("Không có kết quả đi đủ dây đúng luật")
        print(f"  chọn: {best[2]}")
    shutil.copyfile(best[1], BOARD)
    txt = open(BOARD, encoding="utf-8").read()
    n_seg, n_via = len(re.findall(r"^\t\(segment", txt, re.M)), len(re.findall(r"^\t\(via", txt, re.M))
    print(f"Xong: {n_seg} đoạn dây, {n_via} via (trong đó {best[3]} via khâu GND)")


if __name__ == "__main__":
    main()
