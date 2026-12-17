"""Tạo thư viện riêng của dự án: symbol + footprint ESP32 DevKit 38 chân (USB-C, CP2102).

Chạy:  python make_lib.py   (Python bất kỳ, không cần KiCad)
Ghi đè: esp32_energy_monitor.kicad_sym và esp32_energy_monitor.pretty/ESP32_DevKit_38pin_W25.4mm.kicad_mod

Thứ tự chân theo ảnh module trong "Danh sách linh kiện.docx" (sơ đồ chân kiểu ESP32-DevKitC V4),
anten ở trên, nhìn mặt linh kiện. Số chân theo ảnh của người bán:
  Trái, chân 1..19 (trên->dưới):  3V3 EN VP VN 34 35 32 33 25 26 27 14 12 GND 13 SD2 SD3 CMD 5V
  Phải, chân 38..20 (trên->dưới): GND 23 22 TX0 RX0 21 GND 19 18 5 17 16 4 0 2 15 SD1 SD0 CLK
Hai hàng cách nhau 25.4 mm (người dùng đo trên module thật), bước chân 2.54 mm.
"""
import os
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = "esp32_energy_monitor"
SYM_NAME = "ESP32_DevKit_38pin"
FP_NAME = "ESP32_DevKit_38pin_W25.4mm"

N_ROW = 19
# (tên trên symbol = nhãn silkscreen [/ GPIO], kiểu điện), từ trên xuống
LEFT = [
    ("3V3", "power_out"), ("EN", "input"), ("VP/IO36", "input"), ("VN/IO39", "input"),
    ("IO34", "input"), ("IO35", "input"), ("IO32", "bidirectional"), ("IO33", "bidirectional"),
    ("IO25", "bidirectional"), ("IO26", "bidirectional"), ("IO27", "bidirectional"),
    ("IO14", "bidirectional"), ("IO12", "bidirectional"), ("GND", "power_in"),
    ("IO13", "bidirectional"), ("SD2/IO9", "bidirectional"), ("SD3/IO10", "bidirectional"),
    ("CMD/IO11", "bidirectional"), ("5V", "power_in"),
]
RIGHT = [
    ("GND", "power_in"), ("IO23", "bidirectional"), ("IO22", "bidirectional"),
    ("TX0/IO1", "bidirectional"), ("RX0/IO3", "bidirectional"), ("IO21", "bidirectional"),
    ("GND", "power_in"), ("IO19", "bidirectional"), ("IO18", "bidirectional"),
    ("IO5", "bidirectional"), ("TX2/IO17", "bidirectional"), ("RX2/IO16", "bidirectional"),
    ("IO4", "bidirectional"), ("IO0", "bidirectional"), ("IO2", "bidirectional"),
    ("IO15", "bidirectional"), ("SD1/IO8", "bidirectional"), ("SD0/IO7", "bidirectional"),
    ("CLK/IO6", "bidirectional"),
]
assert len(LEFT) == len(RIGHT) == N_ROW


def pin_number(side, i):
    """Số chân theo ảnh người bán: trái 1..19 từ trên xuống, phải 38..20 từ trên xuống."""
    return i + 1 if side == "L" else 2 * N_ROW - i


# [(số chân, "L"/"R", tên, kiểu)] — dùng chung cho check_schematic.py (bảng chân)
PINS = [(pin_number("L", i), "L", n, t) for i, (n, t) in enumerate(LEFT)] + \
       [(pin_number("R", i), "R", n, t) for i, (n, t) in enumerate(RIGHT)]

PITCH = 2.54
ROW_SPACING = 25.4          # khoảng cách tâm 2 hàng chân (người dùng đo trên module thật)
PAD_SIZE, DRILL = 1.7, 1.0  # giống PinSocket_1x19_P2.54mm_Vertical của KiCad

# --- Kích thước thân DevKit: ƯỚC LƯỢNG (theo ESP32-DevKitC V4), chỉ để vẽ Fab/Courtyard ----
MODULE_W = 28.0        # bề rộng board DevKit
MODULE_TOP = 1.5       # từ tâm chân 1 (3V3) lên mép module phía anten
MODULE_BOTTOM = 6.5    # từ tâm chân 19 (5V) xuống đầu cổng USB-C (tính cả phần nhô ra)
ANT_BELOW_PIN1 = 5.5   # anten WROOM kéo xuống tới ~5.5 mm dưới tâm chân 1 (giữa 2 hàng)


