"""Giai đoạn 5: xuất file sản xuất + BOM + PDF, có tự kiểm.

Chạy bằng Python của KiCad (cần pcbnew để đếm lỗ dự kiến):
    "C:\\Users\\admin\\AppData\\Local\\Programs\\KiCad\\10.0\\bin\\python.exe" make_fab.py

Đầu ra:
    fab/gerber/*                              Gerber (đuôi Protel) + khoan Excellon PTH/NPTH + bản đồ khoan
    fab/esp32_energy_monitor_gerber.zip       gói gửi JLCPCB
    fab/esp32_energy_monitor_bom.csv          BOM (UTF-8 có BOM để Excel đọc đúng tiếng Việt)
    docs/esp32_energy_monitor_layers.pdf      mỗi lớp 1 trang (kèm viền board)
    docs/print_1to1_top.pdf                   bản in 1:1 mặt trên để ướm linh kiện/module

Thiết lập Gerber theo hướng dẫn KiCad của JLCPCB: đuôi Protel, không X2, không thuộc tính
netlist, trừ mask khỏi silkscreen, toạ độ 4.6 mm; khoan Excellon mm, số thập phân, gốc tuyệt
đối, PTH và NPTH tách file, bản đồ khoan dạng Gerber.
"""
import collections
import csv
import os
import re
import subprocess
import sys
import zipfile

import pcbnew as P

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HW = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PCB_DIR = os.path.dirname(HW)
NAME = "esp32_energy_monitor"
BOARD = os.path.join(HW, NAME + ".kicad_pcb")
FAB = os.path.join(PCB_DIR, "fab")
GERB = os.path.join(FAB, "gerber")
DOCS = os.path.join(PCB_DIR, "docs")
CLI = r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
ENV = dict(os.environ, KICAD_CONFIG_HOME=os.path.join(PCB_DIR, "tools", "kicad_config"))
sys.path.insert(0, os.path.join(PCB_DIR, "skidl"))
from make_schematic import load_netlist  # noqa: E402

GERBER_LAYERS = "F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
EXPECT_EXT = {".GTL", ".GBL", ".GTO", ".GBO", ".GTS", ".GBS", ".GM1"}
BOARD_W, BOARD_H = 90.0, 70.0


