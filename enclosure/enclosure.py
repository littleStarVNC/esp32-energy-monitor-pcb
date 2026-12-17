# -*- coding: utf-8 -*-
"""Hộp in 3D (FDM) cho board ESP32 Energy Monitor — đáy + nắp bắt 4 vít M3.

Chạy KHÔNG giao diện bằng FreeCAD 26.3 (stdout bị nuốt, kết quả ghi ra enclosure_check.txt):
    "C:\\Users\\admin\\AppData\\Local\\Programs\\FreeCAD 26.3\\bin\\freecadcmd.exe" -c "exec(open(r'<pcb>\\enclosure\\enclosure.py', encoding='utf-8').read())"
Cần board STEP: <pcb>\\hardware\\build\\board.step (script tự xuất bằng kicad-cli nếu chưa có).

Hệ tọa độ: board nằm ở X 0..90, Y 0..70 (Y = 70 - y_KiCad, tức mép dưới board KiCad là Y=0, phía trước hộp),
Z = 0 là mặt dưới đáy hộp. Mọi kích thước tính bằng mm.

Số liệu lấy từ file PCB thật (vị trí lỗ, nút, LED, buzzer, cổng) và model 3D của KiCad (chiều cao linh kiện).
Các số ƯỚC LƯỢNG (cần đo linh kiện thật trước khi in) được đánh dấu  # ĐO.
"""
import os, math, subprocess
import FreeCAD as App
import Part, Mesh, MeshPart

V = App.Vector
ROOT = os.environ.get("PCB_ROOT", r"D:\study\University\Nam hoc 4\ki 1\LapTrinhPythonChoHeThongNhung\Final project\pcb")
OUT = os.path.join(ROOT, "enclosure")
BOARD_PCB = os.path.join(ROOT, "hardware", "esp32_energy_monitor.kicad_pcb")
BOARD_STEP = os.path.join(ROOT, "hardware", "build", "board.step")
KICAD_CLI = r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"

# ------------------------------------------------------------------ THAM SỐ
BW, BH = 90.0, 70.0        # board (Edge.Cuts), bo góc R3
WALL, FLOOR, LID_T = 2.2, 2.0, 2.0
GAP = 2.5                  # khe hở board ↔ thành trong (trái / trước / sau)
X_IN_MAX = 146.5           # thành trong bên phải: thân LCD kết thúc ở X 143.5
R_OUT = 3.0                # bo góc ngoài hộp
STANDOFF = 5.0             # cột đỡ board (chân THT lòi dưới board ≤ 1.9 mm)
PCB_T = 1.6
H_ABOVE = 22.0             # từ mặt board tới mặt dưới nắp: ESP32 ~16, đầu Dupont trên J2/J4 ~16.5 + chỗ uốn dây

Z_PCB_BOT = FLOOR + STANDOFF          # 7.0
Z_PCB_TOP = Z_PCB_BOT + PCB_T         # 8.6
Z_LID = Z_PCB_TOP + H_ABOVE           # 30.6 = đỉnh thành = mặt dưới nắp
Z_TOP = Z_LID + LID_T                 # 32.6

def ky(y_kicad):           # đổi y KiCad (đi xuống) → Y hộp (đi lên)
    return BH - y_kicad

# Vị trí trên board (tọa độ KiCad tương đối mép board, đọc từ esp32_energy_monitor.kicad_pcb)
MOUNT_HOLES = [(4.0, 4.0), (86.0, 4.0), (4.0, 66.0), (86.0, 66.0)]
SW_CENTERS = [(57.75, 62.70), (73.45, 62.70)]        # tâm thân Omron B3F (SW1 ON, SW2 OFF)
LED_C = (75.27, 49.50)                                # tâm LED 5 mm D1
BZ_C = (12.80, 50.00)                                 # tâm buzzer BZ1
U1_X, U1_PIN1_Y, U1_PIN19_Y = 45.0, 2.54, 48.26       # ESP32: hàng chân

