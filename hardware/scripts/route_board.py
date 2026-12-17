"""Đi dây tự động bằng Freerouting, rồi phủ GND 2 mặt và khâu via.

Chạy bằng Python của KiCad sau build_board.py:
    "C:\\Users\\admin\\AppData\\Local\\Programs\\KiCad\\10.0\\bin\\python.exe" route_board.py

1. Xóa đường/via/vùng phủ cũ (giữ rule area), xuất build/board.dsn
2. java -jar tools/freerouting-2.6.0.jar -de board.dsn -do board.ses (không GUI)
3. Nạp board.ses, thêm vùng GND F.Cu + B.Cu, khâu via GND theo lưới, fill, lưu.
"""
import os
import re
import subprocess
import sys

import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.normpath(os.path.join(HERE, ".."))
PCB_DIR = os.path.dirname(HW)
BOARD = os.path.join(HW, "esp32_energy_monitor.kicad_pcb")
BUILD = os.path.join(HW, "build")
JAR = os.path.join(PCB_DIR, "tools", "freerouting-2.6.0.jar")
OX, OY, W, H = 100.0, 100.0, 90.0, 70.0

ZONE_CLEARANCE = 0.3     # khe phủ đồng tới đồng khác net (rộng hơn mức tối thiểu 0.2 cho dễ hàn)
STITCH_PITCH = 6.0       # lưới via khâu GND (mm)
VIA_D, VIA_DRILL = 0.6, 0.3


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


LCD_W = 0.3   # dây LCD đi tay (≥ 0.25)


def pad_xy(fp, num):
    p = fp.FindPadByNumber(str(num)).GetPosition()
    return P.ToMM(p.x) - OX, P.ToMM(p.y) - OY


def track(board, pts, layer, net, w=LCD_W):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = P.PCB_TRACK(board)
        t.SetStart(V(x1, y1))
        t.SetEnd(V(x2, y2))
        t.SetWidth(mm(w))
        t.SetLayer(layer)
        t.SetNet(net)
        t.SetLocked(True)
        board.Add(t)


def lcd_bus(board):
    """Đi tay 5 dây SPI của LCD (khóa lại để Freerouting giữ nguyên).

    Thứ tự chân hai đầu không khớp: ở U1 (trên→dưới) MOSI, RST, DC, SCK, CS;
    ở J1 SCK, MOSI, RST, DC, CS. Nên MOSI/RST/DC/CS đi song song 45° trên F.Cu,
    còn SCK chui dưới B.Cu qua bó dây rồi lên F.Cu bằng 1 via, phía trên MOSI.
    Mỗi dây: ngang khỏi chân U1 → chéo 45° → ngang vào chân J1.
    """
    u = board.FindFootprintByReference("U1")
    j = board.FindFootprintByReference("J1")
    net = lambda n: board.FindNet(n)
    # (net, pad U1, pad J1, khoảng ngang trước khi bẻ chéo, mm)
    for name, pu, pj, run in (("/LCD_MOSI", 16, 4, 1.44), ("/LCD_RST", 17, 5, 1.38),
                              ("/LCD_DC", 20, 6, 6.0), ("/LCD_CS", 23, 7, 10.62)):
        (xu, yu), (xj, yj) = pad_xy(u, pu), pad_xy(j, pj)
        s = xu + run
        track(board, [(xu, yu), (s, yu), (s + (yj - yu), yj), (xj, yj)], P.F_Cu, net(name))
    (xu, yu), (xj, yj) = pad_xy(u, 22), pad_xy(j, 3)
    vx = xu + 19.3
    track(board, [(xu, yu), (vx, yu)], P.B_Cu, net("/LCD_SCK"))
    track(board, [(vx, yu), (vx + (yj - yu), yj), (xj, yj)], P.F_Cu, net("/LCD_SCK"))
    v = P.PCB_VIA(board)
    v.SetPosition(V(vx, yu))
    v.SetWidth(mm(VIA_D))
    v.SetDrill(mm(VIA_DRILL))
    v.SetNet(net("/LCD_SCK"))
    v.SetLocked(True)
    board.Add(v)


