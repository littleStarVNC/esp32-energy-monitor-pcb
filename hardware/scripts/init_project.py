"""Create the empty KiCad 10 project esp32_energy_monitor (run once).

Run with KiCad's bundled Python:
  "C:\\Users\\admin\\AppData\\Local\\Programs\\KiCad\\10.0\\bin\\python.exe" init_project.py

- .kicad_pro : copied from KiCad's own default template (share/kicad/template/kicad.kicad_pro)
- .kicad_pcb : created by pcbnew (empty 2-layer board)
- .kicad_sch : minimal empty sheet; upgraded to the KiCad 10 format afterwards with
               `kicad-cli sch upgrade`
Existing files are never overwritten.
"""
import os
import shutil
import sys
import uuid

import pcbnew

NAME = "esp32_energy_monitor"
HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
KICAD_SHARE = os.path.join(os.path.dirname(os.path.dirname(sys.executable)), "share", "kicad")

pro = os.path.join(HW, NAME + ".kicad_pro")
pcb = os.path.join(HW, NAME + ".kicad_pcb")
sch = os.path.join(HW, NAME + ".kicad_sch")

if not os.path.exists(pro):
    shutil.copyfile(os.path.join(KICAD_SHARE, "template", "kicad.kicad_pro"), pro)
    print("created", pro)

if not os.path.exists(pcb):
    board = pcbnew.NewBoard(pcb)
    board.SetCopperLayerCount(2)
    pcbnew.SaveBoard(pcb, board)
    print("created", pcb)

if not os.path.exists(sch):
    with open(sch, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            '(kicad_sch (version 20231120) (generator "eeschema") (generator_version "8.0")\n'
            f'  (uuid "{uuid.uuid4()}")\n'
            '  (paper "A4")\n'
            '  (title_block (title "ESP32 Energy Monitor - base board") (rev "A"))\n'
            '  (lib_symbols)\n'
            '  (sheet_instances (path "/" (page "1")))\n'
            ')\n'
        )
    print("created", sch)
