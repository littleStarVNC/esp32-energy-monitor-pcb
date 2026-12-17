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
HW = os.path.normpath(os.path.join(HERE, ".."))
PCB_DIR = os.path.normpath(os.path.join(HW, ".."))
sys.path.insert(0, os.path.join(PCB_DIR, "skidl"))
from make_schematic import parse, find, first  # noqa: E402  (parser S-expr thuần Python)

BOARD = os.path.join(HW, "esp32_energy_monitor.kicad_pcb")
SCH = os.path.join(HW, "esp32_energy_monitor.kicad_sch")
BUILD = os.path.join(HW, "build")
CLI = r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
FP_ROOT = r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
FP_LIBS = {"esp32_energy_monitor": os.path.join(PCB_DIR, "lib", "esp32_energy_monitor.pretty")}
ENV = dict(os.environ, KICAD_CONFIG_HOME=os.path.join(PCB_DIR, "tools", "kicad_config"))

OX, OY = 100.0, 100.0
W, H, RC = 90.0, 70.0, 3.0          # kích thước board, bán kính bo góc
REV = "A"

# ---------------------------------------------------------------- bố cục
# ref: (x, y, góc). Gốc footprint: ESP32 = tâm vùng chân; header = chân 1;
# R/D/C/LED/buzzer/TO-92 = pad 1; nút 6 mm = pad 1 góc trên-trái.
PIN1_Y = 2.54                        # tâm chân 1 (EN) của ESP32 cách mép trên 2.54 mm
PLACE = {
    # ESP32 giữa board, anten chìa ra khỏi mép trên
    "U1": (45.0, PIN1_Y + 7 * 2.54, 0),
    # LCD: J1 dọc mép phải, chân 1 (GND) ở trên -> màn nằm ngang chìa ra bên phải
    "J1": (88.0, 21.59, 0),
    "C2": (74.0, 9.0, 0),            # 10u, góc trên-phải, ngoài dải bus LCD chạy chéo
    "C1": (76.0, 14.0, 0),           # 100n
    "R6": (62.0, 30.0, 0),           # kéo lên LCD_CS
    "R4": (62.0, 35.0, 0),           # chia áp PZEM-TX
    "R5": (62.0, 40.0, 0),
    # PZEM: J2 mép phải, dưới vùng LCD
    "J2": (88.0, 51.0, 0),
    # Relay: J4 mép trái
    "J4": (2.0, 20.0, 0),
    "R7": (8.0, 28.0, 0),
    # Nguồn 5 V ngoài: J3 mép trái
    "J3": (2.0, 40.0, 0),
    "D3": (20.0, 40.0, 180),         # A (pad 2) phía J3, K (pad 1) phía +5V
    "C3": (26.0, 40.0, 90),
    "C4": (24.5, 46.0, 0),
    # Nút ở mép dưới bên trái
    "SW1": (8.0, 54.0, 0),
    "SW2": (20.0, 54.0, 0),
    # Buzzer + LED ở dưới bên phải, cạnh nhau
    "BZ1": (63.2, 57.0, 0),
    "D2": (62.2, 47.5, 0),
    "Q1": (76.0, 50.0, 0),
    "R2": (75.5, 54.0, 270),
    "R3": (78.5, 54.0, 270),
    "R1": (54.5, 47.0, 270),
    "D1": (55.5, 63.5, 0),
}
# Vị trí chữ refdes cần chỉnh tay (tránh đè silkscreen khác)
REF_POS = {"J4": (2.0, 17.2), "J3": (2.0, 37.2),
           "R2": (75.5, 66.4, 0), "R3": (78.5, 66.4, 0)}   # (x, y[, góc chữ])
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

    # Anten: phần anten của DevKit nằm NGOÀI mép trên. Dải sát mép (tới 1.35 mm trên
    # tâm chân 1) cấm đồng cả 2 lớp; phủ GND lùi thêm tới giữa chân 1 và chân 2.
    mx1, mx2 = 45.0 - 16.0, 45.0 + 16.0
    rule_area(board, mx1, 0.0, mx2, PIN1_Y - 1.35, "ANTENNA_KEEPOUT")
    rule_area(board, mx1, 0.0, mx2, PIN1_Y + 1.27, "ANTENNA_NO_POUR", tracks=False, vias=False)

    # Dải cấm đi dây/via sát mép board: Freerouting không biết luật "đồng cách mép 0.5 mm"
    # của KiCad, nên khai báo thành vùng cấm (vẫn cho phủ GND; vùng phủ tự lùi 0.5 mm).
    e = 0.8
    for x1, y1, x2, y2 in ((0, 0, W, e), (0, H - e, W, H), (0, 0, e, H), (W - e, 0, W, H)):
        rule_area(board, x1, y1, x2, y2, "EDGE_KEEPOUT", pour=False)

    silkscreen(board)
    title_block(board)
    P.SaveBoard(BOARD, board)
    print("Đã dựng board:", BOARD)


def silkscreen(board):
    # J1 LCD: nhãn chân bên trái header (thứ tự in trên module LCD)
    for i, s in enumerate(["GND", "VDD", "SCL", "SDA", "RST", "DC", "CS", "BLK"]):
        text(board, s, 86.0, 21.59 + i * 2.54, 0.9, just="right")
    text(board, "LCD", 86.0, 18.6, 1.0, just="right")
    # J2 PZEM (ghi theo tên chân của PZEM)
    for i, s in enumerate(["5V", "TX", "RX", "GND"]):
        text(board, s, 86.0, 51.0 + i * 2.54, 0.9, just="right")
    text(board, "PZEM", 86.0, 48.0, 1.0, just="right")
    # J4 relay
    for i, s in enumerate(["5V", "IN", "GND"]):
        text(board, s, 4.0, 20.0 + i * 2.54, 0.9, just="left")
    text(board, "RELAY", 4.0, 17.2, 1.0, just="left")
    # J3 nguồn
    for i, s in enumerate(["+5V", "GND"]):
        text(board, s, 4.0, 40.0 + i * 2.54, 0.9, just="left")
    text(board, "5V IN", 4.0, 37.2, 1.0, just="left")
    # Nút
    text(board, "ON", 11.25, 61.2, 1.0)
    text(board, "OFF", 23.25, 61.2, 1.0)
    # Tên dự án
    text(board, "ESP32 Energy Monitor", 40.0, 64.6, 1.2)
    text(board, f"rev {REV}  {datetime.date.today().isoformat()}", 40.0, 66.8, 1.0)
    # Đánh dấu vùng anten (ngoài board) và LCD (ngoài board) trên lớp User để in 1:1
    for a, b in (((30.85, -8.46), (59.15, -8.46)), ((30.85, -8.46), (30.85, 0)), ((59.15, -8.46), (59.15, 0))):
        seg(board, a, b, layer=P.Dwgs_User, w=0.15)
    text(board, "ESP32 antenna (uoc luong)", 45.0, -4.5, 1.0, layer=P.Dwgs_User)
    lx1, lx2, ly = 85.5, 85.5 + 58.0, 21.59 + 3.5 * 2.54
    for a, b in (((lx1, ly - 17.25), (lx2, ly - 17.25)), ((lx2, ly - 17.25), (lx2, ly + 17.25)),
                 ((lx2, ly + 17.25), (lx1, ly + 17.25)), ((lx1, ly + 17.25), (lx1, ly - 17.25))):
        seg(board, a, b, layer=P.Dwgs_User, w=0.15)
    text(board, "LCD 1.8in ~58 x 34.5 (uoc luong)", lx1 + 29.0, ly, 1.2, layer=P.Dwgs_User)


if __name__ == "__main__":
    main()