def cli(*args):
    r = subprocess.run([CLI, *args], env=ENV, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        raise SystemExit("kicad-cli lỗi: " + " ".join(args[:3]))
    return r.stdout


# ---------------------------------------------------------------- Gerber + khoan
def export_gerbers():
    os.makedirs(GERB, exist_ok=True)
    for f in os.listdir(GERB):            # xóa file cũ (không xóa thư mục: có thể đang mở)
        os.remove(os.path.join(GERB, f))
    cli("pcb", "export", "gerbers", "-o", GERB + os.sep, "-l", GERBER_LAYERS,
        "--no-x2", "--no-netlist", "--subtract-soldermask", "--precision", "6",
        "--check-zones", BOARD)
    cli("pcb", "export", "drill", "-o", GERB + os.sep, "--format", "excellon",
        "--drill-origin", "absolute", "--excellon-units", "mm",
        "--excellon-zeros-format", "decimal", "--excellon-oval-format", "alternate",
        "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2", BOARD)
    zpath = os.path.join(FAB, NAME + "_gerber.zip")
    files = sorted(os.listdir(GERB))
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(os.path.join(GERB, f), f)
    return zpath, files


def gerber_bbox(path):
    """Khung bao toạ độ của một file Gerber định dạng 4.6 (mm)."""
    # Chỉ đọc lệnh vẽ (D01/D02/D03); toạ độ là modal: trục nào không ghi thì giữ giá trị cũ.
    # Không tính bề rộng nét/aperture — đủ để so kích thước và kiểm đồng nằm trong viền.
    op = re.compile(r"^(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+J-?\d+)?D0[123]\*$")
    x = y = None
    xs, ys = [], []
    for line in open(path, encoding="ascii"):
        m = op.match(line.strip())
        if not m:
            continue
        if m.group(1):
            x = int(m.group(1)) / 1e6
        if m.group(2):
            y = int(m.group(2)) / 1e6
        if x is not None and y is not None:
            xs.append(x)
            ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def drill_hits(path):
    """{đường kính mm: số lỗ} từ file Excellon."""
    tools, hits, cur = {}, collections.Counter(), None
    for line in open(path, encoding="ascii"):
        line = line.strip()
        m = re.match(r"^T(\d+)C([\d.]+)", line)
        if m:
            tools[m.group(1)] = float(m.group(2))
            continue
        m = re.match(r"^T(\d+)$", line)
        if m:
            cur = tools.get(m.group(1))
            continue
        if cur is not None and line.startswith("X"):
            hits[cur] += 1
    return hits


def expected_holes(board):
    pth, npth = collections.Counter(), collections.Counter()
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            d = round(P.ToMM(pad.GetDrillSize().x), 2)
            if d <= 0:
                continue
            if pad.GetAttribute() == P.PAD_ATTRIB_NPTH:
                npth[d] += 1
            else:
                pth[d] += 1
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            pth[round(P.ToMM(t.GetDrillValue()), 2)] += 1
    return pth, npth


def check_fab(files):
    ok = True
    exts = {os.path.splitext(f)[1].upper() for f in files}
    miss = EXPECT_EXT - exts
    print("File trong zip:", ", ".join(files))
    if miss:
        ok = False
        print("  THIẾU lớp:", miss)
    gm1 = [f for f in files if f.upper().endswith(".GM1")][0]
    x1, y1, x2, y2 = gerber_bbox(os.path.join(GERB, gm1))
    w, h = x2 - x1, y2 - y1
    print(f"Viền board (Edge.Cuts): {w:.2f} × {h:.2f} mm")
    if abs(w - BOARD_W) > 0.05 or abs(h - BOARD_H) > 0.05:
        ok = False
        print("  SAI kích thước viền board")
    # đồng không được vượt ra ngoài viền
    for ext in (".GTL", ".GBL"):
        f = [g for g in files if g.upper().endswith(ext)][0]
        a, b, c, d = gerber_bbox(os.path.join(GERB, f))
        inside = a >= x1 and b >= y1 and c <= x2 and d <= y2
        print(f"Đồng {ext}: khung {a:.2f},{b:.2f} → {c:.2f},{d:.2f} {'trong viền' if inside else 'RA NGOÀI VIỀN'}")
        ok &= inside
    board = P.LoadBoard(BOARD)
    exp_pth, exp_npth = expected_holes(board)
    for kind, exp in (("PTH", exp_pth), ("NPTH", exp_npth)):
        f = [g for g in files if g.upper().endswith(f"-{kind}.DRL")][0]
        got = drill_hits(os.path.join(GERB, f))
        same = dict(got) == dict(exp)
        print(f"Khoan {kind}: {dict(sorted(got.items()))} (mong đợi {dict(sorted(exp.items()))})"
              f" {'OK' if same else 'LỆCH'}")
        ok &= same
    return ok


# ---------------------------------------------------------------- BOM
DESC = {
    "R": "Điện trở 1/4 W ±1% THT (thân 6.3 mm, bước chân 10.16 mm)",
    "C_disc": "Tụ gốm đĩa 100 nF 50 V (104), bước chân 5 mm",
    "C2": "Tụ hóa 10 µF ≥16 V, Ø5 mm, bước chân 2 mm",
    "C4": "Tụ hóa 47 µF ≥16 V, Ø5 mm, bước chân 2 mm",
    "D1": "LED đỏ 5 mm; chân dài = A, chân ngắn/mặt vát = K",
    "D2": "Diode 1N4148, DO-35",
    "D3": "Diode Schottky 1N5819 1 A 40 V, DO-41",
    "Q1": "Transistor NPN S8050, TO-92 (thứ tự chân E-B-C — kiểm tra theo datasheet lô hàng)",
    "BZ1": "Buzzer CHỦ ĐỘNG 5 V TMB12A05, Ø12×9 mm, bước chân 7.6 mm",
    "SW": "Nút nhấn Omron B3F-4055 12×12 mm, cao 7.3 mm, THT 4 chân",
    "J1": "Header CÁI 1x8 2.54 mm (cắm LCD ST7735 1.8\")",
    "J2": "Header ĐỰC 1x4 2.54 mm (PZEM-004T: 5V/TX/RX/GND)",
    "J3": "Domino vặn vít 2P bước 5.08 mm (KF301-2P / DG301), nhận 5 V từ HLK-PM01",
    "J4": "Header ĐỰC 1x4 2.54 mm (module relay: JD-VCC/VCC/IN/GND, rút jumper)",
    "U1": "Header CÁI 1x19 2.54 mm ×2 — đế cắm ESP32 DevKit 38 chân (2 hàng cách 25.4 mm)",
}


def desc_for(ref, comp):
    pre = ref.rstrip("0123456789")
    if pre == "R":
        return DESC["R"]
    if pre == "C":
        return DESC["C_disc"] if comp["value"] == "100n" else DESC[ref]
    if pre == "SW":
        return DESC["SW"]
    return DESC[ref]


def refkey(r):
    pre = r.rstrip("0123456789")
    return pre, int(r[len(pre):])


def write_bom():
    comps, _, _ = load_netlist(os.path.join(HW, "build", NAME + ".net"))
    groups = collections.OrderedDict()
    for ref in sorted(comps, key=refkey):
        c = comps[ref]
        d = desc_for(ref, c)
        key = (c["value"], c["footprint"], d)
        groups.setdefault(key, []).append(ref)
    path = os.path.join(FAB, NAME + "_bom.csv")
    rows = []
    for (val, fp, d), refs in groups.items():
        qty = 2 * len(refs) if refs == ["U1"] else len(refs)
        rows.append([", ".join(refs), qty, val, d, fp.split(":")[-1]])
    rows.append(["(module rời)", 1, "ESP32 CP2102 USB-C", "ESP32-WROOM-32 DevKit 38 chân (DevKitC), cắm lên đế U1", "-"])
    rows.append(["(module rời)", 1, "LCD ST7735S 1.8\"", "Màn TFT 1.8\" 128×160 SPI 8 chân, cắm vào J1", "-"])
    # Module ngoài board (có 220 V AC) — chỉ để đủ danh sách mua, KHÔNG hàn lên board
    for val, d in (("PZEM-004T V3.0 100A", "Module đo điện, nối J2 bằng dây Dupont (phía TTL)"),
                   ("PZCT-02 100A/100mA", "Biến dòng (CT) đi kèm PZEM"),
                   ("RY-RL5V101", "Module relay 1 kênh 5 V có opto, nối J4"),
                   ("HLK-PM01", "Nguồn AC/DC 5 V 3 W, ngõ ra nối domino J3"),
                   ("SOPOKA T32", "Ổ cắm tải 3 cửa")):
        rows.append(["(ngoài board)", 1, val, d, "-"])
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["STT", "Ký hiệu", "Số lượng", "Giá trị", "Mô tả / quy cách mua", "Footprint"])
        for i, r in enumerate(rows, 1):
            w.writerow([i, *r])
    print(f"BOM: {len(rows)} dòng, {sum(len(v) for v in groups.values())} linh kiện trên board → {path}")
    return path


# ---------------------------------------------------------------- PDF
def export_pdfs():
    layers = os.path.join(DOCS, NAME + "_layers.pdf")
    cli("pcb", "export", "pdf", "--mode-multipage", "-o", layers,
        "-l", "F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,F.Fab",
        "--cl", "Edge.Cuts", "--ibt", "--scale", "1", "--drill-shape-opt", "2", BOARD)
    one = os.path.join(DOCS, "print_1to1_top.pdf")
    cli("pcb", "export", "pdf", "--mode-single", "-o", one,
        "-l", "F.Silkscreen,F.Fab,Edge.Cuts,Dwgs.User", "--sp",
        "--scale", "1", "--black-and-white", BOARD)          # không khung tên: tránh đè góc board
    return layers, one


def main():
    os.makedirs(FAB, exist_ok=True)
    zpath, files = export_gerbers()
    print("Gói Gerber:", zpath)
    ok = check_fab(files)
    write_bom()
    for p in export_pdfs():
        print("PDF:", p)
    print("TỰ KIỂM: ĐẠT" if ok else "TỰ KIỂM: CÓ LỖI")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