# Ước lượng các module cắm (không có model 3D)                                  # ĐO
SOCKET_H, MALE_SPACER = 8.5, 2.5      # header cái 8.5 mm (model KiCad); nhựa header đực của module 2.5 mm
MOD_Z0 = Z_PCB_TOP + SOCKET_H + MALE_SPACER           # đáy PCB của ESP32 và của LCD: 19.6
ESP_TOP_DY, ESP_BOT_DY, ESP_W = 1.5, 6.5, 28.0        # DevKitC: 1.5 mm trên chân 1, 6.5 mm dưới chân 19, rộng 28  # ĐO
ESP_H = 5.0                                           # PCB module 1.6 + vỏ WROOM 3.1 / USB-C 3.2               # ĐO
USB_ZC = MOD_Z0 + 1.6 + 1.6                           # tâm cổng USB-C (cao 3.2 trên mặt PCB module)
LCD_X0, LCD_X1, LCD_YC, LCD_H = 85.5, 143.5, 24.89, 34.5   # thân LCD 58 × 34.5 (như bản vẽ Dwgs)        # ĐO
LCD_STACK = 1.6 + 2.6                                  # PCB LCD + tấm kính/đèn nền                             # ĐO
LCD_WIN = (37.0, 30.0)                                 # vùng hiển thị 35.04 × 28.03 (ST7735 1.8") + 1 mm mỗi bên
LCD_WIN_CX = (LCD_X0 + LCD_X1) / 2                     # giả định màn nằm giữa thân module                     # ĐO
B3F_H = 7.3                                            # B3F-4055: cao 7.3 mm tính từ mặt board                # ĐO

# ------------------------------------------------------------------ HÀM TIỆN ÍCH
def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

def rbox(x0, y0, z0, x1, y1, z1, r):
    b = box(x0, y0, z0, x1, y1, z1)
    vert = [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6]
    return b.makeFillet(r, vert) if r > 0 else b

def cyl(x, y, z0, z1, r):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))

def tube(x, y, z0, z1, r_out, r_in):
    return cyl(x, y, z0, z1, r_out).cut(cyl(x, y, z0 - 1, z1 + 1, r_in))

def rect_frustum(cx, cy, z0, w0, h0, z1, w1, h1):
    def rw(z, w, h):
        p = [V(cx - w / 2, cy - h / 2, z), V(cx + w / 2, cy - h / 2, z), V(cx + w / 2, cy + h / 2, z), V(cx - w / 2, cy + h / 2, z)]
        return Part.makePolygon(p + [p[0]])
    return Part.makeLoft([rw(z0, w0, h0), rw(z1, w1, h1)], True)

def engrave_text(text, x, y, z_top, size, depth):
    """Chữ khắc chìm (trả None nếu không dựng được chữ)."""
    try:
        chars = Part.makeWireString(text, "C:/Windows/Fonts/", "arialbd.ttf", size, 0)
        solids = []
        for wires in chars:
            if wires:
                f = Part.Face(wires, "Part::FaceMakerBullseye")
                solids.append(f.extrude(V(0, 0, depth + 1)))
        s = solids[0].multiFuse(solids[1:]) if len(solids) > 1 else solids[0]
        bb = s.BoundBox
        s.translate(V(x - (bb.XMin + bb.XMax) / 2, y - (bb.YMin + bb.YMax) / 2, z_top - depth))
        return s
    except Exception as e:      # font/API khác máy → bỏ chữ, không chặn việc xuất hộp
        LOG.append("  (bỏ chữ '%s': %s)" % (text, e))
        return None

LOG = []

# ------------------------------------------------------------------ HỘP ĐÁY
X_IN0, Y_IN0, Y_IN1 = -GAP, -GAP, BH + GAP
XO0, YO0, XO1, YO1 = X_IN0 - WALL, Y_IN0 - WALL, X_IN_MAX + WALL, Y_IN1 + WALL
# Trụ vít nắp ở 4 góc: tâm lùi 0.9 mm vào trong góc trong; cách cung bo R3 của board ≥ 0.5 mm.
BOSSES = [(X_IN0 + 0.9, Y_IN0 + 0.9), (X_IN0 + 0.9, Y_IN1 - 0.9), (X_IN_MAX - 0.9, Y_IN0 + 0.9), (X_IN_MAX - 0.9, Y_IN1 - 0.9)]
BOSS_R, PILOT_R, LID_HOLE_R = 3.0, 1.25, 1.7      # vít M3 tự ren vào lỗ Ø2.5; lỗ nắp Ø3.4

