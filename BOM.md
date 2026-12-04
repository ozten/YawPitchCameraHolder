# Bill of materials

All parts were bought from RobotShop. Total: **$106.27** before shipping and tax.

| Part | Qty | Each | Total | Used for |
|---|---|---|---|---|
| KPower Digital Metal Gear Dual Axis RC Servo (RDM090) | 1 | $27.00 | $27.00 | Yaw servo, in the base |
| KPower Digital Metal Gear RC Servo (DM08YY) | 1 | $12.90 | $12.90 | Pitch servo, in the upright |
| KPower 26g Analog Plastic Gear RC Servo (P0260) | 2 | $10.31 | $20.62 | Spares to experiment with; not in the mount |
| Seeedstudio XIAO ESP32C3 - Tiny MCU w/ Wi-Fi & BLE | 1 | $5.39 | $5.39 | Controller |
| Lynxmotion SES-V2 100-240VAC to 12VDC 6A Power Supply w/ XT60 Connector (adapter model BX-1206000) | 1 | $25.23 | $25.23 | Bench power |
| DC-DC Buck Boost Converter Module (5A) | 1 | $10.48 | $10.48 | 12 V down to the servo rail |
| XT60 Connector Female | 1 | $1.04 | $1.04 | Power wiring |
| XT60 Connector Male | 1 | $1.03 | $1.03 | Power wiring |
| Tamiya Mini Power Switch (2pk) | 1 | $2.58 | $2.58 | Power switch |

Not on the RobotShop order:

| Part | Qty | Used for |
|---|---|---|
| Adafruit Perma-Proto half-size breadboard PCB | 1 | Carries the XIAO and the servo power rails (see `electronics/WIRING.md`) |
| M3 x 16 socket head cap screw | 3 | 2 clamp the base halves; 1 is the V3 outboard pivot (see `cad/VERSIONS.md`) |
| M3 hex nut | 2 | Captive in the base seam bosses |

Suggested additions from the wiring review (details in `electronics/WIRING.md`): generic solderable
breadboard PCBs, two 1x7 female socket strips, two 1x3 male pin headers, two 30 cm servo extension
leads, a 2-pin 5.08 mm screw terminal, an inline mini blade fuse holder with 3 A fuses, a panel-mount
XT60 socket, 1000 µF 16 V electrolytic, 10 µF ceramic, two 10 kΩ and two 220 Ω resistors, M3 standoffs.

## Servo specs

From the RobotShop product pages and the RDM090 spec sheet, read 2026-12-03. Blank cells are not published there.

| Servo | Torque | Speed | Voltage | Travel | Gears |
|---|---|---|---|---|---|
| RDM090 (yaw) | 10.6 kg·cm @ 6.0 V, 11.8 kg·cm @ 7.4 V | 0.23 s / 60° @ 6.0 V, 0.21 s / 60° @ 7.4 V | 4.8 - 6 V on the spec sheet, 6.0 - 7.4 V on the product page | 180°, 500-2500 µs pulse | Metal, 2 ball bearings, 25T spline, 55 g |
| DM08YY (pitch) | 3.4 kg·cm @ 5.0 V, 4.0 kg·cm @ 8.4 V | 0.13 s / 60° @ 5.0 V | | | Metal, top ball bearing |
| P0260 (spare) | 3.5 kg·cm @ 4.8 V, 3.8 kg·cm @ 6.0 V | 0.13 s / 60° @ 4.8 V | | | POM plastic, dual ball bearing |

Open items:

- **RDM090 voltage is stated two ways.** Its spec sheet says "Operation Voltage: 4.8 - 6 V" yet rates
  torque and speed at 7.4 V, and the product page says 6.0 - 7.4 V. 6 V satisfies both.
- **Servo rail voltage.** The P0260 is only rated up to 6.0 V here, so keep the rail at 6 V whenever
  one is plugged in (see `HARDWARE.md`).
- The DM08YY body is 24 x 11.78 x 20.5 mm and the RDM090 body 40 x 20 x 37.5 mm (other RobotShop
  regional listings; these are what the printed parts are sized for).

Sources:
[RDM090](https://www.robotshop.com/products/kpower-digital-metal-gear-dual-axis-rc-servo-rdm090),
[DM08YY](https://www.robotshop.com/products/kpower-digital-metal-gear-rc-servo-dm08yy),
[P0260](https://www.robotshop.com/products/kpower-26g-analog-plastic-gear-rc-servo-p0260).
