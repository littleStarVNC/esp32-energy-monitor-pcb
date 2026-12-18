# Ghi chú thiết kế — ESP32 Energy Monitor (board đế)

Mỗi quyết định có lý do ngắn gọn. Cập nhật theo từng giai đoạn.

## Phạm vi
- Board đế cho ESP32 DevKit + LCD ST7735 + LED + buzzer + 2 nút + các header nối module ngoài.
- **Không có điện 220 V AC trên board.** PZEM-004T, relay và nguồn AC/DC là module riêng, chỉ nối qua header thấp áp.

## Giai đoạn 0 — Chân GPIO (2026-12-17)

**Nguồn sự thật: firmware trong repo** `final/final/firmware/micropython/config.py` (người dùng chọn). Lý do: firmware chạy được ngay, không phải sửa code. Bảng chân người dùng nhớ (CS=14, DC=27, RST=26, LED=32, buzzer=33) **không dùng**.

| Chức năng | GPIO | Kiểu | Nguồn trong code |
|---|---|---|---|
| LCD SCK | 18 | SPI(2) SCK | config.py:24, display.py:45-46 |
| LCD MOSI (SDA) | 23 | SPI MOSI | config.py:25 |
| SPI MISO | 19 | code chiếm cho SPI, LCD không dùng → **để trống trên PCB** | display.py:46 |
| LCD CS (in "DS") | 5 | output | config.py:26 |
| LCD DC | 21 | output | config.py:27 |
| LCD RST | 22 | output | config.py:28 |
| Relay | 26 | output, kích mức thấp | config.py:19-21, main.py:35 |
| Nút ON | 32 | input pull-up trong, nhấn = GND | config.py:29, main.py:37 |
| Nút OFF | 33 | input pull-up trong, nhấn = GND | config.py:30, main.py:38 |
| LED trạng thái | 2 | output | config.py:31, main.py:36 |
| Buzzer | 25 | PWM 500–1200 Hz, duty 50 % | config.py:32, main.py:113-120 |
| PZEM → ESP32 (RX2) | 16 | UART2 RX 9600 8N1 | config.py:22, main.py:39-40 |
| ESP32 → PZEM (TX2) | 17 | UART2 TX | config.py:23, main.py:39-40 |

Kiểm tra xung đột:
- GPIO2 (strapping): LED + R xuống GND giữ mức thấp → không cản trở chế độ nạp.
- GPIO5 (strapping, mặc định HIGH): thêm R 10 kΩ kéo lên 3V3 để giữ đúng mức strap và LCD không bị chọn khi boot.
- GPIO0/12/15, flash 6–11, chỉ nhập 34–39: không dùng.
- GPIO26 thả nổi từ lúc reset đến khi main.py chạy → R 10 kΩ kéo lên 3V3 để relay kích mức thấp không đóng nhầm.

## Phần cứng đã xác nhận với người dùng
- **ESP32:** DevKit 30 chân kiểu DOIT (ESP-WROOM-32), có RX2/TX2, 2 hàng chân cách nhau **25.4 mm**, bước chân 2.54 mm. Thứ tự chân khớp bảng mẫu (anten ở trên, USB ở dưới, nhìn mặt linh kiện):
  - Hàng trái từ trên xuống: EN, VP(36), VN(39), D34, D35, D32, D33, D25, D26, D27, D14, D12, D13, GND, VIN
  - Hàng phải từ trên xuống: D23, D22, TX0, RX0, D21, D19, D18, D5, TX2(17), RX2(16), D4, D2, D15, GND, 3V3
- **LCD ST7735 1.8":** 8 chân từ trái qua phải GND, VDD, SCL, SDA, RST, DC, DS(=CS), BLK. Cắm thẳng lên board qua header cái 1x8 đặt ở mép board, thân màn nhô ra ngoài board.
  - VDD và BLK nối **3V3**. Lý do: an toàn cho cả loại module có hay không có IC ổn áp; code không điều khiển đèn nền.
  - Kích thước module chưa đo (tham khảo MSP1803: 58 × 34.5 mm) → chừa ~8 mm mỗi bên J1 dọc mép board.
- **Buzzer:** loại chủ động 5 V, chân cách 7.6 mm (giá trị điển hình của buzzer 12 mm, chưa đo). Mạch kích NPN S8050 + diode 1N4148. Code phát PWM vào buzzer chủ động nên tiếng hơi rè, mạch vẫn đúng.

## Các khối đưa lên board (người dùng đồng ý theo đề xuất)
- 2 nút ON/OFF (GPIO32/33): firmware dùng để bật/tắt relay tại chỗ.
- Header relay 1x3 (5V, IN, GND): relay là chức năng chính của firmware; module relay nằm ngoài board.
- Cổng PZEM J2 1x4 (5V, TX, RX, GND) trên GPIO16/17: firmware đọc PZEM qua UART2; cầu chia áp 1k/2k cho PZEM-TX → GPIO16 vì TX của PZEM ra mức 5 V.
- Nguồn 5 V ngoài J3 1x2 + diode 1N5819 vào VIN: relay và PZEM ăn 5 V, USB laptop có thể không đủ dòng.
- Rủi ro đã biết: module relay 5 V kích mức thấp, khi IN nhận mức cao 3.3 V có thể không ngắt hẳn → đưa vào checklist thử với module thật.

## Giai đoạn 1 — Môi trường (2026-12-17)
- KiCad 10.0.8 (winget, cài theo người dùng): `C:\Users\admin\AppData\Local\Programs\KiCad\10.0`.
- Freerouting 2.6.0 cần Java 25 → cài thêm Temurin 25 JRE song song Java 21 (người dùng chọn), để dùng bản Freerouting mới nhất.
- Avast Web Shield chặn chứng chỉ SSL → chạy conda với `CONDA_SSL_VERIFY=truststore` (vẫn xác minh SSL, chỉ dùng kho chứng chỉ Windows).

