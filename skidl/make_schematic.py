"""Vẽ sơ đồ nguyên lý KiCad 10 (.kicad_sch) từ netlist SKiDL, xếp theo khối chức năng.

Kết nối lấy 100% từ energy_monitor.net (do energy_monitor.py sinh ra). Script này chỉ
quyết định VỊ TRÍ: đặt linh kiện, vẽ vài đoạn dây trong từng khối, còn lại mỗi chân được
gắn nhãn net / ký hiệu nguồn / dấu X (no-connect) tự động theo netlist.
Sau khi chạy, check_schematic.py so netlist KiCad xuất từ sơ đồ với netlist SKiDL.

Chạy trong pcb\\skidl:
    "C:\\Users\\admin\\miniconda3\\envs\\pcb\\python.exe" make_schematic.py
"""
import copy
import datetime
import os
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
NETLIST = os.path.join(HERE, "energy_monitor.net")
OUT = os.path.normpath(os.path.join(HERE, "..", "hardware", "esp32_energy_monitor.kicad_sch"))
PROJECT = "esp32_energy_monitor"
KICAD_SYM = r"C:\Users\admin\AppData\Local\Programs\KiCad\10.0\share\kicad\symbols"
LIB_DIRS = {"esp32_energy_monitor": os.path.normpath(os.path.join(HERE, "..", "lib"))}
POWER_NETS = ("+5V", "+3V3", "GND")
REV = "A"

NS = uuid.UUID("6f1c7a52-3d2e-4b7a-9c1e-5a0e2b7d9f10")


def uid(key):
    """UUID cố định theo khóa -> chạy lại cho ra file giống hệt (dễ diff trong git)."""
    return str(uuid.uuid5(NS, key))


# =========================================================== S-expression
class Q(str):
    """Chuỗi có ngoặc kép trong file KiCad."""


def parse(text):
    pos, n = 0, len(text)

    def skip():
        nonlocal pos
        while pos < n and text[pos] in " \t\r\n":
            pos += 1

    def item():
        nonlocal pos
        skip()
        c = text[pos]
        if c == "(":
            pos += 1
            out = []
            while True:
                skip()
                if text[pos] == ")":
                    pos += 1
                    return out
                out.append(item())
        if c == '"':
            pos += 1
            buf = []
            while text[pos] != '"':
                if text[pos] == "\\":
                    pos += 1
                    buf.append({"n": "\n", "t": "\t"}.get(text[pos], text[pos]))
                else:
                    buf.append(text[pos])
                pos += 1
            pos += 1
            return Q("".join(buf))
        start = pos
        while text[pos] not in " \t\r\n()":
            pos += 1
        return text[start:pos]

    return item()


def dump(x, ind=0):
    if isinstance(x, list):
        if not x:
            return "()"
        simple = all(not isinstance(e, list) for e in x)
        if simple:
            return "(" + " ".join(dump(e) for e in x) + ")"
        pad = "\t" * (ind + 1)
        parts = [dump(x[0])]
        for e in x[1:]:
            parts.append("\n" + pad + dump(e, ind + 1) if isinstance(e, list) else " " + dump(e))
        return "(" + "".join(parts) + ")"
    if isinstance(x, Q):
        return '"' + x.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(x, float):
        return fmt(x)
    return str(x)


def fmt(v):
    v = round(float(v), 4)
    if v == int(v):
        return str(int(v))
    return f"{v:.4f}".rstrip("0").rstrip(".")


def find(node, key):
    return [e for e in node if isinstance(e, list) and e and e[0] == key]


def first(node, key):
    r = find(node, key)
    return r[0] if r else None


# =========================================================== netlist
def load_netlist(path):
    root = parse(open(path, encoding="utf-8").read())
    comps = {}
    for c in find(first(root, "components"), "comp"):
        ref = first(c, "ref")[1]
        ls = first(c, "libsource")
        comps[ref] = {
            "value": first(c, "value")[1],
            "footprint": (first(c, "footprint") or [None, ""])[1],
            "lib": first(ls, "lib")[1],
            "part": first(ls, "part")[1],
        }
    pin_net = {}
    nets = {}
    for net in find(first(root, "nets"), "net"):
        name = first(net, "name")[1]
        nodes = [(first(nd, "ref")[1], first(nd, "pin")[1]) for nd in find(net, "node")]
        nets[name] = nodes
        for nd in nodes:
            pin_net[nd] = name
    return comps, nets, pin_net