def dedupe(board):
    """Sau khi nạp SES, bỏ bản sao trùng của các dây/via đã khóa."""
    def key(t):
        a, b = (t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)
        return (t.GetClass(), t.GetLayer() if t.GetClass() == "PCB_TRACK" else -1,
                t.GetNetCode(), min(a, b), max(a, b))
    seen = {}
    items = sorted(board.GetTracks(), key=lambda t: not t.IsLocked())   # đã khóa đứng trước
    n = 0
    for t in items:
        k = key(t)
        if k in seen:
            board.Remove(t)
            n += 1
        else:
            seen[k] = t
    return n


def merge_tiny(board, lim=0.1):
    """Gộp đoạn dây < lim mm (Freerouting hay để lại khi nối chữ T) vào đoạn kề."""
    n = 0
    for t in [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and not t.IsLocked()]:
        if P.ToMM(t.GetLength()) >= lim:
            continue
        a, b = t.GetStart(), t.GetEnd()
        for o in board.GetTracks():
            if (o is t or o.GetClass() != "PCB_TRACK" or o.IsLocked()
                    or o.GetNetCode() != t.GetNetCode() or o.GetLayer() != t.GetLayer()):
                continue
            if o.GetStart() == b:
                o.SetStart(a)
            elif o.GetEnd() == b:
                o.SetEnd(a)
            else:
                continue
            board.Remove(t)
            n += 1
            break
    return n


def freeroute(board):
    os.makedirs(BUILD, exist_ok=True)
    dsn = os.path.join(BUILD, "board.dsn")
    ses = os.path.join(BUILD, "board.ses")
    if os.path.exists(ses):
        os.remove(ses)
    if not P.ExportSpecctraDSN(board, dsn):
        raise SystemExit("Xuất DSN thất bại")
    # Freerouting làm tròn hình học nên đôi khi để khe 0.196 mm < 0.2 mm. Cho nó
    # dùng khe 0.22 mm (biên an toàn); DRC của KiCad vẫn kiểm theo 0.2 mm.
    with open(dsn, encoding="utf-8") as f:
        txt = f.read()
    txt = re.sub(r"\(clearance 200\)", "(clearance 220)", txt)
    with open(dsn, "w", encoding="utf-8") as f:
        f.write(txt)
    cmd = ["java", "-jar", JAR, "-de", dsn, "-do", ses, "-mp", "100", "-mt", "4",
           "--gui.enabled=false"]
    print("Chạy:", " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1200, cwd=BUILD)
    with open(os.path.join(BUILD, "freerouting.log"), "w", encoding="utf-8") as f:
        f.write(r.stdout + "\n" + r.stderr)
    if not os.path.exists(ses):
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit("Freerouting không tạo ra board.ses")
    if not P.ImportSpecctraSES(board, ses):
        raise SystemExit("Nạp SES thất bại")


def gnd_zone(board, layer, gnd):
    z = P.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(gnd)
    z.SetZoneName(f"GND_{'TOP' if layer == P.F_Cu else 'BOT'}")
    z.SetLocalClearance(mm(ZONE_CLEARANCE))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(P.ZONE_CONNECTION_THERMAL)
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


def main():
    board = P.LoadBoard(BOARD)
    strip(board)
    lcd_bus(board)
    freeroute(board)
    d = dedupe(board) + merge_tiny(board)
    if d:
        print(f"Dọn {d} dây/via trùng hoặc quá ngắn sau khi nạp SES")
    gnd = board.FindNet("GND")
    zones = [gnd_zone(board, P.F_Cu, gnd), gnd_zone(board, P.B_Cu, gnd)]
    fill(board)
    n = stitch(board, zones, gnd)
    for z in zones:
        z.SetIslandRemovalMode(P.ISLAND_REMOVAL_MODE_ALWAYS)
    fill(board)
    P.SaveBoard(BOARD, board)
    tracks = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    print(f"Xong: {len(tracks)} đoạn dây, {len(vias)} via (trong đó {n} via khâu GND)")


if __name__ == "__main__":
    main()