outer = rbox(XO0, YO0, 0, XO1, YO1, Z_LID, R_OUT)
base = outer.cut(box(X_IN0, Y_IN0, FLOOR, X_IN_MAX, Y_IN1, Z_LID + 1))

bosses = [cyl(x, y, FLOOR - 0.01, Z_LID, BOSS_R).common(outer) for x, y in BOSSES]
standoffs = [cyl(x, ky(y), FLOOR - 0.01, Z_PCB_BOT, 3.25) for x, y in MOUNT_HOLES]
# Gối đỡ đầu tự do của LCD (chỉ tì, không bắt vít). Cắt bỏ nếu mặt sau LCD có linh kiện chạm.    # ĐO
lcd_rest = cyl(LCD_X1 - 3.0, ky(LCD_YC), FLOOR - 0.01, MOD_Z0 - 0.3, 2.5)
base = base.multiFuse(bosses + standoffs + [lcd_rest])

cuts = []
cuts += [cyl(x, y, Z_LID - 12, Z_LID + 1, PILOT_R) for x, y in BOSSES]
cuts += [cyl(x, ky(y), Z_PCB_BOT - 6, Z_PCB_BOT + 1, PILOT_R) for x, y in MOUNT_HOLES]
W_OUT = WALL + 2
# Thành TRÁI: khe dây domino J3 (nguồn 5 V từ HLK-PM01) và khe dây relay J4 — mở từ mép trên xuống
cuts.append(box(XO0 - 1, ky(38.5), Z_PCB_TOP + 3.0, X_IN0 + 0.5, ky(26.5), Z_LID + 1))
cuts.append(box(XO0 - 1, ky(22.5), Z_PCB_TOP + 12.0, X_IN0 + 0.5, ky(9.0), Z_LID + 1))
# Thành TRƯỚC: lỗ USB-C của ESP32 + khe dây PZEM (J2)
cuts.append(box(U1_X - 7.5, YO0 - 1, USB_ZC - 4.2, U1_X + 7.5, Y_IN0 + 0.5, USB_ZC + 4.2))
cuts.append(box(89.0, YO0 - 1, Z_PCB_TOP + 12.0, 103.0, Y_IN0 + 0.5, Z_LID + 1))
base = base.cut(Part.makeCompound(cuts)).removeSplitter()

# ------------------------------------------------------------------ NẮP
lid = rbox(XO0, YO0, Z_LID, XO1, YO1, Z_TOP, R_OUT)
lcd_cy = ky(LCD_YC)
win_w, win_h = LCD_WIN
adds = [
    # Viền che quanh cửa sổ LCD, thả xuống tới ~1.8 mm trên mặt kính (ước lượng)
    box(LCD_WIN_CX - win_w / 2 - 1.6, lcd_cy - win_h / 2 - 1.6, Z_PCB_TOP + 17.0,
        LCD_WIN_CX + win_w / 2 + 1.6, lcd_cy + win_h / 2 + 1.6, Z_LID + 0.01),
    tube(LED_C[0], ky(LED_C[1]), Z_PCB_TOP + 12.6, Z_LID + 0.01, 4.2, 3.0),   # ống dẫn sáng LED
]
adds += [tube(x, ky(y), Z_LID - 6.0, Z_LID + 0.01, 5.25, 3.75) for x, y in SW_CENTERS]  # ống dẫn hướng nút
lid = lid.multiFuse(adds)
lcuts = [cyl(x, y, Z_LID - 1, Z_TOP + 1, LID_HOLE_R) for x, y in BOSSES]
lcuts.append(box(LCD_WIN_CX - win_w / 2, lcd_cy - win_h / 2, Z_PCB_TOP + 16.0, LCD_WIN_CX + win_w / 2, lcd_cy + win_h / 2, Z_LID + 0.4))
lcuts.append(rect_frustum(LCD_WIN_CX, lcd_cy, Z_LID + 0.39, win_w, win_h, Z_TOP + 0.01, win_w + 3.2, win_h + 3.2))  # vát 1.6 mm
lcuts += [cyl(x, ky(y), Z_LID - 7, Z_TOP + 1, 3.75) for x, y in SW_CENTERS]
lcuts.append(cyl(LED_C[0], ky(LED_C[1]), Z_LID - 1, Z_TOP + 1, 2.7))
bx, by = BZ_C[0], ky(BZ_C[1])
lcuts.append(cyl(bx, by, Z_LID - 1, Z_TOP + 1, 1.0))
lcuts += [cyl(bx + 3.6 * math.cos(math.radians(a)), by + 3.6 * math.sin(math.radians(a)), Z_LID - 1, Z_TOP + 1, 1.0) for a in range(0, 360, 60)]
for txt, (x, y) in zip(("ON", "OFF"), SW_CENTERS):
    t = engrave_text(txt, x, ky(y) - 8.3, Z_TOP, 3.5, 0.6)       # nhãn dưới nút (phía trên là lỗ LED)
    if t: lcuts.append(t)
