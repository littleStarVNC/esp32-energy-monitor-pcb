# Bảng net → chân ESP32 DevKit 30 chân (U1)

Sinh tự động bởi `pcb/skidl/check_schematic.py` từ netlist SKiDL. Số chân: 1–15 hàng trái, 16–30 hàng phải, tính từ đầu anten xuống (nhìn mặt linh kiện).

| Chân | Hàng | Silkscreen | GPIO | Net | Chức năng | Nối tới |
|---|---|---|---|---|---|---|
| 1 | trái | EN |  | NC | — để trống (no-connect) |  |
| 2 | trái | VP | 36 | NC | — để trống (no-connect) |  |
| 3 | trái | VN | 39 | NC | — để trống (no-connect) |  |
| 4 | trái | D34 | 34 | NC | — để trống (no-connect) |  |
| 5 | trái | D35 | 35 | NC | — để trống (no-connect) |  |
| 6 | trái | D32 | 32 | BTN_ON | Nút ON, pull-up trong | SW1 |
| 7 | trái | D33 | 33 | BTN_OFF | Nút OFF, pull-up trong | SW2 |
| 8 | trái | D25 | 25 | BUZ_PWM | Buzzer PWM | R2 1k -> Q1 S8050 |
| 9 | trái | D26 | 26 | RELAY_IN | Relay, kích mức thấp (R7 10k kéo lên 3V3) | J4-2 IN |
| 10 | trái | D27 | 27 | NC | — để trống (no-connect) |  |
| 11 | trái | D14 | 14 | NC | — để trống (no-connect) |  |
| 12 | trái | D12 | 12 | NC | — để trống (no-connect) |  |
| 13 | trái | D13 | 13 | NC | — để trống (no-connect) |  |
| 14 | trái | GND |  | GND | Mass |  |
| 15 | trái | VIN |  | +5V | Nguồn 5 V | J2-1, J4-1, BZ1, D3 |
| 16 | phải | D23 | 23 | LCD_MOSI | SPI(2) MOSI | J1-4 SDA |
| 17 | phải | D22 | 22 | LCD_RST | LCD RST | J1-5 RST |
| 18 | phải | TX0 | 1 | NC | — để trống (no-connect) |  |
| 19 | phải | RX0 | 3 | NC | — để trống (no-connect) |  |
| 20 | phải | D21 | 21 | LCD_DC | LCD DC | J1-6 DC |
| 21 | phải | D19 | 19 | NC | — để trống: MISO của SPI(2), code chiếm |  |
| 22 | phải | D18 | 18 | LCD_SCK | SPI(2) SCK | J1-3 SCL |
| 23 | phải | D5 | 5 | LCD_CS | LCD CS (R6 10k kéo lên 3V3) | J1-7 DS |
| 24 | phải | TX2 | 17 | UART2_TX | UART2 TX -> PZEM RX | J2-3 |
| 25 | phải | RX2 | 16 | UART2_RX | UART2 RX <- PZEM TX (chia áp 1k/2k) | R4/R5 <- J2-2 |
| 26 | phải | D4 | 4 | NC | — để trống (no-connect) |  |
| 27 | phải | D2 | 2 | LED_STAT | LED trạng thái | R1 330 -> D1 |
| 28 | phải | D15 | 15 | NC | — để trống (no-connect) |  |
| 29 | phải | GND |  | GND | Mass |  |
| 30 | phải | 3V3 |  | +3V3 | Nguồn 3.3 V (ổn áp DevKit) | J1-2, J1-8, R6, R7 |

## Theo net

| Net | GPIO | Chân U1 |
|---|---|---|
| BTN_ON | 32 | 6 (D32) |
| BTN_OFF | 33 | 7 (D33) |
| BUZ_PWM | 25 | 8 (D25) |
| RELAY_IN | 26 | 9 (D26) |
| LCD_MOSI | 23 | 16 (D23) |
| LCD_RST | 22 | 17 (D22) |
| LCD_DC | 21 | 20 (D21) |
| LCD_SCK | 18 | 22 (D18) |
| LCD_CS | 5 | 23 (D5) |
| UART2_TX | 17 | 24 (TX2) |
| UART2_RX | 16 | 25 (RX2) |
| LED_STAT | 2 | 27 (D2) |
