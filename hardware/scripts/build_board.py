"""Dựng board từ sơ đồ: viền, lỗ M3, đặt linh kiện, gán net, keepout anten, silkscreen.

Chạy bằng Python của KiCad (ở thư mục bất kỳ ngoài final\\):
    "C:\\Users\\admin\\AppData\\Local\\Programs\\KiCad\\10.0\\bin\\python.exe" build_board.py

Xóa sạch nội dung esp32_energy_monitor.kicad_pcb rồi dựng lại (chưa đi dây, chưa phủ đồng).
Bước sau: route_board.py.

Tọa độ trong script tính theo mm từ góc trên-trái của board (y hướng xuống);
board nằm ở (100, 100) trên trang KiCad.
"""
import datetime
import os
import subprocess
import sys

import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import variant as VAR  # noqa: E402  (--1layer: bản 1 lớp trong pcb/hardware_1layer)

HW, PCB_DIR = VAR.HW, VAR.PCB_DIR
sys.path.insert(0, os.path.join(PCB_DIR, "skidl"))
from make_schematic import parse, find, first  # noqa: E402  (parser S-expr thuần Python)

BOARD, SCH, BUILD = VAR.BOARD, VAR.SCH, VAR.BUILD
CLI = r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
FP_ROOT = r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
FP_LIBS = {"esp32_energy_monitor": os.path.join(PCB_DIR, "lib", "esp32_energy_monitor.pretty")}
ENV = dict(os.environ, KICAD_CONFIG_HOME=os.path.join(PCB_DIR, "tools", "kicad_config"))

OX, OY = 100.0, 100.0
W, H, RC = 90.0, 70.0, 3.0          # kích thước board, bán kính bo góc
REV = "A-1L" if VAR.ONE_LAYER else "A"

# ---------------------------------------------------------------- bố cục
# ref: (x, y, góc). Gốc footprint: ESP32 = tâm vùng chân; header = chân 1;
# R/D/C/LED/buzzer/TO-92 = pad 1; nút B3F = pad 1 góc trên-trái; domino = pad 1.
PIN1_Y = 2.54                        # tâm chân 1 (3V3) / 38 (GND) của ESP32 cách mép trên 2.54 mm
U1_X = 45.0
U1_Y = PIN1_Y + 9 * 2.54             # tâm vùng chân (19 chân mỗi hàng)
J1_Y1 = 33.78                        # chân 1 (GND) của J1; J1 xoay 180° nên chân 8 (BLK) ở trên
PLACE = {
    # ESP32 DevKit 38 chân giữa board; anten (giữa 2 hàng, sát mép trên) có vùng cấm đồng
    "U1": (U1_X, U1_Y, 0),
    # LCD: J1 dọc mép phải, BLK trên / GND dưới -> màn ngửa lên, thân chìa ra bên phải
    "J1": (88.0, J1_Y1, 180),
    "C2": (80.0, 11.0, 0),           # 10u + 100n cho 3V3 của LCD, góc trên-phải
    "C1": (72.0, 11.0, 0),
    "R6": (61.5, 33.0, 0),           # kéo lên LCD_CS
    "R4": (63.0, 37.0, 0),           # chia áp PZEM-TX
    "R5": (63.0, 40.2, 0),
    # PZEM: J2 mép phải, dưới thân màn LCD
    "J2": (88.0, 45.5, 0),
    # LED + 2 nút ở góc dưới-phải, ngay dưới màn hình
    "R1": (61.0, 44.5, 0),
    "D1": (74.0, 49.5, 0),
    "SW1": (50.75, 60.2, 0),         # cách SW2 đủ xa: khe pad ON/OFF ~1.8 mm (hàn tay)
    "SW2": (67.95, 60.2, 0),         # SW1/SW2 mỗi nút dời 0.75 mm ra ngoài
    # Relay: J4 1x4 mép trái (JD-VCC, VCC, IN, GND)
    "J4": (2.0, 12.0, 0),
    "R7": (12.0, 25.0, 0),
    # Nguồn 5 V ngoài: domino J3 mép trái, lỗ cắm dây quay ra ngoài
    "J3": (5.6, 30.0, 270),
    "D3": (26.66, 30.0, 180),        # K (pad 1) phía +5V, A (pad 2) phía J3
    "C4": (21.0, 36.5, 0),
    "C3": (28.0, 49.0, 90),          # 100n sát chân 5V của ESP32
    # Buzzer + driver ở góc dưới-trái, gần IO25
    "BZ1": (9.0, 50.0, 0),
    "Q1": (21.0, 53.5, 0),           # TO-92 chân rộng 2.54
    "R2": (10.0, 58.8, 0),
    "R3": (10.0, 63.6, 0),
    "D2": (24.0, 58.3, 0),
}
# Vị trí chữ refdes cần chỉnh tay (tránh đè silkscreen khác): (x, y[, góc chữ])
REF_POS = {"U1": (27.5, 2.6), "J4": (2.0, 9.6), "J3": (2.0, 25.6),
           "J1": (86.0, 36.4), "J2": (88.0, 43.2),
           # refdes của các điện trở xếp chồng đặt bên phải thân, nút đặt cạnh nhãn ON/OFF
           "R6": (74.4, 33.0), "R4": (75.9, 37.0), "R5": (75.9, 40.2), "R1": (74.0, 44.5),
           "SW1": (59.15, 54.4), "SW2": (76.35, 54.4),
           "D3": (21.6, 27.6), "R2": (6.6, 58.8), "D1": (80.0, 49.5)}