t = engrave_text("ESP32 ENERGY MONITOR", 40.0, 60.0, Z_TOP, 4.5, 0.6)
if t: lcuts.append(t)
lid = lid.cut(Part.makeCompound(lcuts)).removeSplitter()

# ------------------------------------------------------------------ NÚT NHẤN NỐI DÀI (in 2 cái)
CAP_Z0 = Z_PCB_TOP + B3F_H + 0.05
def make_cap(x, y):
    stem = cyl(x, y, CAP_Z0, Z_TOP + 1.0, 3.5)          # Ø7 trong lỗ Ø7.5
    head = cyl(x, y, Z_TOP + 1.0, Z_TOP + 2.5, 5.25)    # mũ Ø10.5 nổi 1 mm trên nắp → không rơi vào hộp
    c = stem.fuse(head).removeSplitter()
    top = [e for e in c.Edges if abs(e.Vertexes[0].Point.z - (Z_TOP + 2.5)) < 1e-6]
    return c.makeFillet(0.6, top)
caps = [make_cap(x, ky(y)) for x, y in SW_CENTERS]

# ------------------------------------------------------------------ BOARD + MODULE (để kiểm va chạm)
if not os.path.exists(BOARD_STEP):
    env = dict(os.environ, KICAD_CONFIG_HOME=os.path.join(ROOT, "tools", "kicad_config"))
    subprocess.run([KICAD_CLI, "pcb", "export", "step", "--force", "--subst-models", "-o", BOARD_STEP, BOARD_PCB], env=env, check=True)
board = Part.Shape(); board.read(BOARD_STEP)
pcb_solid = max(board.Solids, key=lambda s: s.BoundBox.XLength * s.BoundBox.YLength)
pb = pcb_solid.BoundBox
board.translate(V(-pb.XMin, -pb.YMin, Z_PCB_TOP - pb.ZMax))

parts = {}
for i, s in enumerate(board.Solids):
    parts["board_step_%02d" % i] = s
esp_y0, esp_y1 = ky(U1_PIN19_Y + ESP_BOT_DY), ky(U1_PIN1_Y - ESP_TOP_DY)
parts["ESP32 module (ước lượng)"] = box(U1_X - ESP_W / 2, esp_y0, MOD_Z0, U1_X + ESP_W / 2, esp_y1, MOD_Z0 + ESP_H)
parts["Đầu cắm USB-C (ước lượng 12.4×6.5)"] = box(U1_X - 6.2, YO0 - 15, USB_ZC - 3.25, U1_X + 6.2, esp_y0, USB_ZC + 3.25)
parts["LCD module (ước lượng)"] = box(LCD_X0, ky(LCD_YC + LCD_H / 2), MOD_Z0, LCD_X1, ky(LCD_YC - LCD_H / 2), MOD_Z0 + LCD_STACK)
for ref, (x, y) in zip(("SW1", "SW2"), SW_CENTERS):
    parts[ref + " B3F thân"] = box(x - 6, ky(y) - 6, Z_PCB_TOP, x + 6, ky(y) + 6, Z_PCB_TOP + 3.5)
    parts[ref + " B3F núm"] = cyl(x, ky(y), Z_PCB_TOP + 3.5, Z_PCB_TOP + B3F_H, 1.9)
for ref, x, y0 in (("J4", 2.0, 12.0), ("J2", 88.0, 45.5)):          # đầu Dupont cái 1x4 cao 14 mm
    parts[ref + " đầu Dupont"] = box(x - 1.27, ky(y0 + 3 * 2.54 + 1.27), Z_PCB_TOP + 2.5, x + 1.27, ky(y0 - 1.27), Z_PCB_TOP + 16.5)

