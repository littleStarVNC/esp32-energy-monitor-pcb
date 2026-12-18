"""Chọn bản board cho các script build/route/check.

- Mặc định: bản 2 lớp (pcb/hardware/esp32_energy_monitor.*), đặt nhà mạch.
- Thêm cờ --1layer (hoặc biến môi trường PCB_VARIANT=1L): bản 1 lớp tự làm mạch ở nhà
  (pcb/hardware_1layer/esp32_energy_monitor_1layer.*). Đồng chỉ ở B.Cu; F.Cu chỉ là
  DÂY NỐI (jumper) hàn tay ở mặt linh kiện. Sơ đồ chép từ bản 2 lớp mỗi lần build.
"""
import json
import os
import shutil
import sys

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
PCB_DIR = os.path.normpath(os.path.join(SCRIPTS, "..", ".."))
HW_2L = os.path.join(PCB_DIR, "hardware")
NAME_2L = "esp32_energy_monitor"

ONE_LAYER = "--1layer" in sys.argv or os.environ.get("PCB_VARIANT", "").upper() == "1L"
if "--1layer" in sys.argv:
    sys.argv.remove("--1layer")

HW = os.path.join(PCB_DIR, "hardware_1layer") if ONE_LAYER else HW_2L
NAME = NAME_2L + ("_1layer" if ONE_LAYER else "")
BOARD = os.path.join(HW, NAME + ".kicad_pcb")
SCH = os.path.join(HW, NAME + ".kicad_sch")
PRO = os.path.join(HW, NAME + ".kicad_pro")
BUILD = os.path.join(HW, "build")

# Luật đồng. 1 lớp = ăn mòn tại nhà (ủi nhiệt / phơi sáng): dây to, khe rộng, lỗ dây nối 0.8 mm.
if ONE_LAYER:
    TRACK_SIG, TRACK_PWR, CLEARANCE = 0.4, 0.8, 0.3
    VIA_D, VIA_DRILL = 1.8, 0.8
    PAD_RING = 0.6          # viền đồng mong muốn quanh lỗ (pad = lỗ + 2 × 0.6)
    PAD_GAP = 0.6           # khe tối thiểu giữa 2 pad sau khi nới
else:
    TRACK_SIG, TRACK_PWR, CLEARANCE = 0.25, 0.5, 0.2
    VIA_D, VIA_DRILL = 0.6, 0.3


def prepare_1layer_project():
    """Tạo/đồng bộ thư mục hardware_1layer từ bản 2 lớp (sơ đồ, project, bảng thư viện)."""
    if not ONE_LAYER:
        return
    os.makedirs(BUILD, exist_ok=True)
    for f in ("fp-lib-table", "sym-lib-table"):
        shutil.copyfile(os.path.join(HW_2L, f), os.path.join(HW, f))
    # Sơ đồ: giống hệt bản 2 lớp, chỉ đổi tên project trong phần (instances ...)
    sch = open(os.path.join(HW_2L, NAME_2L + ".kicad_sch"), encoding="utf-8").read()
    sch = sch.replace(f'(project "{NAME_2L}"', f'(project "{NAME}"')
    with open(SCH, "w", encoding="utf-8", newline="\n") as f:
        f.write(sch)
    # Project: luật của bản 2 lớp, nới cho ăn mòn tại nhà
    d = json.load(open(os.path.join(HW_2L, NAME_2L + ".kicad_pro"), encoding="utf-8"))
    d["meta"]["filename"] = NAME + ".kicad_pro"
    for sh in d.get("schematic", {}).get("top_level_sheets", []):
        sh.update(filename=NAME + ".kicad_sch", name=NAME)
    ds = d["board"]["design_settings"]
    ds["rules"].update({
        "min_clearance": CLEARANCE,
        "min_track_width": TRACK_SIG,
        "min_via_diameter": VIA_D,
        "min_through_hole_diameter": 0.6,
        "min_via_annular_width": 0.4,
        "min_connection": TRACK_SIG,
    })
    # pad được nới to có chủ đích -> footprint khác bản thư viện là bình thường
    ds.setdefault("rule_severities", {})["lib_footprint_mismatch"] = "ignore"
    ds["track_widths"] = [0.0, TRACK_SIG, TRACK_PWR, 1.0]
    ds["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": VIA_D, "drill": VIA_DRILL}]
    for c in d["net_settings"]["classes"]:
        c.update(clearance=CLEARANCE, via_diameter=VIA_D, via_drill=VIA_DRILL,
                 track_width=TRACK_PWR if c["name"] == "Power" else TRACK_SIG)
    with open(PRO, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=2)
        f.write("\n")
