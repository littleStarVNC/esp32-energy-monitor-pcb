"""Xuất file tự làm mạch 1 lớp (ủi nhiệt / phơi sáng) cho bản pcb/hardware_1layer.

Chạy bằng Python của KiCad, sau build_board.py / route_board.py / check_board.py --1layer:
    "C:\\Users\\admin\\AppData\\Local\\Programs\\KiCad\\10.0\\bin\\python.exe" make_fab_1layer.py

Ghi vào pcb/fab_1layer/:
- *_dong_mat_duoi_1to1.pdf   đồng B.Cu + viền, đen trắng, KHÔNG lật (đúng chiều để ủi nhiệt /
                             phơi sáng mặt dưới), tâm lỗ là chấm nhỏ để mũi khoan tự định tâm
- *_huong_dan_mat_tren.pdf   mặt linh kiện: lụa + dây nối (F.Cu) + nhãn W1..Wn, để cắm linh kiện
- *_lua_mat_tren_in_nguoc.pdf lụa mặt trên đã lật, nếu muốn ủi cả lớp chữ
- *_day_noi.csv              danh sách dây nối: lỗ đầu/cuối, net, chiều dài thẳng
- *_khoan.drl + *_khoan_map.pdf, *_gerber_1lop.zip (nếu muốn đặt nhà mạch làm 1 lớp)
Nhãn W1..Wn được ghi vào lớp F.Fab của board (không ảnh hưởng đồng/DRC).
"""
import collections
import csv
import math
import os
import re
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if "--1layer" not in sys.argv:
    sys.argv.append("--1layer")
import variant as VAR  # noqa: E402

import pcbnew as P  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PCB_DIR, BOARD, NAME = VAR.PCB_DIR, VAR.BOARD, VAR.NAME
FAB = os.path.join(PCB_DIR, "fab_1layer")
GERB = os.path.join(FAB, "gerber")
CLI = r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
ENV = dict(os.environ, KICAD_CONFIG_HOME=os.path.join(PCB_DIR, "tools", "kicad_config"))
OX, OY = 100.0, 100.0