## Giai đoạn 3 — Sơ đồ nguyên lý (2026-12-17)

### Quy trình (tái tạo được)
Chạy trong `pcb\skidl` bằng `"C:\Users\admin\miniconda3\envs\pcb\python.exe"`:
1. `..\lib\make_lib.py` (chạy trong `pcb\lib`) → symbol + footprint ESP32 DevKit.
2. `energy_monitor.py` → ERC SKiDL + `energy_monitor.net`. Đây là **nguồn sự thật duy nhất** về kết nối.
3. `make_schematic.py` → `hardware\esp32_energy_monitor.kicad_sch`, xếp theo 6 khối, kết nối lấy từ netlist.
4. `check_schematic.py` → nâng file lên định dạng KiCad 10, ERC kicad-cli, so netlist sơ đồ với SKiDL, kiểm tra footprint/pad, xuất PDF + bảng chân vào `docs\`.

kicad-cli dùng `KICAD_CONFIG_HOME=pcb\tools\kicad_config`. Thư mục này chứa bảng thư viện toàn cục chép từ template của KiCad, để chạy được mà không đụng tới `%APPDATA%`.

### Quyết định
- **Vẽ sơ đồ bằng script riêng thay vì schematizer.** Lý do: SKiDL 3.0 + schematizer 0.3.0 ở chế độ vẽ dây bị lỗi định tuyến (RoutingFailure). Chế độ nhãn ra sơ đồ đúng kết nối nhưng xếp lộn xộn, chữ đè nhau. Người dùng chọn phương án script xếp theo khối. Kết nối vẫn 100% từ netlist SKiDL, và mỗi lần sinh đều được so lại.
- **Symbol/footprint ESP32 tự làm** (`lib\esp32_energy_monitor.*`). Lý do: thư viện KiCad 10 không có DevKit 30 chân. Chân 1–15 = hàng trái, 16–30 = hàng phải, đếm từ phía anten, đúng thứ tự silkscreen đã xác nhận. Pad 1.7/1.0 mm giống PinSocket của KiCad. Hai hàng cách 25.4 mm. Tên chân ghi cả silkscreen và GPIO (vd. `RX2/IO16`).
- **Kích thước thân DevKit trên lớp Fab/Courtyard là ƯỚC LƯỢNG** (28.3 mm rộng, anten 11 mm trên chân 1, 4.5 mm dưới chân 15). Phải đo trước Giai đoạn 4 vì nó quyết định vùng anten nhô ra mép board.
- **R3 10k kéo base Q1 xuống GND** (thêm so với brief). Lý do: lúc boot/reset GPIO25 thả nổi → buzzer có thể kêu.
- **C3 100n + C4 47µ trên +5V.** Lý do: lọc nguồn cho cuộn relay, buzzer và PZEM, nhất là khi chạy bằng USB.
- **Giá trị/linh kiện:** R 1/4 W THT (DIN0207, bước 10.16 mm), tụ gốm đĩa 5 mm, tụ hóa Ø5 mm bước 2 mm, LED 5 mm, 1N4148 DO-35, 1N5819 DO-41, S8050 TO-92 chân rộng 2.54 mm (1=E, 2=B, 3=C theo symbol KiCad; xem mục Rà soát hàn tay), nút Omron B3F 12×12 mm THT, buzzer 12 mm bước 7.6 mm, R5 = 2k (dãy E24).
- **J2 PZEM ghi theo tên chân của PZEM:** chân 2 nối TX của PZEM, chân 3 nối RX của PZEM. Lý do: cắm dây thẳng "TX→TX", nhãn trên silkscreen không bị nhầm.
- **J3 là header 1x2 2.54 mm** theo brief. Nếu cần dòng lớn hơn hoặc vặn vít thì có thể đổi sang domino 5.08 mm.
- **PWR_FLAG** đặt trên +5V (nguồn từ USB qua DevKit hoặc từ J3 qua D3, đều là chân thụ động) và GND. +3V3 có chân `power_out` của DevKit nên không cần cờ.

### Kết quả kiểm tra
- ERC SKiDL: 0 lỗi, 0 cảnh báo. ERC kicad-cli: **0 vi phạm** (`docs\erc_report.txt`).
- Netlist sơ đồ = netlist SKiDL: 20 net, 23 linh kiện, cùng tên net và cùng tập chân. Không có net 1 chân. 14 chân ESP32 không dùng có dấu X.
- 23/23 footprint có trong thư viện, mọi chân đang dùng đều có pad cùng số.
- kicad-happy `analyze_schematic`: không có lỗi mạch.
  - DS-001/SS-001: chưa có MPN/datasheet. Chấp nhận ở giai đoạn này; bổ sung mã LCSC khi làm BOM ở Giai đoạn 5.
  - RS-001 "+5V_EXT không có nguồn": nguồn nằm ngoài board, cấp qua J3, nên đây là chủ ý.
  - Header không có ESD: chấp nhận cho board thử nghiệm cắm module bằng dây Dupont.

## Giai đoạn 4 — Layout

### Quy trình (chạy lại được từ đầu)
Mọi script chạy bằng Python của KiCad (`...\KiCad\10.0\bin\python.exe`), từ thư mục tạm.
1. `hardware\scripts\setup_rules.py` → ghi luật JLCPCB và net class vào `.kicad_pro`.
2. `hardware\scripts\build_board.py` → dựng board mới bằng `NewBoard`:
   - lấy netlist từ sơ đồ (kicad-cli), gắn footprint + UUID để so khớp sơ đồ;
   - đặt linh kiện, vẽ viền, lỗ M3, vùng cấm, silkscreen.
3. `hardware\scripts\route_board.py`:
   - đi tay 5 dây LCD (khóa);
   - xuất DSN → Freerouting 2.6.0 không GUI → nạp SES;
   - dọn bản trùng và đoạn dây siêu ngắn;
   - phủ GND 2 mặt, khâu via, fill.
4. `hardware\scripts\check_board.py [--report ...]` → `kicad-cli pcb drc --severity-all --schematic-parity`. Thoát mã 1 nếu còn bất kỳ lỗi, cảnh báo, chỗ chưa nối hay lệch sơ đồ nào.

### Luật (JLCPCB, mức an toàn)
- 2 lớp, 90 × 70 mm, bo góc R3, 4 lỗ M3 (3.2 mm) cách mép 4 mm.
- Net class:
  - Default: dây 0.25 mm, khe 0.2 mm.
  - Power (+5V, +3V3, GND, +5V_EXT): dây 0.5 mm.
- Via 0.6/0.3 mm. Đồng cách mép 0.5 mm. Vành khuyên 0.15 mm. Lỗ–lỗ 0.5 mm.
- Chữ silkscreen ≥ 0.8 mm cao, nét ≥ 0.15 mm. Lỗi chữ đè chữ, chữ đè đồng, chữ ra mép được nâng lên mức *error*.

### Quyết định đặt linh kiện
- **ESP32 ở giữa, anten hướng lên mép trên.** Tâm chân 1 (EN) cách mép trên 2.54 mm, nên toàn bộ anten của DevKit (ước lượng 4–11 mm trên chân 1) nhô ra ngoài board.
  - Thêm 2 vùng cấm, rộng x = 29…61 mm (bao trùm bề ngang module):
    - `ANTENNA_KEEPOUT`: cấm đồng, dây, via cả 2 lớp sát mép;
    - `ANTENNA_NO_POUR`: không phủ GND tới giữa chân 1 và 2.
  - Lý do: đồng gần anten PCB làm lệch cộng hưởng, giảm tầm WiFi.
- **Hướng LCD (người dùng chọn: hàng chân ở cạnh dưới màn hình).**
  - Màn nằm phẳng, nhô ra ngoài mép phải, xoay 90° theo chiều kim đồng hồ.
  - Vì vậy trên J1, **GND ở trên cùng, BLK ở dưới cùng**. Đây là hướng mặc định của footprint, nên J1 xoay 0°.
  - J1 đặt ở y = 21.59…39.37 mm: thân màn (ước lượng 58 × 34.5 mm, căn giữa J1) nằm giữa hai lỗ M3 bên phải, không đè đầu vít. Đường bao thân màn vẽ trên lớp Dwgs.User để kiểm tra.
- **Header ở mép:** J4 relay và J3 nguồn 5V ở mép trái; J1 LCD và J2 PZEM ở mép phải. Hai nút ON/OFF ở góc dưới-trái, dễ bấm, xa dây tín hiệu.
- **Dải trước đầu USB** (dưới ESP32) để trống linh kiện cao, để cắm cáp USB.
- **Tụ lọc gần chân nguồn:**
  - C3 100n sát chân VIN của ESP32; C4 47µ cạnh D3 ở lối vào 5V.
  - C1 100n + C2 10µ ở góc trên-phải, gần chân VDD của J1 và ngoài dải bus LCD.
  - Lý do dời C1/C2 khỏi vị trí sát J1: chúng chắn đường chéo của bus SPI. Module LCD đã có tụ riêng, nên khoảng cách ~12 mm tới J1 là chấp nhận được.
- **LED + buzzer đứng cạnh nhau** ở góc dưới-phải, cùng driver Q1/R2/R3/D2.
- **R4/R5 (chia áp PZEM-TX)** giữa ESP32 và J2. **R6 (kéo lên CS)** ngay cạnh bus LCD.

### Đi dây
- **5 dây LCD đi tay, khóa lại.**
  - Thứ tự chân hai đầu bắt chéo: ở U1 (trên→dưới) MOSI, RST, DC, SCK, CS; ở J1 SCK, MOSI, RST, DC, CS.
  - Freerouting không nối được MOSI (bị bó dây chắn), nên đi tay:
    - MOSI, RST, DC, CS song song 45° trên F.Cu, dây 0.3 mm, cách nhau ≥ 1.8 mm;
    - SCK đi B.Cu dưới bó dây, lên F.Cu bằng 1 via phía trên MOSI.
- **Phần còn lại: Freerouting** (≤ 100 lượt, chạy không GUI).
  - Khe hở trong file DSN nâng lên 0.22 mm. Lý do: Freerouting làm tròn hình học, từng để khe 0.196 mm.
  - Thêm dải cấm đi dây/via 0.8 mm quanh mép. Lý do: Freerouting không biết luật "đồng cách mép 0.5 mm".
  - Kết quả không hoàn toàn giống nhau giữa các lần chạy. Lần cuối: 147 đoạn dây, 5 via tín hiệu, mọi dây nguồn rộng 0.5 mm.
- **Phủ GND cả 2 mặt** (trừ dải anten):
  - khe 0.3 mm, nối pad bằng thermal 0.5/0.5 mm;
  - ~95 via khâu GND theo lưới 6 mm, chỉ đặt ở chỗ cả 2 lớp đều có đồng (cách mép vùng ≥ 0.5 mm).
  - Fill lần đầu giữ đảo, khâu via, rồi mới bật "xóa đảo". Nhờ vậy vùng B.Cu dưới module ESP32 (bị hàng pad + dây bao kín) được nối GND qua via thay vì bị xóa. Không còn đồng trôi nổi.

### Silkscreen
- Refdes mọi linh kiện. Tên 30 chân ESP32 giữa 2 hàng. Đánh dấu chân 1.
- Nhãn chân cho J1 (GND/VDD/SCL/SDA/RST/DC/CS/BLK), J2 (5V/TX/RX/GND — tên phía PZEM), J4 (5V/IN/GND), J3 (+5V/GND).
- Nhãn "ON"/"OFF" cho 2 nút.
- Cực tính: "+" của tụ hóa, "K" và vạch catot của diode, pad vuông = chân 1 / catot LED.
- Tên dự án "ESP32 Energy Monitor — rev A 2026-12-17".

### Kết quả kiểm tra
- `kicad-cli pcb drc --severity-all --schematic-parity`: **0 vi phạm, 0 chưa nối, 0 lệch sơ đồ** (`docs\drc_report.txt`). Cảnh báo cũng 0.
- Các kiểm tra mà KiCad mặc định bỏ qua (giữ nguyên):
  - "footprint không có courtyard": mọi footprint ở đây đều có courtyard;
  - "đầu dây lệch tâm via";
  - "tuning profile": không có dây đo chiều dài;
  - "footprint không khớp bộ lọc của symbol": footprint chọn có chủ ý, vd. tụ đĩa THT;
  - "loại linh kiện không khớp pad".
- Model 3D của ESP32: 2 header cái 1x15 khớp đúng 2 hàng pad trên ảnh render. Offset (±12.7, 17.78) đã được kiểm.
- Ảnh trong `docs\`:
  - `pcb_top_2d.svg`, `pcb_bottom_2d.svg` (nhìn từ dưới, đã lật gương);
  - `pcb_3d_top.png`, `pcb_3d_bottom.png`, `pcb_3d_iso.png`.

### Còn ƯỚC LƯỢNG, cần đo/in 1:1 trước khi đặt
- Chiều dài anten và vị trí đầu USB của DevKit.
- Kích thước thân màn LCD.
- Bước chân buzzer 7.6 mm.

## Giai đoạn 5 — File sản xuất

### Quy trình
`hardware\scripts\make_fab.py` (Python của KiCad) xuất mọi file dưới đây và tự kiểm. Thoát mã 1 nếu sai.
- `fab\esp32_energy_monitor_gerber.zip` — gói gửi JLCPCB (Gerber + khoan + bản đồ khoan).
- `fab\esp32_energy_monitor_bom.csv` — BOM UTF-8 (có BOM để Excel đọc đúng tiếng Việt).
- `docs\esp32_energy_monitor_layers.pdf` — 7 trang, mỗi lớp một trang, kèm viền board và khung tên.
- `docs\print_1to1_top.pdf` — bản in 1:1 mặt trên để ướm linh kiện và module:
  - gồm silkscreen, Fab, viền pad, viền board, đường bao anten/LCD ước lượng;
  - không kèm khung tên, vì khung tên đè góc board.

### Quyết định
- **Thiết lập Gerber theo hướng dẫn KiCad của JLCPCB:**
  - đuôi Protel (.GTL/.GBL/...), không dùng X2, không ghi thuộc tính netlist;
  - trừ mask khỏi silkscreen, tọa độ 4.6 mm.
  - Khoan: Excellon, đơn vị mm, số thập phân, gốc tuyệt đối, PTH/NPTH tách 2 file, bản đồ khoan dạng Gerber.
  - Chỉ xuất lớp cần cho board THT: đồng, mask, silkscreen 2 mặt + Edge.Cuts. Không xuất paste vì không có SMD.
- **Khi đặt JLCPCB:** 2 lớp, 1.6 mm, HASL. Vì là board THT hàn tay nên **không** chọn lắp ráp (SMT assembly).
- **BOM không ghi mã LCSC.** Lý do: board hàn tay, linh kiện THT thông dụng, có thể mua ở chợ linh kiện. Cột "quy cách mua" đã ghi đủ thông số để mua.
  - U1 trong BOM là **2 thanh header cái 1x15** (đế cắm), không phải hàn thẳng DevKit. Lý do: tháo được ESP32 để nạp code hoặc thay thế.
  - DevKit và LCD được liệt kê là "module rời".
- **Khung tên board** ghi tên, rev A, ngày, "không có 220 V AC", và nhắc in 1:1.
- **Trong git:** commit file zip + BOM (thứ để đặt mạch); thư mục `fab\gerber\` rời được sinh lại nên bỏ qua.
  - `tools\kicad_config` chỉ commit 2 bảng thư viện. Các file `.json` KiCad tự ghi là cấu hình riêng của máy nên bỏ qua.

### Kết quả tự kiểm
- Đủ 7 lớp Gerber + 2 file khoan + 2 bản đồ khoan + file job.
- Viền board 90.00 × 70.00 mm. Đồng cả 2 lớp nằm trong viền, cách mép 0.5 mm.
- Số lỗ khoan theo từng cỡ khớp tuyệt đối với board:
  - PTH: 100 via 0.3 mm + 88 lỗ chân linh kiện (0.75–1.1 mm);
  - NPTH: 4 lỗ M3 3.2 mm.
- DRC sau khi ghi khung tên: vẫn 0 / 0 / 0.

## Sửa theo "Danh sách linh kiện.docx" (2026-12-17, trước khi đặt mạch)

Người dùng gửi file `Danh sách linh kiện.docx` (thư mục gốc đồ án), có mã và ảnh từng linh kiện thật. So file này với board, có các thay đổi sau. Board chưa từng được sản xuất nên vẫn gọi là rev A.

### ESP32: DevKit 38 chân (USB-C, CP2102), không phải 30 chân
- **Nguồn:** ảnh "ESP32 CP2102" trong file doc, sơ đồ chân giống ESP32-DevKitC V4. Người dùng xác nhận đang có loại 38 chân.
- **Thứ tự chân** (anten ở trên, nhìn mặt linh kiện), đánh số theo ảnh của người bán:
  - Trái, chân 1→19: 3V3, EN, VP(36), VN(39), 34, 35, 32, 33, 25, 26, 27, 14, 12, GND, 13, SD2(9), SD3(10), CMD(11), 5V.
  - Phải, chân 38→20: GND, 23, 22, TX0(1), RX0(3), 21, GND, 19, 18, 5, 17(TX2), 16(RX2), 4, 0, 2, 15, SD1(8), SD0(7), CLK(6).
- **Hai hàng cách nhau 25.4 mm:** người dùng **đo trên module thật**.
  - Ảnh trong file doc, nếu tính theo bước chân 2.54 mm, cho ra khoảng 22.8 mm. Ảnh quảng cáo có thể bị co ngang, nên lấy số đo thật.
  - Vẫn kiểm lại bằng bản in 1:1 trước khi đặt mạch.
- **Firmware không phải sửa:** mọi GPIO đang dùng đều có trên bản 38 chân.
- **Chân để trống:**
  - IO0 là chân strapping, nối nút BOOT trên DevKit.
  - SD0–SD3, CMD, CLK nối flash bên trong module, tuyệt đối không dùng.
  - IO19 (MISO) để trống như trước.
- **Anten:** khác bản 30 chân, anten của WROOM-32 nằm **giữa 2 hàng chân**, từ mép module xuống khoảng chân 3 (ước lượng 6.5 mm từ mép module).
  - Không thể đẩy anten ra ngoài mép board, vì nó nằm trong khoảng 2 hàng chân.
  - Cách xử lý: vùng cấm đồng, dây, via cả 2 lớp giữa 2 hàng, từ mép board tới 5.5 mm dưới tâm chân 1.
  - Module cắm trên đế cái cao 8.5 mm, nên anten còn cách board xa thêm.
- **Kích thước thân module là ƯỚC LƯỢNG** theo ESP32-DevKitC V4 (≈ 28 × 54 mm, USB-C nhô thêm ~1.5 mm). Chỉ dùng cho lớp Fab/Courtyard và để chừa chỗ.

### Nút ON/OFF: Omron B3F-4055 (12 × 12 mm, cao 7.3 mm)
- Footprint chính hãng của KiCad: `Button_Switch_THT:SW_SPST_Omron_B3F-40xx`.
  - Chân cách nhau 12.5 × 5 mm, kèm 2 lỗ định vị không mạ.
  - Lý do: chân của nút 12 mm không cắm được vào footprint nút 6 mm cũ.

### LCD ST7735S: đảo chiều J1 (BLK ở trên, GND ở dưới)
- Ảnh module thật: khi chữ đọc xuôi, hàng chân nằm ở **cạnh trên** (GND … BLK, trái qua phải). Câu trả lời "cạnh dưới" ở Giai đoạn 4 là nhầm.
- Màn vẫn nằm phẳng, mặt hiển thị ngửa lên, thân nhô ra ngoài mép phải, cạnh có chân quay vào ESP32. Muốn vậy thì phải xoay J1 180°.
  - Nếu giữ GND ở trên, màn phải úp xuống hoặc nằm đè lên board.
- Firmware vẽ màn ngang 160×128 (`display.py`), khớp với màn nằm ngang. Hình hiện xuôi hay lộn 180° chỉ biết khi chạy thử. Nếu ngược thì sửa giá trị MADCTL (0x36) trong firmware, không phải sửa board.

### Relay RY-RL5V101 (có optocoupler, jumper VCC–JD_VCC): J4 thành 1x4
- Thứ tự chân J4: **JD-VCC (+5V), VCC (+3V3), IN, GND**.
  - Khi dùng: **rút jumper** trên module.
  - Phía optocoupler ăn 3.3 V nên mức cao 3.3 V của ESP32 tắt hẳn LED opto, relay nhả chắc chắn.
  - Cuộn relay vẫn ăn 5 V qua JD-VCC.
- Lý do: nếu VCC = 5 V thì mức 3.3 V vẫn để LED opto dẫn yếu, relay có thể không nhả. Đây là lỗi hay gặp khi ghép ESP32 với module relay 5 V.
- R7 10k vẫn kéo IN lên 3V3, giữ relay nhả khi ESP32 đang boot.

### Nguồn 5 V ngoài (HLK-PM01 5 V 3 W): J3 thành domino vặn vít 5.08 mm
- Footprint `TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal`. Tương thích domino KF301-2P / DG301 bước 5.08 mm.
  - Lý do: đây là đường nguồn chính; dây Dupont dễ lỏng làm ESP32 reset.
- Ngân sách dòng: HLK-PM01 cho tối đa 600 mA. Tổng đỉnh ước tính ~450 mA, gồm:
  - ESP32 lúc phát WiFi ~250 mA;
  - cuộn relay ~70 mA;
  - đèn nền LCD ~40 mA;
  - buzzer ~30 mA;
  - PZEM phía TTL vài mA.

### Không đổi
- **Buzzer TMB12A05:** chủ động 5 V, 12 × 9 mm, bước chân 7.6 mm, khớp footprint cũ.
- **LED:** đỏ 5 mm.
- **Các module nằm ngoài board:** PZEM-004T V3.0 100 A + CT PZCT-02, HLK-PM01, ổ cắm SOPOKA T32. Không có 220 V trên board.

### Bố trí mới
- **Mép trái:** J4 relay (trên), J3 domino nguồn (giữa, lỗ cắm dây quay ra ngoài), buzzer + driver (dưới). Buzzer nằm gần IO25.
- **Mép phải:** J1 LCD (trên), J2 PZEM (dưới vùng thân màn, để dây Dupont không chạm màn).
- **Góc dưới-phải:** 2 nút ON/OFF và LED trạng thái, ngay dưới màn hình (người dùng chọn: nhìn màn và bấm nút cùng một chỗ).
- **Dưới đầu USB-C** của ESP32: chỉ đặt linh kiện thấp, để cắm cáp nạp code.

### Đi dây và kết quả (bố trí mới)
- **Bus LCD do Freerouting đi hết**, bỏ 5 dây đi tay của bản 30 chân, vì vị trí chân đã khác. Thứ tự chân hai đầu vẫn bắt chéo:
  - ở U1 (trên→dưới): MOSI, RST, DC, SCK, CS;
  - ở J1: CS, DC, RST, MOSI, SCK.
  - Lần này còn nhiều chỗ trống giữa U1 và J1, nên Freerouting nối đủ với vài via.
- **Lỗi của pcbnew 10 cần né:** sau `board.Remove()` (lúc dọn dây trùng), API của board đang mở hỏng dần: `ZONE.Outline()`, `GetTracks()`, `GetConnectivity()`, `LoadBoard()` trả về `SwigPyObject` trần; `Zones()`, `GetFootprints()` có lúc làm sập tiến trình. Vì vậy `route_board.py` (từ 2026-12-18) dọn dây trong một tiến trình con rồi lưu file; một tiến trình con khác nạp lại file đó để phủ GND.
- **Kết quả lần chạy cuối:**
  - 160 đoạn dây, 105 via (100 via khâu GND), sau lần sửa cho hàn tay;
  - nguồn 0.5 mm, tín hiệu 0.25 mm;
  - phủ GND: F.Cu ~5006 mm², B.Cu ~5101 mm².
- **DRC:** 0 vi phạm, 0 chưa nối, 0 lệch sơ đồ. ERC 0 vi phạm. Netlist sơ đồ = netlist SKiDL (20 net, 23 linh kiện).
- **Lỗ khoan:**
  - PTH: 105 via 0.3 mm, 27 × 0.8 (gồm 3 lỗ Q1), 2 × 0.9, 56 × 1.0, 2 × 1.1, 8 × 1.2 (nút B3F), 2 × 1.3 (domino);
  - NPTH: 4 lỗ M3 3.2 mm, 4 lỗ định vị nút 1.8 mm.

### Còn ƯỚC LƯỢNG, cần in 1:1 và ướm trước khi đặt
- Hai hàng chân ESP32 cách 25.4 mm (người dùng đã đo; ảnh quảng cáo gợi ý 22.86 mm), vị trí cổng USB-C, bề rộng module.
- Thân màn LCD (~58 × 34.5 mm).
- Đầu ra domino: lỗ cắm dây phải quay ra mép trái (đã kiểm trên ảnh render 3D của KiCad).

## Hộp in 3D (2026-12-17)
Người dùng chọn:
- hộp **chỉ chứa board** (PZEM, relay, HLK-PM01, ổ cắm đều có 220 V, để ở hộp riêng);
- **in 3D FDM**;
- **nắp bắt 4 vít M3**.

Script: `enclosure/enclosure.py` (FreeCAD 26.3, chạy không giao diện). Kết quả ghi trong `enclosure/enclosure_check.txt`.

- **Số liệu lấy từ file PCB thật:** viền, 4 lỗ M3, tâm nút B3F, LED, buzzer, J2/J3/J4, hàng chân U1.
- **Chiều cao linh kiện** đọc từ STEP xuất bằng KiCad. Cao nhất là domino J3: 13.9 mm trên mặt board.
- **Kích thước:** ngoài 153.4 × 79.4 × 32.6 mm; thành 2.2 mm, đáy 2 mm, nắp 2 mm. Phải rộng hơn board vì thân LCD nhô ra mép phải tới X 143.5.
- **Cột đỡ board cao 5 mm:** chân THT lòi dưới board tối đa ~1.9 mm.
- **Khoảng từ mặt board tới nắp: 22 mm.** Hai yếu tố quyết định:
  - ESP32 cắm đế header cái 8.5 mm + nhựa header đực 2.5 mm + module ~5 mm → đỉnh ~16 mm;
  - đầu Dupont trên J2/J4 cao ~16.5 mm, cần thêm chỗ uốn dây.
- **Vít nắp:** trụ ở 4 góc, tâm cách góc trong 0.9 mm. Kiểm tra thì trụ cách cung bo R3 của board ≥ 0.5 mm, nên không phải nới hộp.
- **LCD:**
  - mặt kính ước lượng thấp hơn nắp ~7 mm, nên nắp có viền thả xuống quanh cửa sổ (cách kính ~1.8 mm) để che phần trong hộp; mép cửa sổ vát 1.6 mm cho dễ nhìn;
  - đầu tự do của LCD tì lên một trụ ở đáy để không chỉ treo trên header.
- **Nút:** nút nối dài in rời, thân Ø7 trong lỗ Ø7.5. Có ống dẫn hướng dài 6 mm dưới nắp. Mũ Ø10.5 nổi 1 mm trên nắp, nên nút không rơi vào hộp và hành trình 0.25 mm của B3F không bị chặn.
- **LED:** lỗ Ø5.4, có ống chắn sáng xuống cách đỉnh LED ~1 mm.
- **Buzzer:** 7 lỗ Ø2 phía trên.
- **Lỗ và khe trên thành:**
  - thành trái: khe dây domino J3 (mở tới 3 mm trên mặt board) và khe dây relay J4;
  - thành trước: lỗ USB-C 15 × 8.4 mm ở X=45 (cắm nạp code khi đã đóng nắp) và khe dây PZEM J2 (đường ra ngắn nhất từ J2).
- **Kiểm tra trong script:** cho từng khối của board STEP và các khối ước lượng (ESP32, LCD, đầu USB-C, B3F, đầu Dupont) giao với đáy, nắp và nút. Kết quả 0 va chạm; các khối hợp lệ, mỗi chi tiết là 1 khối liền.
- **CẦN ĐO trước khi in** (trong script đánh dấu `# ĐO`):
  - kích thước và độ cao module ESP32, vị trí cổng USB-C (giả định giữa cạnh dưới, tâm cao 14.2 mm trên mặt board);
  - vị trí vùng hiển thị LCD trên thân module (giả định giữa thân) và độ cao mặt kính;
  - chiều cao nút B3F-4055 (7.3 mm);
  - mặt sau LCD chỗ trụ tì có linh kiện hay không.