# =========================================================== thư viện symbol
_lib_cache = {}


def lib_root(lib):
    if lib not in _lib_cache:
        d = LIB_DIRS.get(lib, KICAD_SYM)
        _lib_cache[lib] = parse(open(os.path.join(d, lib + ".kicad_sym"), encoding="utf-8").read())
    return _lib_cache[lib]


def lib_symbol(lib, name):
    """Trả về định nghĩa symbol đã 'làm phẳng' (bỏ extends), tên 'Lib:Name'."""
    root = lib_root(lib)
    sym = next(s for s in find(root, "symbol") if s[1] == name)
    ext = first(sym, "extends")
    if ext:
        parent = lib_symbol(lib, ext[1])
        flat = copy.deepcopy(parent)
        pname = ext[1]
        props = {p[1]: p for p in find(sym, "property")}
        for i, e in enumerate(flat):
            if isinstance(e, list) and e and e[0] == "property" and e[1] in props:
                flat[i] = copy.deepcopy(props.pop(e[1]))
            elif isinstance(e, list) and e and e[0] == "symbol":
                e[1] = Q(e[1].replace(pname.split(":")[-1], name, 1))
        insert_at = max(i for i, e in enumerate(flat) if isinstance(e, list) and e and e[0] == "property") + 1
        for p in props.values():
            flat.insert(insert_at, copy.deepcopy(p))
            insert_at += 1
    else:
        flat = copy.deepcopy(sym)
    flat[1] = Q(f"{lib}:{name}")
    return flat


def symbol_pins(sym):
    """{số chân: (x, y, góc_hướng_vào_thân)} theo tọa độ symbol (trục y hướng lên)."""
    pins = {}
    for sub in find(sym, "symbol"):
        parts = sub[1].rsplit("_", 2)
        if parts[-1] == "2":       # bỏ kiểu thân De Morgan
            continue
        for p in find(sub, "pin"):
            at = first(p, "at")
            num = first(p, "number")[1]
            pins[num] = (float(at[1]), float(at[2]), int(float(at[3])))
    return pins


# =========================================================== hình học
DIRV = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}   # vector theo trục y-lên


def xform(x, y, rot, mirror):
    if mirror:
        x = -x
    r = rot % 360
    if r == 90:
        x, y = -y, x
    elif r == 180:
        x, y = -x, -y
    elif r == 270:
        x, y = y, -x
    return x, y


def snap(v):
    return round(round(v / 1.27) * 1.27, 4)


def text_w(s, size=1.27):
    return len(s) * size * 0.85


