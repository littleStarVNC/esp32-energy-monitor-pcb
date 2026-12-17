"""Kiểm tra sơ đồ và xuất tài liệu Giai đoạn 3.

1. kicad-cli sch upgrade  -> lưu file theo định dạng gốc của KiCad 10
2. kicad-cli sch erc      -> phải 0 lỗi, 0 cảnh báo  (pcb/docs/erc_report.txt)
3. kicad-cli sch export netlist, so với netlist SKiDL: cùng tập chân trên từng net,
   cùng tên net, cùng footprint/giá trị; không có net 1 chân.
4. Xuất PDF sơ đồ + bảng net -> chân ESP32 (md + csv) vào pcb/docs.

Chạy trong pcb\\skidl (không import skidl nên không sinh file log):
    "C:\\Users\\admin\\miniconda3\\envs\\pcb\\python.exe" check_schematic.py
"""
import csv
import json
import os
import subprocess
import sys

from make_schematic import load_netlist, parse, find, first

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.normpath(os.path.join(HERE, ".."))
SCH = os.path.join(PCB, "hardware", "esp32_energy_monitor.kicad_sch")
DOCS = os.path.join(PCB, "docs")
BUILD = os.path.join(HERE, "build")
CLI = r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
ENV = dict(os.environ,
           KICAD_CONFIG_HOME=os.path.join(PCB, "tools", "kicad_config"),
           KICAD10_SYMBOL_DIR=r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\share\kicad\symbols",
           KICAD10_FOOTPRINT_DIR=r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints")

errors = []


def cli(*args):
    r = subprocess.run([CLI, *args], env=ENV, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        raise SystemExit(f"kicad-cli lỗi: {' '.join(args[:3])}")
    return r.stdout


def kicad_netlist(path):
    root = parse(open(path, encoding="utf-8").read())
    comps = {}
    for c in find(first(root, "components"), "comp"):
        ref = first(c, "ref")[1]
        fp = first(c, "footprint")
        comps[ref] = {"value": first(c, "value")[1], "footprint": fp[1] if fp else ""}
    nets = {}
    for net in find(first(root, "nets"), "net"):
        name = first(net, "name")[1]
        nets[name] = [(first(n, "ref")[1], first(n, "pin")[1]) for n in find(net, "node")]
    return comps, nets


def main():
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(DOCS, exist_ok=True)

    # 1. định dạng gốc KiCad 10
    cli("sch", "upgrade", "--force", SCH)

    # 2. ERC
    erc_json = os.path.join(BUILD, "erc.json")
    cli("sch", "erc", "--severity-all", "--format", "json", "-o", erc_json, SCH)
    cli("sch", "erc", "--severity-all", "-o", os.path.join(DOCS, "erc_report.txt"), SCH)
    erc = json.load(open(erc_json, encoding="utf-8"))
    viol = [v for s in erc.get("sheets", []) for v in s.get("violations", [])]
    print(f"ERC: {len(viol)} vi phạm")
    for v in viol:
        errors.append(f"ERC {v.get('severity')}: {v.get('description')}")

    # 3. so netlist
    knet = os.path.join(BUILD, "from_schematic.net")
    cli("sch", "export", "netlist", "--format", "kicadsexpr", "-o", knet, SCH)
    s_comps, s_nets, _ = load_netlist(os.path.join(HERE, "energy_monitor.net"))
    k_comps, k_nets = kicad_netlist(knet)

    real = lambda ref: not ref.startswith("#")  # noqa: E731
    sk = {name: frozenset(n for n in nodes if real(n[0])) for name, nodes in s_nets.items()}
    sk = {k: v for k, v in sk.items() if v}
    kk = {}
    for name, nodes in k_nets.items():
        nodes = frozenset(n for n in nodes if real(n[0]))
        if name.startswith("unconnected-"):
            continue
        if len(nodes) <= 1:
            errors.append(f"Net 1 chân trong sơ đồ: {name} {sorted(nodes)}")
        kk[name.lstrip("/")] = nodes
    if set(sk) != set(kk):
        errors.append(f"Tên net khác nhau: chỉ SKiDL {sorted(set(sk) - set(kk))}, chỉ sơ đồ {sorted(set(kk) - set(sk))}")
    for name in sorted(set(sk) & set(kk)):
        if sk[name] != kk[name]:
            errors.append(f"Net {name} khác: SKiDL {sorted(sk[name])} / sơ đồ {sorted(kk[name])}")
    for name, nodes in sk.items():
        if len(nodes) <= 1:
            errors.append(f"Net 1 chân trong SKiDL: {name}")
    s_real = {r: c for r, c in s_comps.items() if real(r)}
    if set(s_real) != set(k_comps):
        errors.append(f"Danh sách linh kiện khác: {sorted(set(s_real) ^ set(k_comps))}")
    for ref in sorted(set(s_real) & set(k_comps)):
        for key in ("value", "footprint"):
            if s_real[ref][key] != k_comps[ref][key]:
                errors.append(f"{ref} {key}: SKiDL '{s_real[ref][key]}' / sơ đồ '{k_comps[ref][key]}'")
    print(f"Netlist: {len(sk)} net, {len(s_real)} linh kiện; so khớp {'OK' if not errors else 'CÓ LỖI'}")

    check_footprints(s_comps, s_nets)

    # 4. tài liệu
    cli("sch", "export", "pdf", "-o", os.path.join(DOCS, "esp32_energy_monitor_schematic.pdf"), SCH)
    write_pin_table(s_nets)

    if errors:
        print("\n".join("LỖI: " + e for e in errors))
        raise SystemExit(1)
    print("Tất cả kiểm tra đạt.")


FP_DIRS = {"esp32_energy_monitor": os.path.join(PCB, "lib", "esp32_energy_monitor.pretty")}
FP_ROOT = r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"


def check_footprints(s_comps, s_nets):
    """Footprint phải tồn tại và mọi chân đang dùng của symbol phải có pad cùng số."""
    used = {}
    for nodes in s_nets.values():
        for ref, pin in nodes:
            used.setdefault(ref, set()).add(pin)
    for ref, c in sorted(s_comps.items()):
        if ref.startswith("#"):
            continue
        lib, name = c["footprint"].split(":")
        d = FP_DIRS.get(lib, os.path.join(FP_ROOT, lib + ".pretty"))
        path = os.path.join(d, name + ".kicad_mod")
        if not os.path.exists(path):
            errors.append(f"{ref}: không tìm thấy footprint {c['footprint']}")
            continue
        pads = {p[1] for p in find(parse(open(path, encoding="utf-8").read()), "pad")}
        miss = used.get(ref, set()) - pads
        if miss:
            errors.append(f"{ref}: footprint {name} thiếu pad {sorted(miss)}")
        print(f"  {ref:4s} {c['value']:20s} {c['footprint']}  pads={sorted(pads, key=lambda x: (len(x), x))}")


FUNC = {
    "LCD_SCK": ("SPI(2) SCK", "J1-3 SCL"),
    "LCD_MOSI": ("SPI(2) MOSI", "J1-4 SDA"),
    "LCD_CS": ("LCD CS (R6 10k kéo lên 3V3)", "J1-7 DS"),
    "LCD_DC": ("LCD DC", "J1-6 DC"),
    "LCD_RST": ("LCD RST", "J1-5 RST"),
    "RELAY_IN": ("Relay, kích mức thấp (R7 10k kéo lên 3V3)", "J4-3 IN"),
    "BTN_ON": ("Nút ON, pull-up trong", "SW1"),
    "BTN_OFF": ("Nút OFF, pull-up trong", "SW2"),
    "LED_STAT": ("LED trạng thái", "R1 330 -> D1"),
    "BUZ_PWM": ("Buzzer PWM", "R2 1k -> Q1 S8050"),
    "UART2_RX": ("UART2 RX <- PZEM TX (chia áp 1k/2k)", "R4/R5 <- J2-2"),
    "UART2_TX": ("UART2 TX -> PZEM RX", "J2-3"),
    "+5V": ("Nguồn 5 V", "J2-1, J4-1 (JD-VCC), BZ1, D3"),
    "+3V3": ("Nguồn 3.3 V (ổn áp DevKit)", "J1-2, J1-8, J4-2 (VCC), R6, R7"),
    "GND": ("Mass", ""),
}


def write_pin_table(s_nets):
    sys.path.insert(0, os.path.join(PCB, "lib"))
    from make_lib import PINS  # noqa: E402
    pin_net = {pin: name for name, nodes in s_nets.items() for ref, pin in nodes if ref == "U1"}
    notes = {"IO19": "— để trống: MISO của SPI(2), code chiếm",
             "IO0": "— để trống: chân strapping (nút BOOT)"}
    rows = []
    for num, side, name, _ in PINS:          # trái trên->dưới, rồi phải trên->dưới
        silk = name.split("/")[0]
        if "/IO" in name:
            gpio = name.split("/IO")[1]
        elif silk.startswith("IO"):
            gpio = silk[2:]
        else:
            gpio = ""
        net = pin_net.get(str(num), "")
        func, to = FUNC.get(net, ("— để trống (no-connect)", ""))
        if silk in notes:
            func = notes[silk]
        elif silk in ("SD0", "SD1", "SD2", "SD3", "CMD", "CLK"):
            func = "— để trống: nối flash trong module, KHÔNG dùng"
        rows.append([num, "trái" if side == "L" else "phải", silk, gpio, net or "NC", func, to])
    hdr = ["Chân", "Hàng", "Silkscreen", "GPIO", "Net", "Chức năng", "Nối tới"]
    with open(os.path.join(DOCS, "esp32_pin_map.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        w.writerows(rows)
    md = ["# Bảng net → chân ESP32 DevKit 38 chân (U1)", "",
          "Sinh tự động bởi `pcb/skidl/check_schematic.py` từ netlist SKiDL. "
          "Số chân theo ảnh của người bán: hàng trái 1→19 và hàng phải 38→20, "
          "đọc từ đầu anten xuống (nhìn mặt linh kiện). Hai hàng cách nhau 25.4 mm.", "",
          "| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
    md += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    md += ["", "## Theo net", "", "| Net | GPIO | Chân U1 |", "|---|---|---|"]
    for r in rows:
        if r[4] not in ("NC", "GND", "+5V", "+3V3"):
            md.append(f"| {r[4]} | {r[3]} | {r[0]} ({r[2]}) |")
    with open(os.path.join(DOCS, "esp32_pin_map.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