def cli(*args):
    r = subprocess.run([CLI, *args], env=ENV, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        raise SystemExit("kicad-cli lỗi: " + " ".join(args[:3]))


def _order(segs, holes):
    """Xếp lỗ theo đường đi của dây (đầu -> cuối). Trả về (lỗ, có rẽ nhánh không)."""
    adj = collections.defaultdict(set)
    for t in segs:
        a, b = (t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)
        adj[a].add(b)
        adj[b].add(a)
    if max(len(v) for v in adj.values()) > 2:
        holes = sorted(holes, key=lambda v: (v.GetPosition().x, v.GetPosition().y))
        return holes, True
    pos = {(v.GetPosition().x, v.GetPosition().y): v for v in holes}
    start = next((q for q in pos if len(adj[q]) == 1), next(iter(pos)))
    seq, prev, cur = [], None, start
    while cur is not None:
        if cur in pos:
            seq.append(pos[cur])
        nxt = [q for q in adj[cur] if q != prev]
        prev, cur = cur, (nxt[0] if nxt else None)
    return seq, False


def jumpers(board):
    """Gom các đoạn F.Cu nối nhau thành dây nối; trả về list
    (net, [lỗ theo thứ tự dây], dài vẽ mm, [đoạn], rẽ nhánh?)."""
    segs = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetLayer() == P.F_Cu]
    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    par = list(range(len(segs)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    seen = {}
    for i, t in enumerate(segs):
        for q in ((t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)):
            if q in seen:
                par[find(i)] = find(seen[q])
            else:
                seen[q] = i
    groups = collections.defaultdict(list)
    for i in range(len(segs)):
        groups[find(i)].append(segs[i])
    out = []
    for g in groups.values():
        ends = {(t.GetStart().x, t.GetStart().y) for t in g} | {(t.GetEnd().x, t.GetEnd().y) for t in g}
        holes = [v for v in vias if (v.GetPosition().x, v.GetPosition().y) in ends]
        holes, branch = _order(g, holes)
        out.append((g[0].GetNetname(), holes, sum(P.ToMM(t.GetLength()) for t in g), g, branch))
    # đánh số trái -> phải, trên -> dưới theo lỗ đầu
    out.sort(key=lambda j: (round(P.ToMM(j[1][0].GetPosition().y) / 10), P.ToMM(j[1][0].GetPosition().x)))
    return out, vias


def drop_old_labels(path):
    """Xóa nhãn W1..Wn cũ (lớp F.Fab) ngay trong text file .kicad_pcb, trước khi nạp board:
    board.Remove() của pcbnew 10 làm hỏng các lời gọi API sau đó."""
    txt = open(path, encoding="utf-8").read()
    pat = re.compile(r'\t\(gr_text "W\d+"\n.*?\n\t\)\n', re.S)
    new = pat.sub(lambda m: "" if '(layer "F.Fab")' in m.group(0) else m.group(0), txt)
    if new != txt:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)


def label(board, js):
    """Ghi nhãn W1..Wn cạnh dây nối trên lớp F.Fab."""
    for n, (_, holes, _, segs, _) in enumerate(js, 1):
        t = max(segs, key=lambda s: s.GetLength())
        mid = P.VECTOR2I((t.GetStart().x + t.GetEnd().x) // 2, (t.GetStart().y + t.GetEnd().y) // 2)
        tx = P.PCB_TEXT(board)
        tx.SetText(f"W{n}")
        tx.SetLayer(P.F_Fab)
        tx.SetPosition(P.VECTOR2I(mid.x, mid.y - P.FromMM(1.0)))
        tx.SetTextSize(P.VECTOR2I(P.FromMM(1.2), P.FromMM(1.2)))
        tx.SetTextThickness(P.FromMM(0.2))
        board.Add(tx)


def xy(v):
    return P.ToMM(v.GetPosition().x) - OX, P.ToMM(v.GetPosition().y) - OY


def write_jumper_csv(js, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Day", "Net", "So lo", "Kieu",
                    "Cac lo (x;y mm tu goc tren-trai board, nhin mat linh kien)",
                    "Dai thang giua 2 lo xa nhat (mm)", "Dai duong ve (mm)"])
        for n, (net, holes, length, _, branch) in enumerate(js, 1):
            pts = [xy(v) for v in holes]
            far = max((math.dist(a, b) for a in pts for b in pts), default=0.0)
            kind = ("re nhanh: noi chung 3 lo vao 1 diem" if branch
                    else "noi tiep theo thu tu" if len(holes) > 2 else "thang")
            w.writerow([f"W{n}", net.lstrip("/"), len(holes), kind,
                        " -> ".join(f"({x:.1f};{y:.1f})" for x, y in pts), f"{far:.1f}", f"{length:.1f}"])


def main():
    os.makedirs(GERB, exist_ok=True)
    drop_old_labels(BOARD)
    board = P.LoadBoard(BOARD)
    js, vias = jumpers(board)
    label(board, js)
    P.SaveBoard(BOARD, board)

    base = os.path.join(FAB, NAME)
    write_jumper_csv(js, base + "_day_noi.csv")
    cli("pcb", "export", "pdf", "--mode-single", "--black-and-white", "--drill-shape-opt", "1",
        "--exclude-value", "-l", "B.Cu,Edge.Cuts", "-o", base + "_dong_mat_duoi_1to1.pdf", BOARD)
    cli("pcb", "export", "pdf", "--mode-single", "--drill-shape-opt", "2",
        "-l", "F.Cu,F.Silkscreen,F.Fab,Edge.Cuts", "-o", base + "_huong_dan_mat_tren.pdf", BOARD)
    cli("pcb", "export", "pdf", "--mode-single", "--black-and-white", "--mirror", "--drill-shape-opt", "0",
        "-l", "F.Silkscreen,Edge.Cuts", "-o", base + "_lua_mat_tren_in_nguoc.pdf", BOARD)

    # Gerber 1 lớp + khoan (nếu muốn nhờ nhà mạch làm mạch 1 mặt)
    for f in os.listdir(GERB):
        os.remove(os.path.join(GERB, f))
    cli("pcb", "export", "gerbers", "-o", GERB + os.sep, "-l", "B.Cu,B.Mask,F.Silkscreen,Edge.Cuts",
        "--no-x2", "--no-netlist", "--subtract-soldermask", "--precision", "6", "--check-zones", BOARD)
    cli("pcb", "export", "drill", "-o", GERB + os.sep, "--format", "excellon",
        "--drill-origin", "absolute", "--excellon-units", "mm", "--excellon-zeros-format", "decimal",
        "--excellon-separate-th", "--generate-map", "--map-format", "pdf", BOARD)
    zpath = base + "_gerber_1lop.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(GERB)):
            z.write(os.path.join(GERB, f), f)

    # ---------------------------------------------------------------- tự kiểm
    ok = True
    holes = collections.Counter(round(P.ToMM(p.GetDrillSize().x), 2) for fp in board.GetFootprints()
                                for p in fp.Pads() if p.GetDrillSize().x > 0)
    holes.update(round(P.ToMM(v.GetDrill()), 2) for v in vias)
    n_holes = sum(1 for js_ in js for _ in js_[1])
    if n_holes != len(vias):
        print(f"LỖI: {len(vias)} via nhưng chỉ {n_holes} via thuộc dây nối (có via thừa?)")
        ok = False
    if any(len(j[1]) < 2 for j in js):
        print("LỖI: có dây nối thiếu lỗ ở một đầu")
        ok = False
    zones_top = [z for z in board.Zones() if not z.GetIsRuleArea() and z.GetLayer() == P.F_Cu]
    if zones_top:
        print("LỖI: còn vùng phủ đồng ở mặt trên")
        ok = False
    wires = sum(len(j[1]) - 1 for j in js)
    print(f"Dây nối: {len(js)} chuỗi, {wires} sợi, {len(vias)} lỗ -> {base}_day_noi.csv")
    for n, (net, h, length, _, branch) in enumerate(js, 1):
        pts = [xy(v) for v in h]
        far = max((math.dist(a, b) for a in pts for b in pts), default=0.0)
        print(f"  W{n:<2} {net.lstrip('/'):12s} {len(h)} lỗ, dài thẳng {far:5.1f} mm"
              + (" (rẽ nhánh)" if branch else ""))
    print("Lỗ khoan (mm: số lỗ):", dict(sorted(holes.items())))
    print("PDF:", base + "_dong_mat_duoi_1to1.pdf")
    print("PDF:", base + "_huong_dan_mat_tren.pdf")
    print("PDF:", base + "_lua_mat_tren_in_nguoc.pdf")
    print("Gerber 1 lớp:", zpath)
    print("TỰ KIỂM:", "ĐẠT" if ok else "CÓ LỖI")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