# =========================================================== bộ dựng sơ đồ
class Sheet:
    def __init__(self, comps, pin_net):
        self.comps = comps
        self.pin_net = pin_net
        self.root_uuid = uid("root")
        self.lib_syms = {}
        self.items = []          # các phần tử cấp cao đã dump
        self.placed = {}         # ref -> dict
        self.wires = []          # [(p1, p2)]
        self.anchors = set()     # điểm đã có nhãn/nguồn/dây (chân ở đó coi như đã nối)
        self.extra_pins = []     # chân của ký hiệu nguồn (để tính junction)
        self.pwr_n = 0
        self.texts = []

    # ---------------------------------------------------- linh kiện
    def lib_id_of(self, ref):
        c = self.comps[ref]
        return c["lib"], c["part"]

    def ensure_sym(self, lib, part):
        key = f"{lib}:{part}"
        if key not in self.lib_syms:
            self.lib_syms[key] = lib_symbol(lib, part)
        return self.lib_syms[key]

    def place(self, ref, x, y, rot=0, mirror=False, ref_at=None, val_at=None):
        lib, part = self.lib_id_of(ref)
        sym = self.ensure_sym(lib, part)
        pins = {}
        for num, (px, py, a) in symbol_pins(sym).items():
            tx, ty = xform(px, py, rot, mirror)
            ox, oy = DIRV[(a + 180) % 360]
            ox, oy = xform(ox, oy, rot, mirror)
            pins[num] = ((snap(x + tx), snap(y - ty)), (round(ox), round(-oy)))
        self.placed[ref] = dict(lib=lib, part=part, x=x, y=y, rot=rot, mirror=mirror,
                                pins=pins, ref_at=ref_at, val_at=val_at)
        return pins

    def P(self, ref, pin):
        return self.placed[ref]["pins"][str(pin)][0]

    # ---------------------------------------------------- dây / nhãn / nguồn
    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            a = (snap(a[0]), snap(a[1]))
            b = (snap(b[0]), snap(b[1]))
            assert a[0] == b[0] or a[1] == b[1], f"dây chéo {a}->{b}"
            self.wires.append((a, b))
            self.anchors.update((a, b))

    def label(self, pt, name, angle=0):
        just = "left bottom" if angle in (0, 90) else "right bottom"
        self.items.append(["label", Q(name), ["at", pt[0], pt[1], angle],
                           ["effects", ["font", ["size", 1.27, 1.27]], ["justify", *just.split()]],
                           ["uuid", Q(uid(f"label:{name}:{pt}"))]])
        self.anchors.add(pt)

    def power(self, pt, net, direction):
        """Ký hiệu nguồn có chân tại pt, thân hướng theo direction (dx, dy màn hình)."""
        if net == "GND":
            rot = {(0, 1): 0, (-1, 0): 270, (1, 0): 90, (0, -1): 180}[direction]
        else:
            rot = {(0, -1): 0, (-1, 0): 90, (1, 0): 270, (0, 1): 180}[direction]
        self.pwr_n += 1
        ref = f"#PWR{self.pwr_n:03d}"
        self.ensure_sym("power", net)
        dx, dy = direction
        if dy:  # dọc: chữ nằm ngang ngay sau thân
            vx, vy = pt[0], pt[1] + dy * (3.81 if dy > 0 else 3.81)
        else:
            vx, vy = pt[0] + dx * (4.2 + text_w(net) / 2), pt[1]
        self._symbol_item("power", net, ref, net, pt[0], pt[1], rot, False,
                          ref_at=(pt[0], pt[1]), val_at=(vx, vy), ref_hidden=True,
                          footprint="", in_bom=False, pins=["1"])
        self.anchors.add(pt)
        self.extra_pins.append(pt)

    def text(self, pt, s, size=1.27, bold=False, just="left"):
        font = ["font", ["size", size, size]] + ([["bold", "yes"]] if bold else [])
        self.items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", pt[0], pt[1], 0],
                           ["effects", font, ["justify", just]], ["uuid", Q(uid(f"text:{s}:{pt}"))]])

    def frame(self, x1, y1, x2, y2, title):
        self.items.append(["rectangle", ["start", x1, y1], ["end", x2, y2],
                           ["stroke", ["width", 0.254], ["type", "dash"], ["color", 72, 72, 72, 1]],
                           ["fill", ["type", "none"]], ["uuid", Q(uid(f"frame:{title}"))]])
        self.text((x1 + 1.27, y1 + 2.54), title, size=1.778, bold=True)

    # ---------------------------------------------------- ghi symbol
    def _symbol_item(self, lib, part, ref, value, x, y, rot, mirror, ref_at, val_at,
                     ref_hidden=False, footprint="", in_bom=True, pins=()):
        # Chữ luôn nằm ngang: symbol xoay 90/270 thì field lưu góc 90.
        fa = 90 if rot % 180 == 90 else 0

        def prop(name, val, at, hidden=False):
            eff = ["effects", ["font", ["size", 1.27, 1.27]]]
            if hidden:
                eff.append(["hide", "yes"])
            return ["property", Q(name), Q(val), ["at", snap(at[0]), snap(at[1]), fa], eff]

        s = ["symbol", ["lib_id", Q(f"{lib}:{part}")], ["at", x, y, rot]]
        if mirror:
            s.append(["mirror", "y"])
        s += [["unit", 1], ["exclude_from_sim", "no"], ["in_bom", "yes" if in_bom else "no"],
              ["on_board", "yes"], ["dnp", "no"], ["uuid", Q(uid(f"sym:{ref}"))],
              prop("Reference", ref, ref_at, ref_hidden),
              prop("Value", value, val_at),
              prop("Footprint", footprint, (x, y), True),
              prop("Datasheet", "~" if in_bom else "", (x, y), True),
              prop("Description", "", (x, y), True)]
        for p in pins:
            s.append(["pin", Q(p), ["uuid", Q(uid(f"pin:{ref}:{p}"))]])
        s.append(["instances", ["project", Q(PROJECT), ["path", Q("/" + self.root_uuid),
                                                         ["reference", Q(ref)], ["unit", 1]]]])
        self.items.append(s)

    # ---------------------------------------------------- hoàn tất
    def auto_connect(self):
        """Chân chưa có dây/nhãn: gắn nhãn net, ký hiệu nguồn hoặc dấu X theo netlist."""
        for ref, pl in self.placed.items():
            for num, (pt, (dx, dy)) in pl["pins"].items():
                if pt in self.anchors:
                    continue
                net = self.pin_net.get((ref, num))
                if net is None:
                    self.items.append(["no_connect", ["at", pt[0], pt[1]],
                                       ["uuid", Q(uid(f"nc:{ref}:{num}"))]])
                    continue
                end = (snap(pt[0] + dx * 2.54), snap(pt[1] + dy * 2.54))
                self.wire(pt, end)
                if net in POWER_NETS:
                    self.power(end, net, (dx, dy))
                else:
                    angle = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[(dx, dy)]
                    self.label(end, net, angle)

    def junctions(self):
        deg = {}
        pts = set()
        for a, b in self.wires:
            for p in (a, b):
                deg[p] = deg.get(p, 0) + 1
                pts.add(p)
        pin_pts = [pt for pl in self.placed.values() for pt, _ in pl["pins"].values()] + self.extra_pins
        for p in pin_pts:
            deg[p] = deg.get(p, 0) + 1
            pts.add(p)
        for p in pts:
            for a, b in self.wires:
                if p in (a, b):
                    continue
                if (a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1])) or \
                   (a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0])):
                    deg[p] = deg.get(p, 0) + 2
        out = []
        for p in sorted(pts):
            if deg.get(p, 0) >= 3:
                out.append(["junction", ["at", p[0], p[1]], ["diameter", 0], ["color", 0, 0, 0, 0],
                            ["uuid", Q(uid(f"junc:{p}"))]])
        return out

    def write(self, path, title, comments):
        # Linh kiện thật
        for ref, pl in self.placed.items():
            c = self.comps[ref]
            x, y = pl["x"], pl["y"]
            ref_at = pl["ref_at"] or (x, y - 5.08)
            val_at = pl["val_at"] or (x, y + 5.08)
            is_flag = pl["part"] == "PWR_FLAG"
            self._symbol_item(pl["lib"], pl["part"], ref, c["value"], x, y, pl["rot"], pl["mirror"],
                              ref_at=ref_at, val_at=val_at, ref_hidden=is_flag,
                              footprint=c["footprint"], in_bom=not is_flag,
                              pins=sorted(pl["pins"].keys(), key=lambda s: (len(s), s)))
        wires = [["wire", ["pts", ["xy", a[0], a[1]], ["xy", b[0], b[1]]],
                  ["stroke", ["width", 0], ["type", "default"]], ["uuid", Q(uid(f"wire:{a}:{b}"))]]
                 for a, b in self.wires]
        tb = ["title_block", ["title", Q(title)], ["date", Q(datetime.date.today().isoformat())],
              ["rev", Q(REV)], ["company", Q("")]]
        for i, cmt in enumerate(comments, 1):
            tb.append(["comment", i, Q(cmt)])
        doc = ["kicad_sch", ["version", 20250114], ["generator", Q("make_schematic.py")],
               ["generator_version", Q("10.0")], ["uuid", Q(self.root_uuid)], ["paper", Q("A4")], tb,
               ["lib_symbols", *[self.lib_syms[k] for k in sorted(self.lib_syms)]],
               *self.junctions(), *wires, *self.items,
               ["sheet_instances", ["path", Q("/"), ["page", Q("1")]]],
               ["embedded_fonts", "no"]]
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(dump(doc) + "\n")


