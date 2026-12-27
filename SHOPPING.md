# Shopping list: true random number board v1.3

For **one** board, with a few cheap spares. Three shops, plus a board factory. Prices are in Canadian dollars before tax and delivery, looked up on 2026-12-27.

**DigiKey's prices and stock come from search-engine copies of its pages**, because its site blocks automatic visitors, so they may be out of date.
The other shops' pages were read directly.

## 1. Canada Robotix (Ontario)

| Part | Qty | Link | Price |
|---|---|---|---|
| Two-line screen, 16 x 2, 5 V, white on blue | 1 | [SKU 1297](https://www.canadarobotix.com/products/1297) | $8.99, over 50 in stock |
| Battery, 3.7 V 800 mAh LiPo, protected, JST PH plug, 48 x 30 x 5 mm | 1 | [SKU 1191](https://www.canadarobotix.com/products/1191) | $7.99, over 50 in stock |

This screen's drawing matches the board: 80 x 36 mm, holes 75 x 31 mm apart, pin 1 on the correct side, 15 = LED+, 16 = LED-.
The shop suggests a 330 or 470 resistor for its light. The board has 100 (R31), which should be brighter. To follow the shop's advice, fit one of
your spare 470s there instead: dimmer, but the battery lasts longer.

## 2. RobotShop Canada

| Part | Qty | Link | Price |
|---|---|---|---|
| 5 V step-up module, Pololu U1V11F5 | 1 | [RB-Pol-941](https://ca.robotshop.com/products/pololu-5v-step-up-voltage-regulator-u1v11f5) | $11.36, in stock |

A generic 0.9-5 V to 5 V module with bare pins in the order Vi, GND, Vo should also work, but the board then can't switch itself off when idle.

## 3. DigiKey Canada

| Part | Qty | Link | Each |
|---|---|---|---|
| Controller: Seeed XIAO nRF52840, with loose pin headers | 1 | [102010448](https://www.digikey.ca/en/products/detail/seeed-technology-co-ltd/102010448/16652893) | $15.99 |
| 5 V to 12 V converter, RECOM | 1 | [RO-0512S](https://www.digikey.ca/en/products/detail/recom-power/RO-0512S/2256401) | $11.15 |
| Op-amp chip | 1 | [MCP6022-I/P](https://www.digikey.ca/en/products/detail/microchip-technology/MCP6022-I-P/417828) | $2.89 |
| 8-pin chip socket | 1 | [A 08-LC-TT](https://www.digikey.ca/en/products/detail/assmann-wsw-components/A-08-LC-TT/821740) | $0.24 |
| Screen chip | 1 | [SN74AHCT595N](https://www.digikey.ca/en/products/detail/texas-instruments/SN74AHCT595N/1567311) | $1.39 |
| Noise transistors (4 are spares to try) | 6 | [2N3904BU](https://www.digikey.ca/en/products/detail/on-semiconductor/2N3904BU/1413) | check |
| Trimmer screws, 5k, top adjust | 3 | [3296W-1-502LF](https://www.digikey.ca/en/products/detail/bourns-inc/3296W-1-502LF/1088058) | check |
| Schottky diodes | 3 | [1N5817-T](https://www.digikey.ca/en/products/detail/diodes-incorporated/1N5817-T/22052) | check |
| Resettable fuse, 0.5 A | 1 | [MF-RHT050-0](https://www.digikey.ca/en/products/detail/bourns-inc/MF-RHT050-0/6229412) | $1.19 |
| Green 3 mm light | 1 | [LTL-4231](https://www.digikey.ca/en/products/detail/lite-on-inc/LTL-4231/160-1712-ND/670004) | check |
| 4.7 uF 50 V capacitor | 6 | [50YXM4R7MEFR5X11](https://www.digikey.ca/en/products/detail/rubycon/50YXM4R7MEFR5X11/21739058) | check |
| 47 uF 35 V capacitor | 3 | [ECA-1VM470I](https://www.digikey.ca/en/products/detail/panasonic-electronic-components/ECA-1VM470I/268502) | check |
| 100 nF capacitor, 2.5 mm legs | 3 | [K104K15X7RF5TL2](https://www.digikey.ca/en/products/detail/vishay-beyschlag-draloric-bc-components/K104K15X7RF5TL2/286538) | $0.42 |
| 10 nF capacitor, 2.5 mm legs | 2 | [K103K15X7RH5TL2](https://www.digikey.ca/en/products/detail/vishay-beyschlag-draloric-bc-components/K103K15X7RH5TL2/286565) | check |
| 10 nF capacitor, 5 mm legs | 2 | [FG28C0G1H103JNT06](https://www.digikey.ca/en/products/detail/tdk-corporation/FG28C0G1H103JNT06/5803088) | check |
| Resistor 47 | 2 | [CF14JT47R0](https://www.digikey.ca/en/products/detail/stackpole-electronics-inc/CF14JT47R0/1741438) | check |
| Resistor 100 | 2 | [CF14JT100R](https://www.digikey.ca/en/products/detail/stackpole-electronics-inc/CF14JT100R/1830327) | check |
| Resistor 470 | 6 | [CF14JT470R](https://www.digikey.ca/en/products/detail/stackpole-electronics-inc/CF14JT470R/1830342) | check |
| Resistor 1k | 4 | [CF14JT1K00](https://www.digikey.ca/en/products/detail/stackpole-electronics-inc/CF14JT1K00/1741314) | check |
| Resistor 4.7k | 2 | [CF14JT4K70](https://www.digikey.ca/en/products/detail/stackpole-electronics-inc/CF14JT4K70/1830366) | check |
| Resistor 10k | 10 | [CF14JT10K0](https://www.digikey.ca/en/products/detail/stackpole-electronics-inc/CF14JT10K0/1830374) | $0.16 |
| Resistor 22k | 2 | [CF14JT22K0](https://www.digikey.ca/en/products/detail/stackpole-electronics-inc/CF14JT22K0/1830383) | check |
| Resistor 100k | 7 | [CF14JT100K](https://www.digikey.ca/en/products/detail/stackpole-electronics-inc/CF14JT100K/1830399) | check |
| Battery socket, JST PH | 1 | [B2B-PH-K-S](https://www.digikey.ca/en/products/detail/jst-sales-america-inc/B2B-PH-K-S/926611) | $0.17 |
| On/off slide switch | 1 | [EG1218](https://www.digikey.ca/en/products/detail/e-switch/EG1218/101726) | $1.25 |
| ROLL button, 12 mm | 1 | [B3F-4055](https://www.digikey.ca/en/products/detail/omron-electronics-inc-emc-div/B3F-4055/31799) | $0.56 |
| Cap for it, 12 mm square (optional; pick a colour from the B32-13xx ones) | 1 | [B32-13xx](https://www.digikey.ca/en/products/base-product/omron-electronics-inc-emc-div/39/B32/511222) | check |
| Small buttons, 6 mm, 9.5 mm tall | 3 | [TL1105BF160Q](https://www.digikey.ca/en/products/detail/e-switch/TL1105BF160Q/1358) | check |
| 7-pin sockets for the XIAO | 2 | [PPPC071LFBN-RC](https://www.digikey.ca/en/products/result?keywords=PPPC071LFBN-RC) | $0.82 |
| 16-pin socket for the screen | 1 | [PPTC161LFBN-RC](https://www.digikey.ca/en/products/detail/sullins-connector-solutions/PPTC161LFBN-RC/810154) | $1.39 |
| 16-pin strip of pins for the screen | 1 | [PRPC016SAAN-RC](https://www.digikey.ca/en/products/result?keywords=PRPC016SAAN-RC) | $0.42 |
| Screen posts, M2.5, 11 mm | 2 | [971110155](https://www.digikey.ca/en/products/detail/w%C3%BCrth-elektronik/971110155/9488763) | $1.46 |

"check" = no Canadian price found. They're nearly all small parts under a dollar; the trimmers are likely about $3 each.

- **The converter** can also be a Murata NME0512SC: same pins, same size. Any other make must have its pins in the order −Vin, +Vin, −Vout, +Vout.
- **The fuse** had only 17 listed. The same fuse on tape is [MF-RHT050-2](https://www.digikey.ca/en/products/detail/bourns-inc/MF-RHT050-2/6229417).
- **The transistors'** legs are close together: gently spread them to fit the board's holes.
- **Resistors:** PiShop's [500-piece kit](https://www.pishop.ca/product/resistor-kit-14w-500-total/) ($14.95) has every value the board uses, if you'd like a stock of them.

## 4. The bare board

Upload `trng-gerbers.zip` to a board factory. Choose 2 layers, 100 x 100 mm, 1.6 mm thick, and leave the rest as it is.

- [PCBWay](https://www.pcbway.com/): advertises 10 boards from US$5, plus delivery.
- [JLCPCB](https://jlcpcb.com/): advertises 5 boards from US$2, plus delivery.

## 5. Things you may already have

- For the printed case: 4 M3 heat-set inserts (4.1 mm hole, up to 6 mm long) and 4 M3 x 10 screws. Its ROLL key replaces the 12 mm cap.
- 2 small M2.5 screws (5 or 6 mm) and 2 M2.5 nuts, for the screen's posts. The screen's holes are 2.7 mm, so M3 won't fit.
- Thin foam tape for the battery, a few cm of thin red and black wire, solder, a multimeter.
- A USB-C cable that carries data, and a phone charger.
- 4 stick-on feet for the case. With no case, use M3 spacers in the corners, so the legs underneath don't touch the table.

## Before you order the board

Buy the screen and battery first and lay them on the full-size paper print, `trng-paper-print.pdf` (print it at 100%). There's about 11 mm under the screen; its back takes about
3 mm and the battery 5 mm.