## Rà soát chạy được / lắp khớp / hàn tay (2026-12-17)
- **Đã kiểm:**
  - kicad-happy: phân tích sơ đồ, PCB (`--full`), đối chiếu sơ đồ với PCB (0 lỗi đối chiếu);
  - chân U1 so với `config.py` (khớp hết);
  - chiều diode, LED, tụ hóa, buzzer;
  - va chạm 3D giữa các thân linh kiện (FreeCAD, từ STEP của board);
  - khe giữa các pad khác net (pcbnew).
- **Kết luận về mạch:** đúng. Các cảnh báo "sát mép" (J1/J2/J4/SW), "+5V_EXT không có nguồn" và "thiếu mã linh kiện" là cố ý hoặc báo nhầm.
- **Sửa 2 chỗ dễ dính thiếc khi hàn tay:**
  - **SW1/SW2:** pad oval 2.9 mm của hai nút chỉ cách nhau 0.30 mm (ON ↔ OFF). Mỗi nút dời 0.75 mm ra ngoài (SW1 x 51.5 → 50.75, SW2 67.2 → 67.95), khe còn 1.81 mm.
    - Không dời một mình SW1 1.5 mm: ống dẫn hướng nút trên nắp sẽ lấn 0.2 mm vào vùng đầu cáp USB-C (script hộp báo va chạm).
  - **Q1:** đổi `TO-92_Inline` (bước 1.27, khe pad 0.22 mm, viền đồng quanh lỗ 0.15 mm) sang `TO-92_Inline_Wide` (bước 2.54, pad Ø1.5, lỗ 0.8, khe ~1 mm). Khi hàn, bẻ hai chân ngoài ra.
    - Để vùng chiếm chỗ không chồng nhau: Q1 (22, 52) → (21, 53.5), C3 (28, 50) → (28, 49), D2 (24, 57.5) → (24, 58.3).
