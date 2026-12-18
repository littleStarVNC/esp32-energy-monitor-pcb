# ESP32 Energy Monitor — PCB đế (rev A)

Board đế 2 lớp, linh kiện xuyên lỗ, cho đồ án **IoT giám sát điện năng** chạy MicroPython trên ESP32. Board có đế cắm cho ESP32 DevKit 38 chân (USB-C, CP2102) và màn LCD ST7735S 1.8", cùng LED, buzzer, 2 nút bấm, các header nối module relay và PZEM-004T, và domino nhận nguồn 5 V từ HLK-PM01.

*A 2-layer THT carrier board (KiCad 10) for an ESP32 + MicroPython energy monitor: 38-pin ESP32 DevKitC socket, ST7735S LCD, LED, buzzer, two buttons, relay / PZEM-004T headers and a 5 V screw terminal. No mains voltage on the board.*

![Ảnh 3D board](docs/pcb_3d_iso.png)

> [!WARNING]
> **Không có điện 220 V AC trên board này.** PZEM-004T, module relay và nguồn AC/DC là các module riêng, chỉ nối vào board qua header điện áp thấp (5 V / 3.3 V). Phần đấu dây 220 V nằm trên các module đó: hãy làm theo hướng dẫn của module và ngắt điện trước khi đấu.