# =========================================================== BỐ CỤC
def power_up(sh, ref, pin, net, dx, dy):
    """Chân header hướng trái: kéo dây sang trái dx rồi lên dy, đặt ký hiệu nguồn chỉ lên
    (tránh chữ của ký hiệu nguồn đè nhãn net ở chân kế bên)."""
    x, y = sh.P(ref, pin)
    corner, top = (snap(x - dx), y), (snap(x - dx), snap(y - dy))   # snap: tránh sai số float
    sh.wire((x, y), corner, top)
    sh.power(top, net, (0, -1))


def build(sh: Sheet):
    G = 2.54
    # Khung 2 hàng x 3 cột trên A4 ngang (297 x 210 mm), khung tên KiCad ở góc dưới phải.
    C1, C2, C3, C4 = 12.7, 99.06, 193.04, 284.48
    R1, R2, R3 = 12.7, 96.52, 160.02

    # ------------------------------------------------ Khối 1: ESP32
    sh.frame(C1, R1, C2 - G, R2 - G, "1. ESP32 DevKit 38 chân (U1, đế 2 header cái 1x19)")
    sh.place("U1", 54.61, 49.53, ref_at=(54.61, 22.86), val_at=(54.61, 76.2))
    sh.text((15.24, 82.55), "Chân để trống có dấu X. IO19 = MISO của SPI(2), IO0 = strapping.", 1.27)
    sh.text((15.24, 85.09), "SD0-SD3/CMD/CLK nối flash trong module: KHÔNG dùng.", 1.27)
    sh.text((15.24, 87.63), "+5V = chân 5V (USB, hoặc J3 qua D3). +3V3 = ổn áp DevKit.", 1.27)

    # ------------------------------------------------ Khối 2: LCD
    sh.frame(C2, R1, C3 - G, R2 - G, "2. LCD ST7735 1.8\" SPI (J1 header cái 1x8 ở mép board)")
    jx, jy = 175.26, 43.18
    sh.place("J1", jx, jy, ref_at=(jx + 1.27, jy - 11.43), val_at=(jx + 1.27, jy + 15.24))
    for i, s in enumerate(["GND", "VDD (3V3)", "SCL / SCK", "SDA / MOSI", "RST", "DC", "CS", "BLK (3V3)"]):
        sh.text((jx + 3.81, jy - 7.62 + i * G), s, 1.0)
    for ref, x in (("C1", 114.3), ("C2", 124.46)):
        sh.place(ref, x, 68.58, ref_at=(x + 4.445, 67.31), val_at=(x + 4.445, 69.85))
    sh.place("R6", 144.78, 68.58, ref_at=(144.78 + 3.81, 67.31), val_at=(144.78 + 3.81, 69.85))
    sh.text((101.6, 90.17), "C1, C2 đặt sát chân VDD của J1. R6 kéo CS lên: GPIO5 là chân strapping.", 1.27)

    # ------------------------------------------------ Khối 3: PZEM + Relay
    sh.frame(C3, R1, C4, R2 - G, "3. PZEM-004T (TTL) và relay")
    px, py = 270.51, 30.48
    sh.place("J2", px, py, ref_at=(px + 1.27, py - 6.35), val_at=(px + 1.27, py + 8.89))
    power_up(sh, "J2", 1, "+5V", 2.54, 2.54)
    for i, s in enumerate(["5V", "TX (của PZEM)", "RX (của PZEM)", "GND"]):
        sh.text((px + 3.81, py - 2.54 + i * G), s, 1.0)
    sh.place("R4", 212.09, 30.48, rot=90, ref_at=(212.09, 27.94), val_at=(212.09, 33.02))
    sh.place("R5", 220.98, 38.1, ref_at=(220.98 + 3.81, 36.83), val_at=(220.98 + 3.81, 39.37))
    n = (220.98, 30.48)
    sh.wire(sh.P("R4", 2), n, (226.06, 30.48))
    sh.wire(n, sh.P("R5", 1))
    sh.label((226.06, 30.48), "UART2_RX", 0)
    sh.text((195.58, 53.34), "Chia áp PZEM-TX: 5 V x 2k/(1k+2k) = 3.33 V vào GPIO16.", 1.27)
    sh.text((195.58, 55.88), "KHÔNG có 220 V AC trên board: PZEM là module riêng.", 1.27)

    rx, ry = 270.51, 71.12
    sh.place("J4", rx, ry, ref_at=(rx + 1.27, ry - 6.35), val_at=(rx + 1.27, ry + 8.89))
    power_up(sh, "J4", 1, "+5V", 2.54, 2.54)
    power_up(sh, "J4", 2, "+3V3", 7.62, 7.62)
    for i, s in enumerate(["JD-VCC (5V)", "VCC (3V3)", "IN", "GND"]):
        sh.text((rx + 3.81, ry - 2.54 + i * G), s, 1.0)
    sh.place("R7", 226.06, 71.12, ref_at=(226.06 + 3.81, 69.85), val_at=(226.06 + 3.81, 72.39))
    sh.text((195.58, 87.63), "Relay kích mức thấp. R7 giữ IN ở mức cao (relay nhả) khi ESP32 boot.", 1.27)
    sh.text((195.58, 90.17), "Rút jumper VCC-JD_VCC trên module: opto ăn 3V3, cuộn relay ăn 5V.", 1.27)

    # ------------------------------------------------ Khối 4: Nguồn
    sh.frame(C1, R2, C2 - G, R3, "4. Nguồn")
    sh.place("J3", 22.86, 114.3, mirror=True, ref_at=(21.59, 110.49), val_at=(21.59, 120.65))
    sh.place("D3", 45.72, 114.3, mirror=True, ref_at=(45.72, 110.49), val_at=(45.72, 118.11))
    sh.wire(sh.P("J3", 1), (29.21, 114.3), sh.P("D3", 2))
    sh.label((29.21, 114.3), "+5V_EXT", 0)
    rail_y = 114.3
    xs = [sh.P("D3", 1)[0], 55.88, 60.96, 71.12, 81.28]
    sh.wire(*[(x, rail_y) for x in xs])
    sh.power((55.88, rail_y), "+5V", (0, -1))
    for ref, x in (("C3", 60.96), ("C4", 71.12)):
        sh.place(ref, x, 124.46, ref_at=(x + 4.445, 123.19), val_at=(x + 4.445, 125.73))
        sh.wire((x, rail_y), sh.P(ref, 1))
    flags = {sh.pin_net[(r, "1")]: r for r in sh.comps if r.startswith("#FLG")}
    sh.place(flags["+5V"], 81.28, rail_y, ref_at=(81.28, 109.22), val_at=(81.28, 108.585))
    sh.place(flags["GND"], 88.9, 127.0, ref_at=(88.9, 121.92), val_at=(88.9, 121.285))
    sh.wire(sh.P("J3", 2), (31.75, 116.84), (31.75, 121.92))
    sh.power((31.75, 121.92), "GND", (0, 1))
    sh.text((15.24, 139.7), "J3: domino 5.08 mm, 5V từ HLK-PM01 (module AC/DC ngoài board).", 1.27)
    sh.text((15.24, 142.24), "D3 1N5819 chống cắm ngược và chặn", 1.27)
    sh.text((15.24, 144.78), "dòng ngược giữa USB và 5V ngoài.", 1.27)
    sh.text((15.24, 147.32), "C3, C4: lọc nguồn 5V cho relay / buzzer / PZEM.", 1.27)

    # ------------------------------------------------ Khối 5: LED + nút
    sh.frame(C2, R2, C3 - G, R3, "5. LED trạng thái và nút nhấn")
    sh.place("R1", 116.84, 109.22, rot=90, ref_at=(116.84, 106.68), val_at=(116.84, 111.76))
    sh.place("D1", 132.08, 109.22, mirror=True, ref_at=(132.08, 104.14), val_at=(132.08, 113.03))
    sh.wire(sh.P("R1", 2), (124.46, 109.22), sh.P("D1", 2))
    sh.label((124.46, 109.22), "LED_A", 0)
    kx = sh.P("D1", 1)[0] + 5.08
    sh.wire(sh.P("D1", 1), (kx, 109.22), (kx, 111.76))
    sh.power((kx, 111.76), "GND", (0, 1))
    for ref, y in (("SW1", 127.0), ("SW2", 142.24)):
        sh.place(ref, 127.0, y, ref_at=(127.0, y - 5.08), val_at=(127.0, y + 2.54))
        ex = sh.P(ref, 2)[0] + 5.08
        sh.wire(sh.P(ref, 2), (ex, y), (ex, y + 2.54))
        sh.power((ex, y + 2.54), "GND", (0, 1))
    sh.text((152.4, 124.46), "Omron B3F-4055 12x12 mm.", 1.27)
    sh.text((152.4, 127.0), "Dùng pull-up trong ESP32", 1.27)
    sh.text((152.4, 129.54), "(Pin.PULL_UP), nhấn = GND.", 1.27)

    # ------------------------------------------------ Khối 6: Buzzer
    sh.frame(C3, R2, C4, R3, "6. Buzzer chủ động 5 V")
    sh.place("Q1", 238.76, 132.08, ref_at=(248.92, 130.81), val_at=(248.92, 133.35))
    sh.place("BZ1", 243.84, 116.84, ref_at=(250.19, 115.57), val_at=(256.54, 118.11))
    sh.place("D2", 228.6, 116.84, rot=270, ref_at=(224.79, 115.57), val_at=(222.25, 118.11))
    sh.place("R2", 214.63, 132.08, rot=90, ref_at=(214.63, 129.54), val_at=(214.63, 134.62))
    sh.place("R3", 223.52, 140.97, ref_at=(223.52 + 3.81, 139.7), val_at=(223.52 + 3.81, 142.24))
    top = 109.22
    cx = sh.P("Q1", "3")[0]          # chân C
    sh.wire(sh.P("D2", 1), (228.6, top), (233.68, top), (cx, top), sh.P("BZ1", 1))
    sh.power((233.68, top), "+5V", (0, -1))
    node_c = (cx, 123.19)
    sh.wire(sh.P("BZ1", 2), node_c, sh.P("Q1", "3"))
    sh.wire(sh.P("D2", 2), (228.6, 123.19), (234.95, 123.19), node_c)
    sh.label((234.95, 123.19), "BUZ_C", 0)
    nb = (223.52, 132.08)
    sh.wire(sh.P("R2", 2), nb, (227.33, 132.08), sh.P("Q1", "2"))
    sh.wire(nb, sh.P("R3", 1))
    sh.label((227.33, 132.08), "BUZ_B", 0)
    sh.text((195.58, 154.94), "R3 giữ Q1 tắt khi GPIO25 thả nổi lúc boot. D2 xả điện áp ngược.", 1.27)
    sh.text((195.58, 157.48), "Q1 S8050 TO-92: chân 1=E, 2=B, 3=C (kiểm tra mặt phẳng khi hàn).", 1.27)


def main():
    if hasattr(__import__('sys').stdout, 'reconfigure'):
        __import__('sys').stdout.reconfigure(encoding='utf-8')
    comps, nets, pin_net = load_netlist(NETLIST)
    sh = Sheet(comps, pin_net)
    build(sh)
    missing = set(comps) - set(sh.placed)
    if missing:
        raise SystemExit(f"Chưa đặt linh kiện: {sorted(missing)}")
    sh.auto_connect()
    sh.write(OUT, "ESP32 Energy Monitor - base board",
             ["KHÔNG có 220 V AC trên board. Sinh tự động từ pcb/skidl",
              "Board đế ESP32 DevKit + LCD ST7735 + LED + buzzer + nút + relay/PZEM"])
    print("Đã ghi", OUT)


if __name__ == "__main__":
    main()