def u():
    return str(uuid.uuid4())


def font(size=1.27, thick=None):
    t = f" (thickness {thick})" if thick else ""
    return f"(effects (font (size {size} {size}){t}))"


# ----------------------------------------------------------------- symbol
def make_symbol():
    half_w = 10.16
    pin_len = 2.54
    top = (N_ROW - 1) / 2 * PITCH   # chân trên cùng
    lines = []
    for side, rows, x, ang in (("L", LEFT, -(half_w + pin_len), 0), ("R", RIGHT, half_w + pin_len, 180)):
        for i, (name, etype) in enumerate(rows):
            y = top - i * PITCH
            lines.append(
                f'\t\t\t(pin {etype} line (at {x:.2f} {y:.2f} {ang}) (length {pin_len})'
                f' (name "{name}" {font()}) (number "{pin_number(side, i)}" {font()}))'
            )
    box_t, box_b = top + PITCH, -top - PITCH
    hide = "(hide yes) "
    sym = f"""(kicad_symbol_lib
	(version 20251024)
	(generator "make_lib.py")
	(generator_version "10.0")
	(symbol "{SYM_NAME}"
		(pin_names (offset 1.016))
		(exclude_from_sim no)
		(in_bom yes)
		(on_board yes)
		(property "Reference" "U" (at 0 {box_t + 1.27:.2f} 0) {font()})
		(property "Value" "{SYM_NAME}" (at 0 {box_b - 1.27:.2f} 0) {font()})
		(property "Footprint" "{LIB}:{FP_NAME}" (at 0 {box_b - 3.81:.2f} 0) {hide}{font()})
		(property "Datasheet" "" (at 0 0 0) {hide}{font()})
		(property "Description" "ESP32 DevKit 38 chan (DevKitC, USB-C, CP2102), 2 hang cach 25.4 mm, cam qua 2 header cai 1x19" (at 0 0 0) {hide}{font()})
		(property "ki_keywords" "ESP32 DevKitC WROOM 38pin" (at 0 0 0) {hide}{font()})
		(symbol "{SYM_NAME}_0_1"
			(rectangle (start {-half_w} {box_t:.2f}) (end {half_w} {box_b:.2f})
				(stroke (width 0.254) (type default)) (fill (type background)))
			(text "ANTENNA" (at 0 {box_t - 1.27:.2f} 0) {font(1.0)})
		)
		(symbol "{SYM_NAME}_1_1"
{chr(10).join(lines)}
		)
		(embedded_fonts no)
	)
)
"""
    path = os.path.join(HERE, f"{LIB}.kicad_sym")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(sym)
    return path


# -------------------------------------------------------------- footprint
def pad_xy(n):
    """Tọa độ pad n (gốc = tâm vùng chân, trục y hướng xuống như pcbnew)."""
    mid = (N_ROW - 1) / 2
    if n <= N_ROW:                                   # trái: 1 ở trên
        return -ROW_SPACING / 2, (n - 1 - mid) * PITCH
    return ROW_SPACING / 2, (2 * N_ROW - n - mid) * PITCH   # phải: 38 ở trên


def line(x1, y1, x2, y2, layer, w):
    return (f'\t(fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f})'
            f' (stroke (width {w}) (type solid)) (layer "{layer}") (uuid "{u()}"))')


def rect(x1, y1, x2, y2, layer, w):
    return (f'\t(fp_rect (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f})'
            f' (stroke (width {w}) (type solid)) (fill no) (layer "{layer}") (uuid "{u()}"))')


def text(s, x, y, layer, size=1.0, rot=0, just=None):
    j = f" (justify {just})" if just else ""
    return (f'\t(fp_text user "{s}" (at {x:.3f} {y:.3f} {rot}) (layer "{layer}") (uuid "{u()}")'
            f' (effects (font (size {size} {size}) (thickness 0.15)){j}))')