- **Phủ GND:** bề rộng tối thiểu của lớp phủ tăng 0.25 → 0.3 mm. Với vị trí mới, đường GND từ SW1 tới R3 và dây BUZ_B cắt lớp phủ, để lại eo đồng 0.15–0.22 mm (DRC cảnh báo `connection_width`). Ở 0.3 mm, KiCad bỏ luôn các eo này.
- **Kết quả:**
  - DRC 0/0/0; Gerber tự kiểm đạt;
  - hộp không va chạm; tâm nút trong `enclosure.py` là (57.00, 62.70) và (74.20, 62.70);
  - khe pad khác net nhỏ nhất giữa hai linh kiện khác nhau là 1.4 mm (C1–C2);
  - khe nhỏ nhất trong cùng một linh kiện là 0.4 mm (tụ hóa bước 2 mm, footprint chuẩn).

## Bản 1 lớp tự làm mạch tại nhà (2026-12-18)
Bản 2 lớp ở `hardware/` vẫn là bản chính để đặt JLCPCB (giá như nhau, lỗ có mạ đồng nên chắc hơn). Bản 1 lớp ở `hardware_1layer/` dành cho ăn mòn tại nhà (ủi nhiệt / phơi sáng). Cùng sơ đồ, cùng vị trí linh kiện, lỗ vít và nút như bản 2 lớp, nên vẫn dùng chung hộp in 3D.

