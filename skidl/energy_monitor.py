"""Netlist board đế ESP32 Energy Monitor (rev A) viết bằng SKiDL 3.0.

Chạy TRONG thư mục pcb\\skidl (skidl ghi *.log / *.erc vào thư mục hiện hành):
    cd "...\\pcb\\skidl"
    "C:\\Users\\admin\\miniconda3\\envs\\pcb\\python.exe" energy_monitor.py [--sch normal|labels] [--seed N]

Kết quả:
    energy_monitor.net                       netlist KiCad (nguồn cho layout)
    out_sch\\esp32_energy_monitor.kicad_sch   (chỉ khi có --sch) sơ đồ do schematizer vẽ

Bảng chân theo final\\final\\firmware\\micropython\\config.py (xem pcb\\docs\\design_notes.md).
KHÔNG có 220 V AC trên board: PZEM-004T là module riêng, chỉ nối phía TTL qua J2.
"""
import argparse
import os

import builtins

import skidl

from skidl import (
    ERC, KICAD10, Net, Part, generate_netlist, generate_schematic,
    lib_search_paths, set_default_tool,
)

NC = builtins.NC  # skidl đặt net no-connect vào builtins

HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.abspath(os.getcwd()) != HERE:
    raise SystemExit("Hãy chạy script trong thư mục pcb\\skidl (skidl ghi file vào thư mục hiện hành).")

set_default_tool(KICAD10)
lib_search_paths[KICAD10].append(os.path.normpath(os.path.join(HERE, "..", "lib")))

# ---------------------------------------------------------------- footprint
FP_R = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
FP_C = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
FP_CP = "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm"
FP_LED = "LED_THT:LED_D5.0mm"
FP_1N4148 = "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal"
FP_1N5819 = "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal"
FP_TO92 = "Package_TO_SOT_THT:TO-92_Inline_Wide"   # bước 2.54: khe pad ~1 mm, dễ hàn tay (bẻ chân ra)
FP_BUZ = "Buzzer_Beeper:Buzzer_12x9.5RM7.6"
FP_SW = "Button_Switch_THT:SW_SPST_Omron_B3F-40xx"      # Omron B3F-4055 12x12 mm
FP_ESP = "esp32_energy_monitor:ESP32_DevKit_38pin_W25.4mm"
FP_TERM = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"


def R(ref, value):
    return Part("Device", "R", ref=ref, value=value, footprint=FP_R)


def C(ref, value):
    return Part("Device", "C", ref=ref, value=value, footprint=FP_C)


def CP(ref, value):
    return Part("Device", "C_Polarized", ref=ref, value=value, footprint=FP_CP)


def header(ref, n, value, female=False):
    kind = "PinSocket" if female else "PinHeader"
    fp = f"Connector_{kind}_2.54mm:{kind}_1x{n:02d}_P2.54mm_Vertical"
    return Part("Connector_Generic", f"Conn_01x{n:02d}", ref=ref, value=value, footprint=fp)


# --------------------------------------------------------------------- nets
v5 = Net("+5V")          # = chân 5V của DevKit (USB qua diode của DevKit, hoặc J3 qua D3)
v3 = Net("+3V3")         # = chân 3V3 của DevKit (ổn áp trên DevKit)
gnd = Net("GND")
v5_in = Net("+5V_EXT")   # 5 V ngoài trước diode chống ngược

lcd_sck = Net("LCD_SCK")      # GPIO18
lcd_mosi = Net("LCD_MOSI")    # GPIO23
lcd_cs = Net("LCD_CS")        # GPIO5 (strapping -> kéo lên 10k)
lcd_dc = Net("LCD_DC")        # GPIO21
lcd_rst = Net("LCD_RST")      # GPIO22
relay_in = Net("RELAY_IN")    # GPIO26, relay kích mức thấp
btn_on = Net("BTN_ON")        # GPIO32
btn_off = Net("BTN_OFF")      # GPIO33
led_gpio = Net("LED_STAT")    # GPIO2
led_a = Net("LED_A")
buz_pwm = Net("BUZ_PWM")      # GPIO25
buz_b = Net("BUZ_B")
buz_c = Net("BUZ_C")
pzem_tx = Net("PZEM_TX_5V")   # chân TX của PZEM (mức 5 V)
uart2_rx = Net("UART2_RX")    # GPIO16 sau cầu chia 1k/2k
uart2_tx = Net("UART2_TX")    # GPIO17 -> chân RX của PZEM