> [!NOTE]
> **Trạng thái:** đã thiết kế xong và qua DRC, **chưa sản xuất, chưa thử trên mạch thật.** Một vài kích thước còn là ước lượng. Xem mục [Trước khi đặt mạch](#trước-khi-đặt-mạch).

## Thông số

| | |
|---|---|
| Kích thước | 90 × 70 mm, bo góc R3, 4 lỗ M3 (Ø3.2 mm) cách mép 4 mm |
| Lớp | 2 lớp, phủ GND cả 2 mặt + ~97 via khâu |
| Linh kiện | 100 % xuyên lỗ (THT), hàn tay được |
| Đường mạch | tín hiệu 0.25 mm, nguồn 0.5 mm, khe hở ≥ 0.2 mm, via 0.6/0.3 mm |
| Anten WiFi | nằm giữa 2 hàng chân ESP32, sát mép trên; vùng cấm đồng/dây/via cả 2 lớp |
| Kiểm tra | ERC 0 lỗi; DRC **0 vi phạm, 0 chưa nối, 0 lệch sơ đồ** ([docs/drc_report.txt](docs/drc_report.txt)) |
| Công cụ | KiCad 10.0.8, SKiDL 3.0, Freerouting 2.6.0 |

## Các khối trên board

| Ký hiệu | Chức năng | Ghi chú |
|---|---|---|
| U1 | Đế cắm ESP32 DevKit 38 chân (USB-C, CP2102) | 2 header cái 1x19, hai hàng cách **25.4 mm**; anten ở mép trên, cổng USB-C ở dưới |
| J1 | LCD ST7735S 1.8" (header cái 1x8) | từ trên xuống BLK, CS, DC, RST, SDA, SCL, VDD, GND; màn **ngửa lên**, thân nhô ra ngoài mép phải |
| J2 | Cổng PZEM-004T (1x4) | 5V, TX, RX, GND, ghi theo tên chân **của PZEM** (TX→TX, RX→RX); cầu chia áp 1k/2k hạ TX 5 V của PZEM xuống 3.3 V |
| J3 | Nguồn 5 V (domino vặn vít 5.08 mm) | nhận 5 V từ **HLK-PM01**; qua diode Schottky 1N5819 vào chân 5V của ESP32: chống cắm ngược cực và chống dòng chảy ngược về nguồn ngoài |
| J4 | Module relay RY-RL5V101 (1x4) | JD-VCC (5V), VCC (3V3), IN, GND; **rút jumper** VCC–JD_VCC trên module. Relay kích mức thấp, R 10k kéo lên 3V3 để relay không đóng nhầm khi khởi động |
| SW1 / SW2 | Nút ON / OFF (Omron B3F-4055, 12 × 12 mm) | bật/tắt relay tại chỗ; nằm ngay dưới màn hình |
| D1 | LED trạng thái (đỏ 5 mm) | cạnh nút bấm |
| BZ1 | Buzzer chủ động 5 V (TMB12A05) | kích qua transistor NPN S8050 + diode 1N4148 |

### Bảng chân GPIO

Lấy từ `config.py` của firmware, nên firmware chạy được ngay, không phải sửa code.

| Chức năng | GPIO | Ghi chú |
|---|---|---|
| LCD SCK / MOSI | 18 / 23 | SPI(2) |
| LCD CS / DC / RST | 5 / 21 / 22 | CS có R 10k kéo lên 3V3 (GPIO5 là chân strapping) |
| SPI MISO | 19 | firmware khai báo cho SPI, **để trống** |
| Relay | 26 | kích mức thấp, R 10k kéo lên 3V3 |
| Nút ON / OFF | 32 / 33 | pull-up trong, nhấn = GND |
| LED trạng thái | 2 | qua R 330 Ω |
| Buzzer | 25 | PWM → R 1k → S8050 |
| PZEM RX2 / TX2 | 16 / 17 | UART2, 9600 8N1 |

Bảng đầy đủ 38 chân: [docs/esp32_pin_map.md](docs/esp32_pin_map.md).

## Hình ảnh và tài liệu

| Mặt trên | Mặt dưới (đã lật gương) |
|---|---|
| ![Mặt trên](docs/pcb_top_2d.svg) | ![Mặt dưới](docs/pcb_bottom_2d.svg) |

- Sơ đồ nguyên lý: [docs/esp32_energy_monitor_schematic.pdf](docs/esp32_energy_monitor_schematic.pdf)
- Từng lớp PCB (7 trang): [docs/esp32_energy_monitor_layers.pdf](docs/esp32_energy_monitor_layers.pdf)
- Bản in 1:1 mặt trên, để ướm linh kiện: [docs/print_1to1_top.pdf](docs/print_1to1_top.pdf)
- Ảnh 3D: [trên](docs/pcb_3d_top.png), [dưới](docs/pcb_3d_bottom.png), [nghiêng](docs/pcb_3d_iso.png)
- **Lý do của từng quyết định thiết kế:** [docs/design_notes.md](docs/design_notes.md)

## Trước khi đặt mạch

Vài kích thước dưới đây là ước lượng hoặc mới đo một lần. In [docs/print_1to1_top.pdf](docs/print_1to1_top.pdf) ở **tỉ lệ 100 %** (tắt "Fit to page"), dùng thước kiểm tra viền board đúng **90 mm**, rồi đặt linh kiện thật lên giấy để so:

1. **ESP32 DevKit 38 chân:** hai hàng chân phải trùng với 2 hàng lỗ (cách nhau **25.4 mm**). Ảnh quảng cáo của module gợi ý 22.86 mm, nên đây là chỗ quan trọng nhất cần ướm. Cổng USB-C không bị linh kiện nào chắn.
2. **Màn LCD:** thân màn (vẽ ước lượng 58 × 34.5 mm) không đè lên lỗ vít M3 bên phải.
3. **Nút B3F-4055 và domino:** chân khớp lỗ.
4. **Buzzer TMB12A05:** khoảng cách 2 chân đúng 7.6 mm.

## Đặt mạch ở JLCPCB

1. Vào jlcpcb.com và tải lên [fab/esp32_energy_monitor_gerber.zip](fab/esp32_energy_monitor_gerber.zip).
2. Kiểm tra JLCPCB tự nhận **2 lớp, 90 × 70 mm**.
3. Chọn dày 1.6 mm, bề mặt HASL; màu tùy ý.
4. **Không** chọn lắp ráp (PCB Assembly), vì board hàn tay.

Gerber xuất theo hướng dẫn KiCad của JLCPCB: đuôi Protel, file khoan Excellon tách PTH/NPTH. Script xuất cũng tự kiểm: đủ lớp, kích thước viền, đồng nằm trong viền, số lỗ khoan khớp với board.

## Bản 1 lớp: tự làm mạch tại nhà

Nếu không đặt xưởng mà muốn tự ăn mòn (ủi nhiệt hoặc phơi sáng) trên phíp đồng **1 mặt**, dùng bản trong [hardware_1layer/](hardware_1layer/) và [fab_1layer/](fab_1layer/). Bản này cùng sơ đồ, cùng vị trí linh kiện, lỗ vít và nút như bản 2 lớp, nên vẫn lắp vừa hộp in 3D.

| Mặt dưới (đồng, đã lật gương) | Mặt trên (dây nối W1…W13) |
|---|---|
| ![Mặt dưới 1 lớp](docs/1layer/pcb_1layer_bottom_2d.svg) | ![Mặt trên 1 lớp](docs/1layer/pcb_1layer_top_2d.svg) |

- **Đồng chỉ ở mặt dưới:** tín hiệu 0.4 mm, nguồn 0.8 mm, khe ≥ 0.3 mm, pad to hơn (viền ~0.6 mm) cho dễ khoan và hàn.
- **13 dây nối ở mặt linh kiện:** mỗi dây có 2 lỗ Ø0.8 riêng, có 2 dây đi qua 3 lỗ. Danh sách có tọa độ và chiều dài: [fab_1layer/esp32_energy_monitor_1layer_day_noi.csv](fab_1layer/esp32_energy_monitor_1layer_day_noi.csv).
- **DRC:** 0 vi phạm, 0 chưa nối, 0 lệch sơ đồ.

**Các bước:**
1. In [fab_1layer/esp32_energy_monitor_1layer_dong_mat_duoi_1to1.pdf](fab_1layer/esp32_energy_monitor_1layer_dong_mat_duoi_1to1.pdf) ở **tỉ lệ 100 %** (tắt "Fit to page") bằng máy in laser, lên giấy bóng / giấy decal.
   - Đo viền board đúng **90 × 70 mm**.
   - **Không lật gương khi in:** úp mặt mực xuống mặt đồng thì hình tự đúng chiều.
2. Ủi (hoặc phơi sáng), ăn mòn, rửa mực.
3. Khoan theo chấm tâm:
   - mũi **0.8 mm**: chân điện trở, diode, Q1, tụ và lỗ dây nối;
   - mũi **1.0 mm**: header ESP32, LCD, relay, PZEM; vài lỗ 0.9–1.3 mm cho LED, domino, nút;
   - mũi **3.2 mm**: 4 lỗ vít;
   - mũi **1.8 mm**: chốt nhựa nút B3F.
   - Bảng đủ các cỡ lỗ: xem mục bản 1 lớp trong [docs/design_notes.md](docs/design_notes.md).
4. Hàn **dây nối trước** (dây đồng bọc nhựa, ví dụ dây mạng tách sợi), theo [hướng dẫn mặt trên](fab_1layer/esp32_energy_monitor_1layer_huong_dan_mat_tren.pdf) và file CSV. Sau đó mới hàn linh kiện. Dây W11 (+3V3) chạy dưới module ESP32, nên đi sát mặt board.
5. Kiểm thông mạch từng dây nối bằng đồng hồ trước khi cắm ESP32.

Lỗ dây nối không mạ đồng, nên hàn ở mặt dưới (mặt đồng) như chân linh kiện. Muốn nhờ xưởng làm mạch 1 mặt thì dùng [fab_1layer/esp32_energy_monitor_1layer_gerber_1lop.zip](fab_1layer/esp32_energy_monitor_1layer_gerber_1lop.zip). Có xưởng thì nên đặt luôn bản 2 lớp (giá như nhau, không phải hàn dây nối).

## Linh kiện

BOM đầy đủ (mở được bằng Excel): [fab/esp32_energy_monitor_bom.csv](fab/esp32_energy_monitor_bom.csv).

| Số lượng | Linh kiện |
|---|---|
| 7 | Điện trở 1/4 W: 330 Ω ×1, 1 kΩ ×2, 2 kΩ ×1, 10 kΩ ×3 |
| 2 | Tụ gốm 100 nF |
| 2 | Tụ hóa Ø5 mm: 10 µF ×1, 47 µF ×1 (≥ 16 V) |
| 1 + 1 | Diode 1N4148, diode Schottky 1N5819 |
| 1 | Transistor NPN S8050 (TO-92; lỗ trên board bước 2.54 mm, bẻ 2 chân ngoài ra khi hàn) |
| 1 | LED đỏ 5 mm |
| 1 | Buzzer chủ động 5 V TMB12A05 (Ø12 mm) |
| 2 | Nút nhấn Omron B3F-4055 (12 × 12 mm, 4 chân) |
| 2 + 1 | Header cái 1x19 (đế ESP32), header cái 1x8 (LCD) |
| 2 | Header đực 1x4 (J2 PZEM, J4 relay) |
| 1 | Domino vặn vít 2P bước 5.08 mm (KF301-2P / DG301) |
| — | Module cắm lên board: ESP32 DevKit 38 chân (USB-C, CP2102), LCD ST7735S 1.8" SPI 8 chân |
| — | Module ngoài board (có 220 V): PZEM-004T V3.0 100 A + CT PZCT-02, relay RY-RL5V101, nguồn HLK-PM01, ổ cắm SOPOKA T32 |

## Hàn và cấp điện lần đầu

1. Hàn linh kiện thấp trước: điện trở, diode, rồi tụ gốm, nút, transistor, LED, tụ hóa, buzzer và cuối cùng là các header.
2. Linh kiện có cực:
   - **Diode:** vạch trên thân trùng với chữ "K" trên board.
   - **Tụ hóa:** chân dài là cực + (dấu "+" trên board).
   - **LED:** chân ngắn / mặt vát là K, cắm vào pad vuông.
   - **S8050:** thứ tự chân E-B-C theo footprint; xem lại datasheet của lô hàng mình mua.
3. **Chưa cắm ESP32 và LCD.** Đo bằng đồng hồ:
   - giữa +5V và GND, giữa 3V3 và GND: không được chập;
   - cấp 5 V vào J3: chân 5V của đế U1 (dưới cùng bên trái) phải có khoảng 4.5–4.9 V (5 V trừ sụt áp của diode Schottky).
4. Cắm ESP32 và LCD, nạp firmware, rồi thử lần lượt LED, buzzer, 2 nút, relay và PZEM.

Lưu ý về module relay: **rút jumper VCC–JD_VCC** rồi nối đúng tên chân: JD-VCC (5 V, cấp cuộn relay), VCC (3.3 V, cấp optocoupler), IN, GND. Nếu để jumper và cấp 5 V vào VCC, mức cao 3.3 V của ESP32 có thể không tắt hẳn optocoupler, nên relay có thể không nhả. Thử với module của bạn trước khi đấu tải.

Lưu ý về màn LCD: firmware vẽ màn ngang 160×128. Nếu hình bị lộn ngược 180°, đổi giá trị MADCTL (lệnh `0x36`) trong `display.py` của firmware; board không cần sửa.

## Hộp in 3D

![Hộp tách lớp](docs/enclosure_exploded.png)

Hộp chỉ chứa board, kích thước ngoài 153 × 79 × 33 mm, in FDM. Các module 220 V (PZEM, relay, HLK-PM01) để trong hộp riêng.

| File | Dùng để |
|---|---|
| [enclosure/enclosure_base.stl](enclosure/enclosure_base.stl) | Đáy hộp, in miệng hướng lên |
| [enclosure/enclosure_lid.stl](enclosure/enclosure_lid.stl) | Nắp, đã úp sẵn (mặt ngoài nằm trên bàn in), không cần support |
| [enclosure/button_cap_x2.stl](enclosure/button_cap_x2.stl) | Nút nối dài, **in 2 cái** |
| [enclosure/enclosure_assembly.step](enclosure/enclosure_assembly.step), [enclosure.FCStd](enclosure/enclosure.FCStd) | Bản lắp ráp có board, mở bằng FreeCAD |
| [enclosure/enclosure.py](enclosure/enclosure.py) | Script FreeCAD sinh ra mọi file trên; đổi tham số ở đầu file rồi chạy lại |

- **In:** PLA hoặc PETG, lớp 0.2 mm, 4 vòng thành, infill 20 %.
- **Vít:**
  - 4 × M3 × 8 bắt board vào cột đỡ;
  - 4 × M3 × 10 bắt nắp.
  - Đều là vít tự ren vào lỗ Ø2.5; có thể khoan rộng ra Ø4 để dùng tán cấy nhiệt M3.
- **Lỗ và khe:**
  - thành trái: khe dây domino (nguồn 5 V) và khe dây relay;
  - thành trước: lỗ USB-C để nạp code khi đã đóng nắp, và khe dây PZEM;
  - nắp: cửa sổ LCD, 2 nút, lỗ LED, lỗ loa buzzer.
- **Trước khi in, đo module thật và sửa các số có ghi `# ĐO` trong `enclosure.py`:**
  - vị trí cổng USB-C của ESP32;
  - vị trí vùng hiển thị trên thân LCD;
  - chiều cao nút B3F.

  Chạy lại script bằng:

  ```powershell
  & "C:\Users\admin\AppData\Local\Programs\FreeCAD 26.3\bin\freecadcmd.exe" -c "exec(open(r'enclosure\enclosure.py', encoding='utf-8').read())"
  ```

## Cấu trúc repo

```
hardware/                 project KiCad (.kicad_pro / .kicad_sch / .kicad_pcb)
  scripts/                script pcbnew: dựng board, đi dây, DRC, xuất file sản xuất
hardware_1layer/          bản 1 lớp tự làm mạch (sinh từ cùng script, cờ --1layer)
lib/                      symbol + footprint ESP32 DevKit 38 chân (make_lib.py sinh ra)
enclosure/                hộp in 3D: enclosure.py (FreeCAD) → STL/STEP/FCStd + enclosure_check.txt
skidl/                    netlist SKiDL (nguồn kết nối) và script sinh/kiểm sơ đồ
fab/                      Gerber zip + BOM: thứ cần để đặt mạch
fab_1layer/               bản 1 lớp: PDF in ủi nhiệt 1:1, hướng dẫn mặt trên, danh sách dây nối
docs/                     ghi chú thiết kế, PDF, ảnh, báo cáo ERC/DRC, bảng chân
tools/kicad_config/       bảng thư viện cho kicad-cli (không dùng cấu hình cá nhân)
```

## Dựng lại từ script

Toàn bộ sơ đồ và layout sinh ra từ script, nên có thể dựng lại từ đầu. Mở thẳng `hardware/esp32_energy_monitor.kicad_pro` bằng KiCad 10 để xem hay sửa tay cũng được.

**Cần cài:**
- KiCad 10;
- Python với SKiDL 3.0;
- Java 25 và Freerouting 2.6.0: tải `freerouting-2.6.0.jar` từ [trang releases của Freerouting](https://github.com/freerouting/freerouting/releases) rồi đặt vào `tools/`.

**Lưu ý:** các script đang ghi cứng đường dẫn cài KiCad trên máy Windows của tác giả (`C:\Users\admin\AppData\Local\Programs\KiCad\10.0`). Sửa các biến `CLI`, `FP_ROOT`, `KICAD_SYM` ở đầu script (và `KICAD10_SYMBOL_DIR` / `KICAD10_FOOTPRINT_DIR` trong `skidl/check_schematic.py`) cho đúng máy bạn. Script tự trỏ `KICAD_CONFIG_HOME` tới `tools/kicad_config`, nên không đụng tới cấu hình KiCad cá nhân của bạn.

**Thứ tự chạy:**

| Bước | Lệnh | Chạy bằng |
|---|---|---|
| 1. Thư viện ESP32 | `lib/make_lib.py` | Python bất kỳ, trong `lib/` |
| 2. Netlist | `skidl/energy_monitor.py` | Python có SKiDL, trong `skidl/` |
| 3. Sơ đồ | `skidl/make_schematic.py` → `skidl/check_schematic.py` | Python có SKiDL, trong `skidl/` |
| 4. Luật thiết kế | `hardware/scripts/setup_rules.py` | Python bất kỳ |
| 5. Đặt linh kiện | `hardware/scripts/build_board.py` | Python của KiCad |
| 6. Đi dây + phủ đồng | `hardware/scripts/route_board.py` | Python của KiCad |
| 7. DRC | `hardware/scripts/check_board.py` | Python của KiCad |
| 8. File sản xuất | `hardware/scripts/make_fab.py` | Python của KiCad |

**Bản 1 lớp:** chạy bước 5–7 với cờ `--1layer` (ví dụ `build_board.py --1layer`), rồi `hardware/scripts/make_fab_1layer.py` thay cho bước 8. Bước đi dây 1 lớp chạy Freerouting nhiều lần nên mất khoảng 15–25 phút.

SKiDL ghi file `.log` / `.erc` vào thư mục đang đứng, nên hãy chạy bước 2–3 trong `skidl/`. Freerouting cho kết quả hơi khác nhau giữa các lần chạy. Sau bước 6, luôn chạy bước 7: DRC phải ra 0 vi phạm, 0 chưa nối, 0 lệch sơ đồ.