- **Dựng bằng cùng script, thêm cờ `--1layer`:** `build_board.py`, `route_board.py`, `check_board.py` (chọn bản qua `hardware/scripts/variant.py`), rồi `make_fab_1layer.py`. Sơ đồ được chép từ bản 2 lớp mỗi lần build, nên không có 2 bản sơ đồ lệch nhau.
- **Đồng chỉ ở mặt dưới (B.Cu).** Lớp F.Cu trong file KiCad **không phải đồng**: mỗi đoạn F.Cu là một **dây nối** (dây điện bọc nhựa) hàn ở mặt linh kiện. Mỗi đầu dây nối có lỗ riêng Ø0.8 (pad 1.8 mm), không chui chung lỗ với chân linh kiện (lỗ 0.8–1.0 không đủ chỗ cho 2 sợi).
  - KiCad luôn để pad THT trên `*.Cu` nên không bỏ được đồng F.Cu của pad. `route_board.py` xử lý trong file DSN gửi Freerouting: xóa hình pad ở F.Cu và thêm vùng cấm F.Cu quanh mỗi pad (cách 0.35 mm). Nhờ vậy dây nối không bao giờ chạm chân linh kiện.
  - Pad chỉ mở mặt nạ ở mặt dưới (bỏ F.Mask), nên lụa mặt trên không bị cắt quanh pad.