# -------------------------------------------------------------------- ESP32
# DevKit 38 chân (DevKitC, USB-C, CP2102) theo "Danh sách linh kiện.docx"
u1 = Part("esp32_energy_monitor", "ESP32_DevKit_38pin", ref="U1",
          value="ESP32_DevKit_38pin", footprint=FP_ESP)
pin = {p.name: p for p in u1.pins}
# DevKit có 3 chân tên GND, lấy theo số chân.
u1[14] += gnd
u1[32] += gnd
u1[38] += gnd
pin["5V"] += v5
pin["3V3"] += v3
pin["IO18"] += lcd_sck
pin["IO23"] += lcd_mosi
pin["IO5"] += lcd_cs
pin["IO21"] += lcd_dc
pin["IO22"] += lcd_rst
pin["IO26"] += relay_in
pin["IO32"] += btn_on
pin["IO33"] += btn_off
pin["IO2"] += led_gpio
pin["IO25"] += buz_pwm
pin["RX2/IO16"] += uart2_rx
pin["TX2/IO17"] += uart2_tx
# Không dùng. IO19 = MISO của SPI(2), code chiếm nên để trống. IO0 = strapping (nút BOOT).
# SD0..SD3/CMD/CLK nối flash trong module: tuyệt đối không dùng.
for name in ("EN", "VP/IO36", "VN/IO39", "IO34", "IO35", "IO27", "IO14", "IO12", "IO13",
             "SD2/IO9", "SD3/IO10", "CMD/IO11", "TX0/IO1", "RX0/IO3", "IO19", "IO4", "IO0",
             "IO15", "SD1/IO8", "SD0/IO7", "CLK/IO6"):
    pin[name] += NC

# ---------------------------------------------------------- J1 LCD ST7735
# Thứ tự in trên module (trái->phải): GND VDD SCL SDA RST DC CS BLK
j1 = header("J1", 8, "LCD_ST7735", female=True)
j1[1] += gnd
j1[2] += v3          # VDD
j1[3] += lcd_sck     # SCL
j1[4] += lcd_mosi    # SDA
j1[5] += lcd_rst     # RST
j1[6] += lcd_dc      # DC
j1[7] += lcd_cs      # DS = CS
j1[8] += v3          # BLK: đèn nền luôn sáng (code không điều khiển)
c1 = C("C1", "100n")
c2 = CP("C2", "10u")
v3 & c1 & gnd
c2[1] += v3
c2[2] += gnd
r6 = R("R6", "10k")  # kéo lên CS: GPIO5 là chân strapping, LCD không bị chọn khi boot
v3 & r6 & lcd_cs

# ------------------------------------------------------------- LED trạng thái
r1 = R("R1", "330")
d1 = Part("Device", "LED", ref="D1", value="LED_5mm", footprint=FP_LED)
led_gpio & r1 & led_a
d1["A"] += led_a
d1["K"] += gnd

# --------------------------------------------------------------- Buzzer
# Buzzer chủ động 5 V, NPN S8050 kéo xuống. R3 giữ transistor tắt khi GPIO25 thả nổi lúc boot.
r2 = R("R2", "1k")
r3 = R("R3", "10k")
q1 = Part("Transistor_BJT", "S8050", ref="Q1", value="S8050", footprint=FP_TO92)
bz1 = Part("Device", "Buzzer", ref="BZ1", value="Buzzer_5V_active", footprint=FP_BUZ)
d2 = Part("Device", "D", ref="D2", value="1N4148", footprint=FP_1N4148)
buz_pwm & r2 & buz_b
buz_b & r3 & gnd
q1["B"] += buz_b
q1["E"] += gnd
q1["C"] += buz_c
bz1["+"] += v5
bz1["-"] += buz_c
d2["K"] += v5        # diode xả ngược song song buzzer
d2["A"] += buz_c

