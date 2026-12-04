# Parts order list

Quantities cover one 42-key v0.6.0 split. Use the [manufacturing guide](MANUFACTURING.md) to order the PCBs. Qualify the parts on one [first article](../spec/first-article.md) before buying a batch.

| Qty | Part | Qualification |
|---|---|---|
| 42 + spares | 1N4148W SOD-123 diodes, e.g. Diodes Inc. 1N4148W-7-F | Underside assembly |
| 2 | nice!nano v2 | One per half |
| 4 rows | 12-position machine-pin socket strips and mating pins | Fully seated module underside must sit 4.5–5.0 mm above the carrier. Check the insulated cell and actual USB plug with the selected pair. |
| 2 | Alps EC11E15244G1 encoders | Test tab fit, push travel, and clearance with the matching knobs. |
| 2 | Knobs matched to the encoder shaft | Check full rotation and press clearance. The low render knob assumes a shorter shaft. |
| 2 | Würth 450301014042 WS-SLTV slide switches | Finished lead and solder projection must stay within 3.25 mm below the PCB top. |
| 2 each | JST S2B-PH-K-S headers and PHR-2 housings | Add four SPH-002T-P0.5S contacts if making both pigtails. |
| 2 | Protected 301230 LiPo cells with JST-PH pigtails | Obtain the exact pack dimensions and charge rating. Check polarity before connecting. |
| 2 | Series PPTCs | Select and qualify the part in the insulated pack-positive harness. |
| 42 + spares | Kailh PG1350 Choc v1 switches | Choose the preferred switch feel. |
| 42 + spares | Kailh CPG135001S30 hotswap sockets | Order separately from the switches. [Kailh drawing](https://www.kailhswitch.com/Content/upload/pdf/202115927/CPG135001S30-data-sheet.pdf) |
| 42 + spares | Choc v1 keycaps, e.g. MBK PBT | Verify the stem and keycap envelope. |
| 2 optional | XKB PJ-320A jacks | Debug only. Distributor reference LCSC C2884926. |
| 1 optional | Straight-through TRRS cable with right-angle plugs | Verify both ends against the installed jacks and PCB reliefs. |
| 2 | 1.2 mm polycarbonate switch plates | One per half. Order from the matched DXFs in the [v0.6.0 print manifest](../case/print/v0.6.0/MANIFEST.txt). |
| 2 each | MJF PA12 tubs and covers | Order from the STEP files listed in the same manifest. |
| 16 of each thickness | 7 × 4 mm PORON pads | Target 3.0 mm bottom and 1.5 mm top, including adhesive. Qualify thickness and compression. |
| 16 of each size + spares | Axially magnetized N52 Ø4 × 2 mm and Ø4 × 0.5 mm discs | Tub and cover respectively. Qualify pull force with the selected adhesive. |

For hand assembly, also allow for polyimide insulation tape, solder, flux, and a nylon-compatible magnet adhesive. See the [BOM specification](../spec/bom.md) for part references and the [case specification](../spec/case.md) for the gasket and retention dimensions.