- **Luật đồng nới cho ăn mòn tại nhà:** tín hiệu 0.4 mm, nguồn 0.8 mm, khe 0.3 mm (Freerouting dùng 0.32 mm để có biên). Bản 2 lớp là 0.25 / 0.5 / 0.2 mm. Mép đồng ăn mòn tại nhà bị lẹm ~0.05–0.1 mm, nên 0.25 mm dễ đứt và 0.2 mm dễ chạm.
- **Pad THT nở to hơn:** mục tiêu viền đồng 0.6 mm quanh lỗ (lỗ 0.8 → pad 2.0 mm), nhưng vẫn giữ khe ≥ 0.6 mm giữa 2 pad khác net. Header 2.54 mm vì thế dừng ở ~1.94 mm. Mũi khoan tay hay lệch tâm, viền to thì đỡ bị khoan mất pad và hàn dễ hơn.
- **Phủ GND chỉ ở mặt dưới,** nối thẳng vào pad (không nan nhiệt: với khe 0.4 mm nan hay bị cụt thành đảo), bề rộng tối thiểu 0.5 mm. Đảo đồng không nối GND bị xóa, nên dưới module ESP32 có vùng trống. Không có via khâu (chỉ có 1 lớp đồng).
- **Đi dây 2 bước để ít dây nối (`route_board.py --1layer`):**
  - A. Cho F.Cu đắt tới mức Freerouting không dùng: đi hết những gì đi được ở mặt dưới (còn ~10 net).
  - B. Từ kết quả A, cho phép F.Cu với 5 mức chi phí (mặt trên / via), via càng đắt càng ít dây nối.
  - Thêm 1 ứng viên dự phòng: đi 1 bước, F.Cu chi phí 40, via 400, 4 luồng. Cách này luôn đi đủ nhưng nhiều dây nối hơn.
  - Mỗi ứng viên được dọn dây, phủ GND rồi chạy DRC bằng kicad-cli. Giữ ứng viên đạt DRC (0 lỗi, 0 chưa nối, không có dây mảnh hơn luật) mà ít lỗ dây nối nhất, rồi đến tổng dài dây nối ngắn nhất. Không có ứng viên nào đạt thì chạy lại tối đa 3 vòng; từ vòng 2 chạy 4 luồng để Freerouting ra kết quả khác.
  - Không chấm bằng số "unrouted" của Freerouting, vì nó đếm cả GND, mà GND thì vùng phủ sẽ nối.
  - Đã thử khóa dây bước A trước bước B: kết quả y hệt không khóa, nên bỏ.