HOLES = [(4.0, 4.0), (W - 4.0, 4.0), (4.0, H - 4.0), (W - 4.0, H - 4.0)]


def V(x, y):
    return P.VECTOR2I(P.FromMM(OX + x), P.FromMM(OY + y))


def mm(v):
    return P.FromMM(v)


# ---------------------------------------------------------------- netlist
def export_netlist():
    os.makedirs(BUILD, exist_ok=True)
    out = os.path.join(BUILD, "esp32_energy_monitor.net")
    subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", out, SCH],
                   check=True, env=ENV, capture_output=True)
    root = parse(open(out, encoding="utf-8").read())
    comps = {}
    for c in find(first(root, "components"), "comp"):
        comps[first(c, "ref")[1]] = {
            "value": first(c, "value")[1],
            "footprint": first(c, "footprint")[1],
            "uuid": first(c, "tstamps")[1],
        }
    nets = {}
    for n in find(first(root, "nets"), "net"):
        nets[first(n, "name")[1]] = [(first(x, "ref")[1], first(x, "pin")[1]) for x in find(n, "node")]
    return comps, nets


# ---------------------------------------------------------------- dựng
def seg(board, a, b, layer=P.Edge_Cuts, w=0.1):
    s = P.PCB_SHAPE(board)
    s.SetShape(P.SHAPE_T_SEGMENT)
    s.SetStart(V(*a))
    s.SetEnd(V(*b))
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    board.Add(s)


def arc(board, start, mid, end, layer=P.Edge_Cuts, w=0.1):
    s = P.PCB_SHAPE(board)
    s.SetShape(P.SHAPE_T_ARC)
    s.SetArcGeometry(V(*start), V(*mid), V(*end))
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    board.Add(s)


def outline(board):
    r = RC
    k = r * (1 - 0.70710678)
    seg(board, (r, 0), (W - r, 0))
    arc(board, (W - r, 0), (W - k, k), (W, r))
    seg(board, (W, r), (W, H - r))
    arc(board, (W, H - r), (W - k, H - k), (W - r, H))
    seg(board, (W - r, H), (r, H))
    arc(board, (r, H), (k, H - k), (0, H - r))
    seg(board, (0, H - r), (0, r))
    arc(board, (0, r), (k, k), (r, 0))


def text(board, s, x, y, size=1.0, layer=P.F_SilkS, just="center", thick=0.15, rot=0):
    t = P.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetTextSize(P.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(thick))
    t.SetHorizJustify({"left": P.GR_TEXT_H_ALIGN_LEFT, "right": P.GR_TEXT_H_ALIGN_RIGHT,
                       "center": P.GR_TEXT_H_ALIGN_CENTER}[just])
    t.SetPosition(V(x, y))
    if rot:
        t.SetTextAngleDegrees(rot)
    board.Add(t)


def rule_area(board, x1, y1, x2, y2, name, tracks=True, vias=True, pour=True):
    z = P.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    z.SetDoNotAllowTracks(tracks)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowZoneFills(pour)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ls = P.LSET()
    ls.AddLayer(P.F_Cu)
    ls.AddLayer(P.B_Cu)
    z.SetLayerSet(ls)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        o.Append(mm(OX + x), mm(OY + y))
    board.Add(z)


def load_fp(lib_name):
    lib, name = lib_name.split(":")
    fp = P.FootprintLoad(FP_LIBS.get(lib, os.path.join(FP_ROOT, lib + ".pretty")), name)
    if fp is None:
        raise SystemExit(f"Không nạp được footprint {lib_name}")
    fp.SetFPID(P.LIB_ID(lib, name))
    return fp


