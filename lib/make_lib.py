"""Tạo thư viện riêng của dự án: symbol + footprint ESP32 DevKit 30 chân.

Chạy:  python make_lib.py   (Python bất kỳ, không cần KiCad)
Ghi đè: esp32_energy_monitor.kicad_sym và esp32_energy_monitor.pretty/*.kicad_mod

Thứ tự chân lấy theo silkscreen board DOIT ESP32 DevKit V1 30 chân mà người dùng đã
xác nhận (anten ở trên, nhìn mặt linh kiện):
  Trái  (trên->dưới): EN VP VN D34 D35 D32 D33 D25 D26 D27 D14 D12 D13 GND VIN
  Phải  (trên->dưới): D23 D22 TX0 RX0 D21 D19 D18 D5 TX2 RX2 D4 D2 D15 GND 3V3
Đánh số: chân 1..15 = cột trái từ trên xuống, 16..30 = cột phải từ trên xuống.
Hai hàng cách nhau 25.4 mm (đã xác nhận), bước chân 2.54 mm.
"""
import os
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = "esp32_energy_monitor"
SYM_NAME = "ESP32_DevKit_30pin"
FP_NAME = "ESP32_DevKit_30pin_W25.4mm"

# (tên trên symbol = tên silkscreen [+ GPIO], kiểu điện)
LEFT = [
    ("EN", "input"), ("VP/IO36", "input"), ("VN/IO39", "input"),
    ("D34", "input"), ("D35", "input"), ("D32", "bidirectional"),
    ("D33", "bidirectional"), ("D25", "bidirectional"), ("D26", "bidirectional"),
    ("D27", "bidirectional"), ("D14", "bidirectional"), ("D12", "bidirectional"),
    ("D13", "bidirectional"), ("GND", "power_in"), ("VIN", "power_in"),
]
RIGHT = [
    ("D23", "bidirectional"), ("D22", "bidirectional"), ("TX0/IO1", "bidirectional"),
    ("RX0/IO3", "bidirectional"), ("D21", "bidirectional"), ("D19", "bidirectional"),
    ("D18", "bidirectional"), ("D5", "bidirectional"), ("TX2/IO17", "bidirectional"),
    ("RX2/IO16", "bidirectional"), ("D4", "bidirectional"), ("D2", "bidirectional"),
    ("D15", "bidirectional"), ("GND", "power_in"), ("3V3", "power_out"),
]
assert len(LEFT) == len(RIGHT) == 15

PITCH = 2.54
ROW_SPACING = 25.4          # khoảng cách tâm 2 hàng chân (đã xác nhận)
PAD_SIZE, DRILL = 1.7, 1.0  # giống PinSocket_1x15_P2.54mm_Vertical của KiCad

# --- Kích thước thân DevKit: CHƯA ĐO, chỉ để vẽ lớp Fab/Courtyard -------------
# Sửa 3 số này theo thước kẹp rồi chạy lại script.
MODULE_W = 28.3        # bề rộng board DevKit
MODULE_TOP = 11.0      # từ tâm chân 1 (EN) lên mép đầu anten
MODULE_BOTTOM = 4.5    # từ tâm chân 15 (VIN) xuống mép đầu USB


def u():
    return str(uuid.uuid4())


def font(size=1.27, thick=None):
    t = f" (thickness {thick})" if thick else ""
    return f"(effects (font (size {size} {size}){t}))"