- **Chỗ khó: bus LCD và J2.** Thứ tự chân LCD ở U1 ngược với J1 nên các dây bắt chéo nhau. J1/J2 sát mép phải, và khe giữa 2 pad header (0.6 mm) không đủ cho một đường 0.4 mm + 2 × 0.3 mm khe. Vì vậy chân giữa chỉ đi vào được từ bên trái. Ở lần chạy cuối, các ứng viên 2 bước đều thiếu 4–5 net LCD, nên ứng viên dự phòng được chọn.
- **Kết quả lần chạy cuối:**
  - DRC 0 vi phạm, 0 chưa nối, 0 lệch sơ đồ;
  - 299 đoạn dây, 28 lỗ dây nối, tức 13 dây nối (15 sợi, vì có 2 dây nối 3 lỗ);
  - dây nối dài nhất W11 (+3V3, ~41 mm thẳng) chạy dưới module ESP32 (module cắm trên header cái nên còn khe hở);
  - Freerouting không cho kết quả y hệt giữa các lần build, nên số dây nối có thể khác một chút nếu dựng lại.
- **Lỗ khoan:** 55 × 0.8 (27 chân linh kiện + 28 lỗ dây nối), 2 × 0.9, 56 × 1.0, 2 × 1.1, 8 × 1.2, 2 × 1.3; không mạ: 4 × 1.8 (chốt nút B3F), 4 × 3.2 (M3).
- **File làm mạch (`fab_1layer/`, từ `make_fab_1layer.py`):**
  - `*_dong_mat_duoi_1to1.pdf`: đồng mặt dưới + viền, đen trắng, A4 ngang, **không lật gương**. Ủi nhiệt úp mặt in xuống đồng, hình tự lật thành đúng chiều nhìn từ dưới. Tâm mỗi lỗ là một chấm nhỏ để mũi khoan tự định tâm.
  - `*_huong_dan_mat_tren.pdf`: mặt linh kiện (lụa + dây nối + nhãn W1…W13 ở lớp F.Fab), để cắm linh kiện và hàn dây nối.
  - `*_lua_mat_tren_in_nguoc.pdf`: lụa mặt trên đã lật, nếu muốn ủi cả chữ lên mặt trên.
  - `*_day_noi.csv`: mỗi dây nối có net, tọa độ các lỗ theo thứ tự dọc dây, chiều dài.
  - `*_gerber_1lop.zip`: Gerber B.Cu / B.Mask / F.Silkscreen / Edge.Cuts + khoan, nếu muốn nhờ xưởng làm mạch 1 mặt.
- **Tự kiểm trong `make_fab_1layer.py`:** mọi via đều thuộc một dây nối, mỗi dây nối có ≥ 2 lỗ, không có vùng phủ đồng ở mặt trên.