def make_footprint():
    y_top = pad_xy(1)[1]          # tâm chân 1 / 38
    y_bot = pad_xy(N_ROW)[1]      # tâm chân 19 / 20
    hx = ROW_SPACING / 2
    out = []
    # Silkscreen: khung quanh mỗi hàng socket (cách mép pad >= 0.2 mm), vạch chân 1
    s = PITCH / 2 + 0.11
    for x in (-hx, hx):
        out.append(rect(x - s, y_top - s, x + s, y_bot + s, "F.SilkS", 0.12))
    out.append(line(-hx - s - 0.9, y_top, -hx - s - 0.3, y_top, "F.SilkS", 0.12))
    # Nhãn tên chân trên silkscreen, phía trong 2 hàng (bỏ hàng có vùng anten ở giữa vẫn ghi được)
    for i, (name, _) in enumerate(LEFT):
        out.append(text(name.split("/")[0], -hx + 2.2, y_top + i * PITCH, "F.SilkS", 0.8, just="left"))
    for i, (name, _) in enumerate(RIGHT):
        out.append(text(name.split("/")[0], hx - 2.2, y_top + i * PITCH, "F.SilkS", 0.8, just="right"))
    out.append(text("ANTENNA", 0, y_top + 1.0, "F.SilkS", 1.0))
    out.append(text("USB", 0, y_bot - 1.0, "F.SilkS", 1.0))
    # Fab: thân DevKit + vùng anten (ước lượng)
    mw = MODULE_W / 2
    out.append(rect(-mw, y_top - MODULE_TOP, mw, y_bot + MODULE_BOTTOM, "F.Fab", 0.1))
    out.append(rect(-9.0, y_top - MODULE_TOP, 9.0, y_top + ANT_BELOW_PIN1, "F.Fab", 0.1))
    out.append(text("${REFERENCE}", 0, 0, "F.Fab", 1.0))
    # Courtyard: bao thân module + 0.5 mm
    c = 0.5
    out.append(rect(-mw - c, y_top - MODULE_TOP - c, mw + c, y_bot + MODULE_BOTTOM + c, "F.CrtYd", 0.05))
    # Pad
    pads = []
    for n in range(1, 2 * N_ROW + 1):
        x, y = pad_xy(n)
        shape = "rect" if n == 1 else "circle"
        pads.append(
            f'\t(pad "{n}" thru_hole {shape} (at {x:.3f} {y:.3f}) (size {PAD_SIZE} {PAD_SIZE})'
            f' (drill {DRILL}) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (uuid "{u()}"))'
        )
    model = "${KICAD10_3DMODEL_DIR}/Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x19_P2.54mm_Vertical.step"
    models = []
    for x in (-hx, hx):
        # Gốc model socket = chân trên cùng; offset 3D dùng trục Y hướng lên.
        models.append(f'\t(model "{model}" (offset (xyz {x:.3f} {-y_top:.3f} 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    fp = f"""(footprint "{FP_NAME}"
	(version 20260206)
	(generator "make_lib.py")
	(generator_version "10.0")
	(layer "F.Cu")
	(descr "ESP32 DevKit 38 chan (DevKitC, USB-C) cam qua 2 header cai 1x19 P2.54mm, 2 hang cach {ROW_SPACING} mm. Than module va vung anten tren lop Fab la uoc luong.")
	(tags "ESP32 DevKitC 38pin socket")
	(property "Reference" "REF**" (at 0 {y_top - MODULE_TOP - 1.5:.3f} 0) (layer "F.SilkS") (uuid "{u()}") {font(1, 0.15)})
	(property "Value" "{FP_NAME}" (at 0 {y_bot + MODULE_BOTTOM + 1.5:.3f} 0) (layer "F.Fab") (uuid "{u()}") {font(1, 0.15)})
	(property "Datasheet" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{u()}") {font()})
	(property "Description" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{u()}") {font()})
	(attr through_hole)
{chr(10).join(out)}
{chr(10).join(pads)}
{chr(10).join(models)}
)
"""
    d = os.path.join(HERE, f"{LIB}.pretty")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, f"{FP_NAME}.kicad_mod")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(fp)
    return path


if __name__ == "__main__":
    print(make_symbol())
    print(make_footprint())