# ----------------------------------------------------------------- symbol
def make_symbol():
    half_w = 10.16
    pin_len = 2.54
    top = 7 * PITCH  # chân trên cùng y = +17.78
    lines = []
    for i, (name, etype) in enumerate(LEFT):
        y = top - i * PITCH
        lines.append(
            f'\t\t\t(pin {etype} line (at {-(half_w + pin_len):.2f} {y:.2f} 0) (length {pin_len})'
            f' (name "{name}" {font()}) (number "{i + 1}" {font()}))'
        )
    for i, (name, etype) in enumerate(RIGHT):
        y = top - i * PITCH
        lines.append(
            f'\t\t\t(pin {etype} line (at {half_w + pin_len:.2f} {y:.2f} 180) (length {pin_len})'
            f' (name "{name}" {font()}) (number "{i + 16}" {font()}))'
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
		(property "Description" "DOIT ESP32 DevKit V1, 30 chan, 2 hang cach 25.4 mm, cam qua 2 header cai 1x15" (at 0 0 0) {hide}{font()})
		(property "ki_keywords" "ESP32 DevKit DOIT 30pin" (at 0 0 0) {hide}{font()})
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
    if n <= 15:
        return -ROW_SPACING / 2, (n - 8) * PITCH
    return ROW_SPACING / 2, (n - 23) * PITCH


def line(x1, y1, x2, y2, layer, w):
    return (f'\t(fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f})'
            f' (stroke (width {w}) (type solid)) (layer "{layer}") (uuid "{u()}"))')


def rect(x1, y1, x2, y2, layer, w):
    return (f'\t(fp_rect (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f})'
            f' (stroke (width {w}) (type solid)) (fill no) (layer "{layer}") (uuid "{u()}"))')


def text(s, x, y, layer, size=1.0, rot=0):
    return (f'\t(fp_text user "{s}" (at {x:.3f} {y:.3f} {rot}) (layer "{layer}") (uuid "{u()}")'
            f' {font(size, 0.15)})')


def make_footprint():
    y_top = -7 * PITCH           # tâm chân 1
    y_bot = 7 * PITCH            # tâm chân 15
    hx = ROW_SPACING / 2
    out = []
    # Silkscreen: khung quanh mỗi hàng socket (cách mép pad >= 0.2 mm), mũi tên chân 1
    s = PITCH / 2 + 0.11
    for x in (-hx, hx):
        out.append(rect(x - s, y_top - s, x + s, y_bot + s, "F.SilkS", 0.12))
    out.append(line(-hx - s - 0.9, y_top, -hx - s - 0.3, y_top, "F.SilkS", 0.12))
    # Nhãn tên chân trên silkscreen, phía trong 2 hàng
    for i, (name, _) in enumerate(LEFT):
        out.append(text(name.split("/")[0], -hx + 2.2, y_top + i * PITCH, "F.SilkS", 0.8)
                   .replace(font(0.8, 0.15), "(effects (font (size 0.8 0.8) (thickness 0.15)) (justify left))"))
    for i, (name, _) in enumerate(RIGHT):
        out.append(text(name.split("/")[0], hx - 2.2, y_top + i * PITCH, "F.SilkS", 0.8)
                   .replace(font(0.8, 0.15), "(effects (font (size 0.8 0.8) (thickness 0.15)) (justify right))"))
    out.append(text("ANTENNA", 0, y_top - MODULE_TOP + 2.0, "F.SilkS", 1.0))
    out.append(text("USB", 0, y_bot + MODULE_BOTTOM - 1.5, "F.SilkS", 1.0))
    # Fab: thân DevKit (kích thước ước lượng, xem MODULE_*)
    mw = MODULE_W / 2
    out.append(rect(-mw, y_top - MODULE_TOP, mw, y_bot + MODULE_BOTTOM, "F.Fab", 0.1))
    out.append(text("${REFERENCE}", 0, 0, "F.Fab", 1.0))
    # Courtyard: bao thân module + 0.5 mm
    c = 0.5
    out.append(rect(-mw - c, y_top - MODULE_TOP - c, mw + c, y_bot + MODULE_BOTTOM + c, "F.CrtYd", 0.05))
    # Pad
    pads = []
    for n in range(1, 31):
        x, y = pad_xy(n)
        shape = "rect" if n == 1 else "circle"
        pads.append(
            f'\t(pad "{n}" thru_hole {shape} (at {x:.3f} {y:.3f}) (size {PAD_SIZE} {PAD_SIZE})'
            f' (drill {DRILL}) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (uuid "{u()}"))'
        )
    model = "${KICAD10_3DMODEL_DIR}/Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x15_P2.54mm_Vertical.step"
    models = []
    for x in (-hx, hx):
        # Gốc model socket = chân 1; offset 3D dùng trục Y hướng lên.
        models.append(f'\t(model "{model}" (offset (xyz {x:.3f} {-y_top:.3f} 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    fp = f"""(footprint "{FP_NAME}"
	(version 20260206)
	(generator "make_lib.py")
	(generator_version "10.0")
	(layer "F.Cu")
	(descr "DOIT ESP32 DevKit V1 30 chan cam qua 2 header cai 1x15 P2.54mm, 2 hang cach {ROW_SPACING} mm. Than module tren lop Fab la uoc luong.")
	(tags "ESP32 DevKit 30pin socket")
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
