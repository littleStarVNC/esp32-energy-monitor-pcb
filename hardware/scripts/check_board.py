"""Chạy DRC (kèm so khớp sơ đồ) bằng kicad-cli và in tóm tắt.

    python check_board.py [--report đường_dẫn.txt]
Thoát mã 1 nếu còn lỗi/cảnh báo nào (kể cả unconnected và parity).
"""
import argparse
import collections
import json
import os
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import variant as VAR  # noqa: E402  (--1layer: bản 1 lớp)

HW, PCB_DIR, BOARD = VAR.HW, VAR.PCB_DIR, VAR.BOARD
CLI = r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
ENV = dict(os.environ, KICAD_CONFIG_HOME=os.path.join(PCB_DIR, "tools", "kicad_config"))


def run(fmt, out):
    subprocess.run([CLI, "pcb", "drc", "--severity-all", "--schematic-parity", "--format", fmt,
                    "-o", out, BOARD], env=ENV, capture_output=True, check=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report")
    a = ap.parse_args()
    os.makedirs(os.path.join(HW, "build"), exist_ok=True)
    js = os.path.join(HW, "build", "drc.json")
    run("json", js)
    if a.report:
        run("report", a.report)
    d = json.load(open(js, encoding="utf-8"))
    viol = d.get("violations", [])
    unc = d.get("unconnected_items", [])
    par = d.get("schematic_parity", [])
    by = collections.Counter((v["severity"], v["type"]) for v in viol)
    print(f"DRC: {len(viol)} vi phạm, {len(unc)} chưa nối, {len(par)} lệch sơ đồ")
    for (sev, typ), n in sorted(by.items()):
        print(f"  {sev:8s} {typ:28s} x{n}")
    seen = set()
    for v in viol + par:
        key = (v["type"], tuple(sorted(i["description"] for i in v.get("items", []))))
        if key in seen:
            continue
        seen.add(key)
        items = "; ".join(i["description"] for i in v.get("items", []))
        print(f"  - {v['type']}: {v['description']} | {items}")
    for v in unc[:20]:
        print("  - unconnected:", "; ".join(i["description"] for i in v.get("items", [])))
    sys.exit(1 if (viol or unc or par) else 0)


if __name__ == "__main__":
    main()
