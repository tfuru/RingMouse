# LSM6DS3TR-C レジスタ仕様キャッシュ（2026-12-14 抽出・2026-12-14 アドレス形式確定）

出典: DocID030071 Rev 3（https://www.st.com/resource/en/datasheet/lsm6ds3tr-c.pdf）
I2C アドレス: **7bit 0x6A**（SDO→LOW。8bit 表記では书込 0xD4 / 読出 0xD5。SDO→HIGH なら 7bit 0x6B）。
根拠: データシート Section 6.3.1 p39-40（SAD = 110101xb、LSb = SA0）。Arduino Wire（7bit 指定）には **0x6A** をそのまま渡す。

## 1. WHO_AM_I
- 番地: 0x0F（read-only）
- 期待値: 0x6A

## 2. 制御レジスタ
| レジスタ | 番地 | ビット |
|---|---|---|
| CTRL1_XL | 0x10 | [7:4] ODR_XL / [3:2] FS_XL / [1] LPF1_BW_SEL / [0] BW0_XL |
| CTRL2_G  | 0x11 | [7:4] ODR_G / [3:2] FS_G / [1] FS_125 / [0] 0（要0） |
| CTRL3_C  | 0x12 | [7] BOOT / [6] **BDU** / [5] H_LACTIVE / [4] PP_OD / [3] SIM / [2] IF_INC / [1] BLE / [0] SW_RESET |
| CTRL5_C  | 0x13 | （XG 等の拡張、本実装では未使用） |

- **IF_INC**（0x12 bit2）: デフォルト 1。アドレス自動インクリメント有効（バースト読み出しに必要）
- **BLE**（0x12 bit1）: 0 = LSB が下位アドレス（LE 読み出し）。デフォルト 0
- **BDU**（0x12 bit6）: 1 = MSB/LSB 両方読出しまでの出力レジスタ更新抑止（バースト読み一貫性）

## 3. ODR コード（加速度・角速度共通）
| コード | ODR | モード |
|---|---|---|
| 0010b | 26 Hz | Low-power / High-performance |
| 0011b | 52 Hz | Low-power / High-performance |
| 0100b | 104 Hz | Normal / High-performance |

※ 厳密には 26/52/104 Hz。仕様書では 25/50/100 Hz として表記（実効周波数の近似）。

## 4. フルスケール設定
- 加速度 ±4g: `CTRL1_XL.FS_XL[3:2] = 10b`
- 角速度 ±500dps: `CTRL2_G.FS_G[3:2] = 01b` かつ `FS_125(bit1) = 0`

## 5. 感度定数（typ）
| センサ | FS | 感度 |
|---|---|---|
| 加速度 | ±2g | 0.061 mg/LSB |
| 加速度 | ±4g | 0.122 mg/LSB |
| 加速度 | ±8g | 0.244 mg/LSB |
| 加速度 | ±16g | 0.488 mg/LSB |
| 角速度 | ±125dps | 4.375 mdps/LSB |
| 角速度 | ±250dps | 8.75 mdps/LSB |
| 角速度 | ±500dps | 17.5 mdps/LSB |
| 角速度 | ±1000dps | 35 mdps/LSB |
| 角速度 | ±2000dps | 70 mdps/LSB |

本実装（±4g / ±500dps）:
- 加速度: raw × 0.122 mg/LSB → **mg = raw × 122 / 1000**（整数演算: `mg = (raw * 61 + 500) / 1000`? → 精度検討要。仕様書は mg 単位なので raw×0.122 を四捨五入で整数化: `(raw*122 + 500) / 1000`）
- 角速度: raw × 17.5 mdps/LSB → 仕様書は 0.1 dps 単位 = 100 mdps/LSB... **不对**: 0.1dps = 100 mdps → `val_0.1dps = raw × 17.5 / 100 = raw × 0.175` → 整数化 `(raw*7 + 20) / 40`（17.5/100 = 7/40）

## 6. 出力データレジスタ（16bit 2の補数、LSB が下位アドレス）
| 軸 | 角速度 L/H | 加速度 L/H |
|---|---|---|
| X | 0x22 / 0x23 | 0x28 / 0x29 |
| Y | 0x24 / 0x25 | 0x2A / 0x2B |
| Z | 0x26 / 0x27 | 0x2C / 0x2D |

バースト読み出し（IF_INC=1）:
- 角速度: 0x22..0x27（6B: X_L,X_H,Y_L,Y_H,Z_L,Z_H）
- 加速度: 0x28..0x2D（6B）
- 一括: 0x22..0x2D（12B、角速度→加速度の順）

## 7. 初期化シーケンス（推定・要検証）
1. 電源 ON（IMU_PWR HIGH）→ 10ms 以上待つ
2. SW_RESET（0x12 bit0=1、自動クリア）→ 待つ
3. WHO_AM_I（0x0F）== 0x6A 検証
4. CTRL3_C = BDU|IF_INC = 0x44（BDU=1, IF_INC=1、他はデフォルト）
5. CTRL1_XL = (ODR<<4) | (FS_XL<<2) | BW0（52Hz=3, ±4g=0x10<<... → 0x38|BW0）
6. CTRL2_G = (ODR<<4) | (FS_G<<2) = 0x34
7. 測定開始（ODR 間隔でバースト読み出し）