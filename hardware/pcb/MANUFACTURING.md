# Manufacturing order guide

Use the 42-key v0.6.0 [parts list](BOM_ORDER.md) with the matched [PCB release](releases/v0.6.0/) and [plate and case set](../case/print/v0.6.0/MANIFEST.txt). Order coupons and one engineering-sample pair first. Complete
the [first-article checklist](../spec/first-article.md) before ordering the pilot
batch. The [v0.5.4 PCB export](releases/v0.5.4/) belongs to the previous 44-key
revision.

## PCB fabrication

Upload each half as a separate design. Include its nine Gerber layers, Gerber job file, and both Excellon drill files. Keep the release manifest, placement files, BOM, and ERC/DRC reports with the build record.

| Quote field | Setting |
|---|---|
| Base material and stack | FR-4 TG135, 2 layers, 1.6 mm, 1 oz outer copper |
| Product type | Industrial/consumer |
| Mask and legend | Black mask, white silkscreen (purple mask is an option) |
| Surface finish | ENIG. Select it in the quote form. |
| Via covering and plating | Tented, standard plated through-vias |
| Outline tolerance | ±0.2 mm regular, subject to CAM approval |
| Production file approval | Yes |
| Fabricator markings | Remove marks |
| Electrical test | Full flying-probe test |
| Special options | No gold fingers, castellations, edge plating, blind slots, UL marking, or humidity card |

Each half is about 163.4 × 122.6 mm. Confirm quantities, availability, and pricing in the live quote. The smallest signal via is a 0.30 mm drill in a 0.65 mm pad. The minimum trace and spacing are 0.25 mm and 0.20 mm.

Review both drill layers and the routed profile before approval:

- Confirm 24 plated 0.90 × 1.30 mm controller slots per half and four plated 0.90 × 1.80 mm PJ-320A contact slots. These G85 slots must be routed end to end. Choc post holes and jack locating holes are non-plated.
- Confirm the USB-C and TRRS reliefs and verify tab placement.
- Add this note to the order: **Concave outline. Tab-route only. No V-cut or V-score.**

[PCB views](../../media/renders/output/v0.6.0/README.md#pcb) · [JLCPCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities) · [Production file approval](https://jlcpcb.com/help/article/how-to-confirm-the-production-file)

## Assembly

Hand-solder the underside diodes and hotswap sockets, then fit the through-hole parts and controller headers in the [checklist order](../spec/first-article.md#3-assembly-order-both-halves). The Choc switches plug into the sockets.

For diode-only assembly, submit the bottom-side `pos-smt.csv` and a BOM with 21 diodes per half. Confirm orientation and omit the socket apertures from the stencil. If the assembler fits sockets, list 21 Kailh CPG135001S30 per half at `SW_L00–SW_L20` or `SW_R00–SW_R20`. The schematic BOM lists the plug-in switches at those references.

## Case and plate

- Quote the tub and cover in MJF PA12. The v0.6.0 CAD volumes are approximately 60.5 cm³ per tub and 26.8 cm³ per cover.
- Through-cut `OUTLINE` and `CUTOUT` from 1.2 mm polycarbonate plate stock. Use `PORON` as a pad template. Verify Choc clip retention and the 16.2 × 12.4 mm encoder window on supplier coupons. See the [case specification](../spec/case.md) for material options.
- Buy axially magnetized N52 discs separately. Use Ø4 × 2 mm for the tub and Ø4 × 0.5 mm for the cover. Qualify the installed pull force and polarity on the sample.

Keep the PCB and print manifests, selected BOM, firmware revision, and both UF2 hashes with the first-article record. Before public supply, consult the [compliance record](../spec/compliance.md).
