# Bảng net → chân ESP32 DevKit 38 chân (U1)

Sinh tự động bởi `pcb/skidl/check_schematic.py` từ netlist SKiDL. Số chân theo ảnh của người bán: hàng trái 1→19 và hàng phải 38→20, đọc từ đầu anten xuống (nhìn mặt linh kiện). Hai hàng cách nhau 25.4 mm.

| Chân | Hàng | Silkscreen | GPIO | Net | Chức năng | Nối tới |
|---|---|---|---|---|---|---|
| 1 | trái | 3V3 |  | +3V3 | Nguồn 3.3 V (ổn áp DevKit) | J1-2, J1-8, J4-2 (VCC), R6, R7 |
| 2 | trái | EN |  | NC | — để trống (no-connect) |  |
| 3 | trái | VP | 36 | NC | — để trống (no-connect) |  |
| 4 | trái | VN | 39 | NC | — để trống (no-connect) |  |
| 5 | trái | IO34 | 34 | NC | — để trống (no-connect) |  |
| 6 | trái | IO35 | 35 | NC | — để trống (no-connect) |  |
| 7 | trái | IO32 | 32 | BTN_ON | Nút ON, pull-up trong | SW1 |
| 8 | trái | IO33 | 33 | BTN_OFF | Nút OFF, pull-up trong | SW2 |
| 9 | trái | IO25 | 25 | BUZ_PWM | Buzzer PWM | R2 1k -> Q1 S8050 |
| 10 | trái | IO26 | 26 | RELAY_IN | Relay, kích mức thấp (R7 10k kéo lên 3V3) | J4-3 IN |
| 11 | trái | IO27 | 27 | NC | — để trống (no-connect) |  |
| 12 | trái | IO14 | 14 | NC | — để trống (no-connect) |  |
| 13 | trái | IO12 | 12 | NC | — để trống (no-connect) |  |
| 14 | trái | GND |  | GND | Mass |  |
| 15 | trái | IO13 | 13 | NC | — để trống (no-connect) |  |
| 16 | trái | SD2 | 9 | NC | — để trống: nối flash trong module, KHÔNG dùng |  |
| 17 | trái | SD3 | 10 | NC | — để trống: nối flash trong module, KHÔNG dùng |  |
| 18 | trái | CMD | 11 | NC | — để trống: nối flash trong module, KHÔNG dùng |  |
| 19 | trái | 5V |  | +5V | Nguồn 5 V | J2-1, J4-1 (JD-VCC), BZ1, D3 |
| 38 | phải | GND |  | GND | Mass |  |
| 37 | phải | IO23 | 23 | LCD_MOSI | SPI(2) MOSI | J1-4 SDA |
| 36 | phải | IO22 | 22 | LCD_RST | LCD RST | J1-5 RST |
| 35 | phải | TX0 | 1 | NC | — để trống (no-connect) |  |
| 34 | phải | RX0 | 3 | NC | — để trống (no-connect) |  |
| 33 | phải | IO21 | 21 | LCD_DC | LCD DC | J1-6 DC |
| 32 | phải | GND |  | GND | Mass |  |
| 31 | phải | IO19 | 19 | NC | — để trống: MISO của SPI(2), code chiếm |  |
| 30 | phải | IO18 | 18 | LCD_SCK | SPI(2) SCK | J1-3 SCL |
| 29 | phải | IO5 | 5 | LCD_CS | LCD CS (R6 10k kéo lên 3V3) | J1-7 DS |
| 28 | phải | TX2 | 17 | UART2_TX | UART2 TX -> PZEM RX | J2-3 |
| 27 | phải | RX2 | 16 | UART2_RX | UART2 RX <- PZEM TX (chia áp 1k/2k) | R4/R5 <- J2-2 |
| 26 | phải | IO4 | 4 | NC | — để trống (no-connect) |  |
| 25 | phải | IO0 | 0 | NC | — để trống: chân strapping (nút BOOT) |  |
| 24 | phải | IO2 | 2 | LED_STAT | LED trạng thái | R1 330 -> D1 |
| 23 | phải | IO15 | 15 | NC | — để trống (no-connect) |  |
| 22 | phải | SD1 | 8 | NC | — để trống: nối flash trong module, KHÔNG dùng |  |
| 21 | phải | SD0 | 7 | NC | — để trống: nối flash trong module, KHÔNG dùng |  |
| 20 | phải | CLK | 6 | NC | — để trống: nối flash trong module, KHÔNG dùng |  |

## Theo net

| Net | GPIO | Chân U1 |
|---|---|---|
| BTN_ON | 32 | 7 (IO32) |
| BTN_OFF | 33 | 8 (IO33) |
| BUZ_PWM | 25 | 9 (IO25) |
| RELAY_IN | 26 | 10 (IO26) |
| LCD_MOSI | 23 | 37 (IO23) |
| LCD_RST | 22 | 36 (IO22) |
| LCD_DC | 21 | 33 (IO21) |
| LCD_SCK | 18 | 30 (IO18) |
| LCD_CS | 5 | 29 (IO5) |
| UART2_TX | 17 | 28 (TX2) |
| UART2_RX | 16 | 27 (RX2) |
| LED_STAT | 2 | 24 (IO2) |
