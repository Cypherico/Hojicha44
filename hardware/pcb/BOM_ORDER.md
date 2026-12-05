# Parts order list

Quantities cover one 42-key v0.6.4 split. Use the [manufacturing guide](MANUFACTURING.md) to order the PCBs. Qualify the parts on one [first article](../spec/first-article.md) before buying a batch.

| Qty | Part | Qualification |
|---|---|---|
| 42 + spares | 1N4148W SOD-123 diodes, e.g. Diodes Inc. 1N4148W-7-F | Underside assembly |
| 2 | nice!nano v2 | One per half |
| 4 rows | 12-position machine-pin socket strips and mating pins | Fully seated module underside must sit 4.5–5.0 mm above the carrier. Check USB plug fit and clearance over the carrier SMT parts. |
| 2 | Elma E33-VT610-M01T encoders | Test tab fit, push travel, and clearance with the matching knobs. |
| 2 | Reference Ø16.8 × 9.2 mm knobs for the stock 6 mm D shafts | Ø6.15 × 7.6 mm blind bore, M3 set screw, 7.2 mm engagement. Qualify rotation, full press and pull-off. |
| 2 | Würth 450301014042 WS-SLTV slide switches | Finished lead and solder projection must stay within 3.25 mm below the PCB top. |
| 2 each | JST S3B-PH-K-S headers and PHR-3 housings | Add six SPH-002T-P0.5S contacts if making both pigtails. |
| 2 | Jauch LP502030JH+PCM+2 WIRES 50MM, 2464844 | Crimp red power to PH pin 1, black return to pin 2, and independent red sense to pin 3. Keep packs disconnected during simulated qualification. |
| 2 | Yageo MFR-25FBF52-1K | Pack-end 1 kΩ sense-wire current limiter. |
| 2 | Littelfuse 0467.250NRHF | Surface-mount series fuse. |
| 6 | Yageo RC0603FR-0710KL | Encoder phase and push loads. |
| 4 | Diodes Inc. DMP1045U-7 | Opposed battery protection FETs. |
| 4 each | DMN2004K-7 and RC0603FR-0710KL | Gate enable and sense pull-downs. |
| 2 each | RC0603FR-074K7L and C1608X7R1H223K080AA | Carrier protection gate return and capacitor. |
| 2 each | BQ24079RGTR, RC0402FR-077K68L | Rework each v2 controller. |
| 2 each | TMP390A2DRLR, DMN2004K-7, GRM188R71C104KA01D, RC0603FR-071K87L, RC0603FR-0718K7L, RC0603FR-0710KL, RC0603FR-07100KL | Build the pouch temperature harness per the [assembly record](../spec/remediation-v0.6.4.md). |
| 42 + spares | Kailh PG1350 Choc v1 switches | Choose the preferred switch feel. |
| 42 + spares | Kailh CPG135001S30 hotswap sockets | Order separately from the switches. [Kailh drawing](https://www.kailhswitch.com/Content/upload/pdf/202115927/CPG135001S30-data-sheet.pdf) |
| 42 + spares | KLP Lamé Normal Tilted, Choc stem and Choc size | Reference fit and renders. Qualify MBK PBT independently if substituted. |
| 2 optional | XKB PJ-320A jacks | Debug only. Distributor reference LCSC C2884926. |
| 1 optional | Straight-through TRRS cable with right-angle plugs | Verify both ends against the installed jacks and PCB reliefs. |
| 2 | 1.2 mm polycarbonate switch plates | One per half. Order from the matched DXFs in the [v0.6.4 print manifest](../case/print/v0.6.4/MANIFEST.txt). |
| 2 each | MJF PA12 tubs and covers | Order from the STEP files listed in the same manifest. |
| 16 of each thickness | 7 × 4 mm PORON pads | Target 3.0 mm bottom and 1.5 mm top, including adhesive. Qualify thickness and compression. |
| 16 of each size + spares | Axially magnetized N52 Ø4 × 2 mm and Ø4 × 0.5 mm discs | Tub and cover respectively. Qualify pull force with the selected adhesive. |

For hand assembly, also allow for polyimide insulation tape, solder, flux, and a nylon-compatible magnet adhesive. See the [BOM specification](../spec/bom.md) for part references and the [case specification](../spec/case.md) for the gasket and retention dimensions.
