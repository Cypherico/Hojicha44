# Parts order list

Quantities cover one 42-key v0.6.6 split. Use the [manufacturing guide](MANUFACTURING.md) for the engineering files and scope of the fabrication hold.

| Qty | Part | Qualification |
|---|---|---|
| 42 + spares | 1N4148W SOD-123 diodes, e.g. Diodes Inc. 1N4148W-7-F | Underside assembly |
| 2 | nice!nano v2 | One per half |
| 4 rows | 12-position machine-pin socket strips and mating pins | Fully seated module underside must sit 4.5–5.0 mm above the carrier. Check USB plug fit and clearance over the carrier SMT parts. |
| 2 | Elma E33-VT6C2-M45T encoders | Test tab fit, push travel, and clearance with the matching knobs. |
| 2 | Generated Ø16.8 × 7.4 mm knobs and M2 × 4 screws | 4.65 mm square recess, 5.15 mm depth and 5 mm nominal shaft engagement. Qualify rotation, full press and pull-off. |
| 2 | Würth 450301014042 WS-SLTV slide switches | Finished lead and solder projection must stay within 3.25 mm below the PCB top. |
| 2 each | JST S3B-PH-K-S headers and PHR-3 housings | Add six SPH-002T-P0.5S contacts if making both pigtails. |
| 2 | Jauch LP502030JH+PCM+2 WIRES 50MM, 2464844 | Crimp red power to PH pin 1, black return to pin 2, and independent red sense to pin 3. Keep packs disconnected during simulated qualification. |
| 2 | Yageo MFR-25FBF52-1K | Pack-end 1 kΩ sense-wire current limiter. |
| 2 | Littelfuse 1206L020/30YR | Surface-mount PPTC. |
| 4 | Diodes Inc. DMP1045U-7 | Opposed battery protection FETs. |
| 4 each | DMN2004K-7 and RC0603FR-07100KL | Gate enable and sense pull-downs. |
| 2 each | RC0603FR-0747KL and C1608C0G1H102J080AA | Carrier protection gate return and capacitor. |
| 2 each | BQ24079RGTR, RC0402FR-077K68L | Rework each v2 controller. |
| 2 each | TMP390A2DRLR, DMN2004K-7, GRM188R71C104KA01D, RC0603FR-071K87L, RC0603FR-0718K7L, RC0603FR-0710KL, RC0603FR-07100KL | Build the pouch temperature harness per the [assembly guide](../spec/assembly.md). |
| 42 + spares | Kailh PG1350 Choc v1 switches | Choose the preferred switch feel. |
| 42 + spares | Kailh CPG135001S30 hotswap sockets | Order separately from the switches. [Kailh drawing](https://www.kailhswitch.com/Content/upload/pdf/202115927/CPG135001S30-data-sheet.pdf) |
| 42 + spares | KLP Lamé Normal Tilted, Choc stem and Choc size | Reference fit and renders. Qualify MBK PBT independently if substituted. |
| 2 optional | XKB PJ-320A jacks | Debug only. Distributor reference LCSC C2884926. |
| 1 optional | Straight-through TRRS cable with right-angle plugs | Verify both ends against the installed jacks and PCB reliefs. |
| 2 | 1.2 mm polycarbonate switch plates | One per half. Order from the matched DXFs in the [v0.6.6 print manifest](../case/print/v0.6.6/MANIFEST.txt). |
| 2 each | MJF PA12 tubs and covers | Order from the STEP files listed in the same manifest. |
| 16 of each thickness | 7 × 4 mm PORON pads | Target 3.0 mm bottom and 1.5 mm top, including adhesive. Qualify thickness and compression. |
| 16 of each size + spares | Axially magnetized N52 Ø4 × 2 mm and Ø4 × 0.5 mm discs | Tub and cover respectively. Qualify pull force with the selected adhesive. |

For hand assembly, also allow for polyimide insulation tape, solder, flux, and a nylon-compatible magnet adhesive. See the [electrical specifications](../spec/electronics.yaml) for part references and the [case specification](../spec/case.md) for the gasket and retention dimensions.

## Approximate cost for both halves

USD planning allowances, excluding shipping, tax and qualification fixtures.
The prototype column assumes two PCB designs with typical small-order
minimums. Small batch assumes approximately 25 pairs and amortised setup.
Get part-specific PCBA and MJF quotes before setting a purchase budget.

| Cost item | Prototype | Small batch per pair |
| --- | ---: | ---: |
| Four-layer ENIG carrier PCBs | $35–65 | $12–24 |
| Two controllers | $50 | $44–50 |
| Carrier parts and charger/sensor rework parts | $10–20 | $6–12 |
| Two protected packs | $20–35 | $14–25 |
| Elma encoders, screws and knobs | $24–45 | $19–33 |
| Choc switches and sockets | $32–55 | $26–43 |
| Choc keycaps | $20–50 | $16–38 |
| Two polycarbonate plates | $14–30 | $8–19 |
| MJF tubs/covers and retention parts | $55–110 | $40–80 |
| Headers, connectors and wiring | $8–17 | $6–12 |
| SMT and manual rework allowance | $40–95 | $18–43 |
| **Total** | **$308–572** | **$209–379** |

The module benchmark is $25 each. The GlobTek sample listing showed $9.97
each in the US and ground shipping constraints. LiPol and the enclosure
require quotes. Module pricing, distributor stock and factory assembly
availability can change. [nice!nano price](https://typeractive.xyz/products/nice-nano)
· [GlobTek listing](https://www.digikey.com/en/products/detail/globtek-inc/BL0105F2635161S1PCAT/10187616)
· [Elma listing](https://au.element14.com/elma/e33-vt6c2-m45t/rotary-encoder-mechanical-incremental/dp/3935226)
· [JLC3DP MJF](https://jlc3dp.com/)
