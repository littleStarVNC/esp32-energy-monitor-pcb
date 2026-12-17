"""Đặt luật thiết kế (mức an toàn JLCPCB) và net class vào esp32_energy_monitor.kicad_pro.

Chạy bằng Python bất kỳ:  python setup_rules.py
- Tín hiệu >= 0.25 mm; nguồn (+5V, +3V3, GND, +5V_EXT) >= 0.5 mm
- Khoảng cách đồng >= 0.2 mm; via 0.6 / 0.3 mm; đồng tới mép board >= 0.5 mm
"""
import json
import os

PRO = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "esp32_energy_monitor.kicad_pro"))

d = json.load(open(PRO, encoding="utf-8"))
ds = d["board"]["design_settings"]
ds["rules"].update({
    "min_clearance": 0.2,
    "min_track_width": 0.25,
    "min_via_diameter": 0.6,
    "min_through_hole_diameter": 0.3,
    "min_via_annular_width": 0.15,
    "min_hole_clearance": 0.25,
    "min_hole_to_hole": 0.5,
    "min_copper_edge_clearance": 0.5,
    "min_silk_clearance": 0.0,
    "min_text_height": 0.8,
    "min_text_thickness": 0.15,
    "min_connection": 0.25,
})
ds["track_widths"] = [0.0, 0.25, 0.5, 0.8, 1.0]
ds["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.6, "drill": 0.3}]
# Cảnh báo silkscreen đè pad/silk là lỗi thật khi đặt mạch JLCPCB -> nâng lên error
sev = ds.setdefault("rule_severities", {})
sev.update({"silk_over_copper": "error", "silk_overlap": "error", "silk_edge_clearance": "error",
            "text_height": "error", "text_thickness": "error"})

base = {k: v for k, v in d["net_settings"]["classes"][0].items()}
default = dict(base, name="Default", track_width=0.25, clearance=0.2, via_diameter=0.6, via_drill=0.3)
power = dict(base, name="Power", track_width=0.5, clearance=0.2, via_diameter=0.6, via_drill=0.3, priority=0)
d["net_settings"]["classes"] = [default, power]
d["net_settings"]["netclass_patterns"] = [
    {"netclass": "Power", "pattern": p} for p in ("+5V", "+3V3", "GND", "/+5V_EXT")
]

with open(PRO, "w", encoding="utf-8", newline="\n") as f:
    json.dump(d, f, indent=2)
    f.write("\n")
print("Đã cập nhật", PRO)