# ------------------------------------------------------------------ KIỂM TRA
def overlap(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0

LOG.insert(0, "Hộp: ngoài %.1f × %.1f × %.1f mm (cả nắp); trong %.1f × %.1f; mặt board Z=%.1f, mặt dưới nắp Z=%.1f"
           % (XO1 - XO0, YO1 - YO0, Z_TOP, X_IN_MAX - X_IN0, Y_IN1 - Y_IN0, Z_PCB_TOP, Z_LID))
bad = []
bodies = {"đáy": base, "nắp": lid, "nút 1": caps[0], "nút 2": caps[1]}
for pname, p in parts.items():
    for bname, b in bodies.items():
        v = overlap(p, b)
        if abs(v) > 0.01:
            bad.append("  VA CHẠM: %s ∩ %s = %.2f mm³" % (pname, bname, v))
v = overlap(base, lid)
if abs(v) > 0.01: bad.append("  VA CHẠM: đáy ∩ nắp = %.2f mm³" % v)
for i, c in enumerate(caps):
    v = overlap(c, lid)
    if abs(v) > 0.01: bad.append("  VA CHẠM: nút %d ∩ nắp = %.2f mm³" % (i + 1, v))
# Khoảng hở tối thiểu từ nắp / viền LCD / ống xuống linh kiện bên dưới
for pname in ("ESP32 module (ước lượng)", "LCD module (ước lượng)", "J4 đầu Dupont", "J2 đầu Dupont"):
    LOG.append("  hở %-34s ↔ nắp: %.2f mm" % (pname, parts[pname].distToShape(lid)[0]))
tallest = max(board.Solids, key=lambda s: s.BoundBox.ZMax)
LOG.append("  linh kiện cao nhất trên board: Z=%.2f (%.2f mm trên mặt board), hở tới nắp %.2f mm"
           % (tallest.BoundBox.ZMax, tallest.BoundBox.ZMax - Z_PCB_TOP, tallest.distToShape(lid)[0]))
LOG.append("  thể tích: đáy %.1f cm³, nắp %.1f cm³, nút %.2f cm³ ×2" % (base.Volume / 1000, lid.Volume / 1000, caps[0].Volume / 1000))
for n, s in (("đáy", base), ("nắp", lid), ("nút", caps[0])):
    LOG.append("  %s: hợp lệ=%s, số khối=%d" % (n, s.isValid(), len(s.Solids)))
LOG += bad or ["  Không có va chạm."]

# ------------------------------------------------------------------ XUẤT FILE
def stl(shape, name):
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.3, Relative=False)
    m.write(os.path.join(OUT, name))

stl(base, "enclosure_base.stl")                                         # in như đặt: miệng hộp hướng lên
lid_p = lid.copy(); lid_p.rotate(V(0, 0, 0), V(1, 0, 0), 180)          # nắp in úp: mặt ngoài nằm trên bàn in
lid_p.translate(V(0, 0, -lid_p.BoundBox.ZMin)); stl(lid_p, "enclosure_lid.stl")
cap_p = caps[0].copy(); cap_p.rotate(V(0, 0, 0), V(1, 0, 0), 180)     # nút in úp: mũ nằm trên bàn in
cap_p.translate(V(-cap_p.BoundBox.Center.x, -cap_p.BoundBox.Center.y, -cap_p.BoundBox.ZMin)); stl(cap_p, "button_cap_x2.stl")

doc = App.newDocument("enclosure")
for name, s in (("Base", base), ("Lid", lid), ("Cap_ON", caps[0]), ("Cap_OFF", caps[1]), ("Board", board)):
    doc.addObject("Part::Feature", name).Shape = s
for i, (pname, s) in enumerate(parts.items()):
    if not pname.startswith("board_step"):
        doc.addObject("Part::Feature", "Est_%02d" % i).Shape = s
doc.recompute()
doc.saveAs(os.path.join(OUT, "enclosure.FCStd"))
Part.export([doc.getObject(n) for n in ("Base", "Lid", "Cap_ON", "Cap_OFF", "Board")], os.path.join(OUT, "enclosure_assembly.step"))
App.closeDocument(doc.Name)

with open(os.path.join(OUT, "enclosure_check.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(LOG) + "\n")