def title_block(board):
    """Khung tên cho bản in PDF (tên, rev, ngày, ghi chú)."""
    tb = board.GetTitleBlock()
    tb.SetTitle("ESP32 Energy Monitor - PCB de (base board)")
    tb.SetRevision(REV)
    tb.SetDate(datetime.date.today().isoformat())
    tb.SetCompany("Do an Lap trinh Python cho He thong nhung")
    tb.SetComment(0, "2 lop, 90 x 70 mm, THT, khong co 220 V AC tren board")
    tb.SetComment(1, "In 1:1 (100%, khong co gian): kiem tra vien board = 90 mm")


def main():
    VAR.prepare_1layer_project()
    comps, nets = export_netlist()
    # Board mới hoàn toàn; NewBoard nạp .kicad_pro có sẵn (luật, net class), không ghi đè.
    board = P.NewBoard(BOARD)
    board.SetCopperLayerCount(2)

    netinfo = {}
    for name in nets:
        ni = P.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni
    pin_net = {node: name for name, nodes in nets.items() for node in nodes}

    missing = set(comps) - set(PLACE)
    if missing:
        raise SystemExit(f"Chưa có vị trí cho: {sorted(missing)}")

    for ref, c in sorted(comps.items()):
        fp = load_fp(c["footprint"])
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        fp.SetPath(P.KIID_PATH("/" + c["uuid"]))
        fp.SetSheetfile(os.path.basename(SCH))
        fp.SetSheetname("")
        x, y, rot = PLACE[ref]
        fp.SetPosition(V(x, y))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        for pad in fp.Pads():
            net = pin_net.get((ref, pad.GetNumber()))
            if net:
                pad.SetNet(netinfo[net])

    if VAR.ONE_LAYER:
        enlarge_pads(board)

    # Refdes của header mép trái đặt ngay trên chân 1, nhãn chức năng nằm bên phải
    for ref, pos in REF_POS.items():
        fp = board.FindFootprintByReference(ref)
        fp.Reference().SetPosition(V(pos[0], pos[1]))
        if len(pos) > 2:
            fp.Reference().SetTextAngleDegrees(pos[2])

    for i, (x, y) in enumerate(HOLES, 1):
        fp = load_fp("MountingHole:MountingHole_3.2mm_M3")
        fp.SetReference(f"H{i}")
        fp.SetValue("M3")
        fp.SetBoardOnly(True)
        fp.SetExcludedFromBOM(True)
        fp.SetExcludedFromPosFiles(True)
        fp.Reference().SetVisible(False)
        fp.SetPosition(V(x, y))
        board.Add(fp)

    outline(board)

    # Anten: với DevKit 38 chân, anten WROOM nằm GIỮA 2 hàng chân, từ mép module xuống
    # ~5.5 mm dưới tâm chân 1 -> cấm đồng/dây/via cả 2 lớp giữa 2 hàng, từ mép board tới đó.
    rule_area(board, U1_X - 11.0, 0.0, U1_X + 11.0, PIN1_Y + 5.5, "ANTENNA_KEEPOUT")

    # Dải cấm đi dây/via sát mép board: Freerouting không biết luật "đồng cách mép 0.5 mm"
    # của KiCad, nên khai báo thành vùng cấm (vẫn cho phủ GND; vùng phủ tự lùi 0.5 mm).
    e = 0.8
    for x1, y1, x2, y2 in ((0, 0, W, e), (0, H - e, W, H), (0, 0, e, H), (W - e, 0, W, H)):
        rule_area(board, x1, y1, x2, y2, "EDGE_KEEPOUT", pour=False)

    silkscreen(board)
    title_block(board)
    P.SaveBoard(BOARD, board)
    print("Đã dựng board:", BOARD)


def _pad_poly(pad):
    poly = pad.GetEffectivePolygon(P.ERROR_INSIDE)
    o = poly.Outline(0)
    return [(P.ToMM(o.CPoint(k).x), P.ToMM(o.CPoint(k).y)) for k in range(o.PointCount())]