# --------------------------------------------------------------- Nút nhấn
sw1 = Part("Switch", "SW_Push", ref="SW1", value="ON", footprint=FP_SW)
sw2 = Part("Switch", "SW_Push", ref="SW2", value="OFF", footprint=FP_SW)
btn_on & sw1 & gnd      # pull-up trong ESP32, nhấn = GND
btn_off & sw2 & gnd

# ------------------------------------------------------------ J4 Relay header
# Module RY-RL5V101 có optocoupler + jumper VCC-JD_VCC: RÚT jumper, VCC (phía opto) = 3V3
# để mức cao 3.3 V tắt hẳn opto; JD-VCC (cuộn relay) = 5 V.
j4 = header("J4", 4, "RELAY")
j4[1] += v5          # JD-VCC
j4[2] += v3          # VCC
j4[3] += relay_in    # IN
j4[4] += gnd
r7 = R("R7", "10k")     # giữ IN = mức cao (relay nhả) khi ESP32 đang boot/reset
v3 & r7 & relay_in

# ------------------------------------------------------------- J2 PZEM (TTL)
j2 = header("J2", 4, "PZEM_TTL")
j2[1] += v5
j2[2] += pzem_tx        # nối chân TX của PZEM
j2[3] += uart2_tx       # nối chân RX của PZEM
j2[4] += gnd
r4 = R("R4", "1k")
r5 = R("R5", "2k")
pzem_tx & r4 & uart2_rx     # 5 V * 2k/(1k+2k) = 3.33 V vào GPIO16
uart2_rx & r5 & gnd

# ------------------------------------------------------ J3 nguồn 5 V ngoài
# Domino vặn vít 5.08 mm, nhận 5 V từ HLK-PM01 (module AC/DC nằm ngoài board)
j3 = Part("Connector", "Screw_Terminal_01x02", ref="J3", value="5V_IN", footprint=FP_TERM)
j3[1] += v5_in
j3[2] += gnd
d3 = Part("Device", "D", ref="D3", value="1N5819", footprint=FP_1N5819)
d3["A"] += v5_in
d3["K"] += v5
c3 = C("C3", "100n")
c4 = CP("C4", "47u")
v5 & c3 & gnd
c4[1] += v5
c4[2] += gnd

# --------------------------------------------- Cờ nguồn cho ERC
# +5V đến từ USB qua DevKit hoặc từ J3 qua D3 (chân thụ động) -> cần PWR_FLAG.
for net in (v5, gnd):
    flag = Part("power", "PWR_FLAG", footprint="")
    flag[1] += net


def _empty_fp(part):
    """PWR_FLAG chỉ là cờ ERC, không có footprint; linh kiện khác thiếu footprint là lỗi."""
    if part.name == "PWR_FLAG":
        return
    raise SystemExit(f"Thiếu footprint: {part.ref} ({part.name})")


skidl.empty_footprint_handler = _empty_fp
# Tag cố định = refdes, để đồng bộ sơ đồ <-> PCB ổn định giữa các lần chạy.
for _p in builtins.default_circuit.parts:
    _p.tag = _p.ref


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sch", choices=["normal", "labels"], help="vẽ sơ đồ bằng schematizer")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--tries", type=int, default=1)
    args = ap.parse_args()

    ERC()
    generate_netlist(file_="energy_monitor.net")
    if args.sch:
        generate_schematic(filepath=os.path.join(HERE, "out_sch"), top_name="esp32_energy_monitor",
                           title="ESP32 Energy Monitor - base board", mode=args.sch,
                           seed=args.seed, tries=args.tries)


if __name__ == "__main__":
    main()