def _gap(a, b):
    """Khe nhỏ nhất (mm) giữa 2 đa giác pad (đỉnh tới cạnh)."""
    def segd(px, py, ax, ay, bx, by):
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
        return ((px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2) ** 0.5
    def one(A, B):
        return min(segd(px, py, *B[i], *B[(i + 1) % len(B)]) for px, py in A for i in range(len(B)))
    return min(one(a, b), one(b, a))


def enlarge_pads(board):
    """Bản 1 lớp: pad THT to hơn (viền ~0.6 mm) cho dễ ăn mòn/hàn và đỡ bong pad,
    nhưng vẫn chừa khe >= PAD_GAP giữa 2 pad khác net. Lỗ khoan giữ nguyên."""
    pads = [p for fp in board.GetFootprints() for p in fp.Pads()
            if p.GetAttribute() == P.PAD_ATTRIB_PTH]
    polys = {id(p): _pad_poly(p) for p in pads}
    room = {}
    for p in pads:
        c, g = p.GetPosition(), 99.0
        for q in pads:
            if q is p or (p.GetNetCode() and q.GetNetCode() == p.GetNetCode()):
                continue
            d = q.GetPosition()
            if abs(c.x - d.x) > P.FromMM(8) or abs(c.y - d.y) > P.FromMM(8):
                continue
            g = min(g, _gap(polys[id(p)], polys[id(q)]))
        room[id(p)] = g
    for p in pads:
        sz = p.GetSize(P.F_Cu)
        w, h = P.ToMM(sz.x), P.ToMM(sz.y)
        drill = P.ToMM(min(p.GetDrillSize().x, p.GetDrillSize().y))
        want = drill + 2 * VAR.PAD_RING - min(w, h)
        # cả 2 pad kề nhau cùng nở: mỗi bên chỉ được ăn một nửa phần khe dư
        grow = min(want, room[id(p)] - VAR.PAD_GAP)
        if grow > 0.01:
            p.SetSize(P.F_Cu, P.VECTOR2I(P.FromMM(w + grow), P.FromMM(h + grow)))
        # Mạch 1 mặt: pad chỉ mở mặt nạ ở mặt dưới (bỏ F.Mask; mặt trên không có đồng nên
        # lụa mặt trên không bị cắt quanh pad). Lớp đồng thì KiCad vẫn ép "*.Cu" cho pad
        # THT; việc cấm dây nối (F.Cu) chạm pad làm ở route_board.py: bỏ hình pad F.Cu
        # trong DSN + vùng cấm F.Cu quanh pad, nên mỗi dây nối có 2 lỗ riêng.
        ls = P.LSET()
        for layer in (P.B_Cu, P.B_Mask):
            ls.AddLayer(layer)
        p.SetLayerSet(ls)


def silkscreen(board):
    # J1 LCD: nhãn chân bên trái header, từ trên xuống (BLK ... GND)
    names = ["GND", "VDD", "SCL", "SDA", "RST", "DC", "CS", "BLK"]
    for i, s in enumerate(names):
        text(board, s, 86.0, J1_Y1 - i * 2.54, 0.9, just="right")
    text(board, "LCD", 86.0, 14.0, 1.0, just="right")
    # J2 PZEM (ghi theo tên chân của PZEM)
    for i, s in enumerate(["5V", "TX", "RX", "GND"]):
        text(board, s, 86.0, 45.5 + i * 2.54, 0.9, just="right")
    text(board, "PZEM", 86.0, 43.2, 1.0, just="right")
    # J4 relay: tên chân của module relay; rút jumper VCC-JD_VCC
    for i, s in enumerate(["JD-VCC", "VCC", "IN", "GND"]):
        text(board, s, 4.3, 12.0 + i * 2.54, 0.9, just="left")
    text(board, "RELAY", 4.3, 9.6, 1.0, just="left")
    text(board, "rut jumper JD-VCC", 1.0, 22.6, 0.8, just="left")
    # J3 nguồn (domino)
    text(board, "5V IN", 4.0, 25.6, 1.0, just="left")
    text(board, "+5V", 11.5, 30.0, 0.9, just="left")
    text(board, "GND", 11.5, 35.08, 0.9, just="left")
    # Nút
    text(board, "ON", 54.05, 54.4, 1.0)
    text(board, "OFF", 70.75, 54.4, 1.0)
    # Tên dự án
    text(board, "ESP32 Energy Monitor", 38.5, 63.4, 1.2)
    text(board, f"rev {REV}  {datetime.date.today().isoformat()}", 38.5, 65.8, 1.0)
    # Đường bao thân màn LCD (ngoài board, ước lượng) trên lớp User để in 1:1
    lx1, lx2, ly = 85.5, 85.5 + 58.0, J1_Y1 - 3.5 * 2.54
    for a, b in (((lx1, ly - 17.25), (lx2, ly - 17.25)), ((lx2, ly - 17.25), (lx2, ly + 17.25)),
                 ((lx2, ly + 17.25), (lx1, ly + 17.25)), ((lx1, ly + 17.25), (lx1, ly - 17.25))):
        seg(board, a, b, layer=P.Dwgs_User, w=0.15)
    text(board, "LCD 1.8in ~58 x 34.5 (uoc luong)", lx1 + 29.0, ly, 1.2, layer=P.Dwgs_User)


if __name__ == "__main__":
    main()
