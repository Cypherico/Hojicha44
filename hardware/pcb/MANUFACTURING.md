# Manufacturing order guide

The v0.6.6 [PCB package](releases/v0.6.6/), [ordering list](BOM_ORDER.md)
and [case and plate manifest](../case/print/v0.6.6/MANIFEST.txt) are
engineering review files. The [qualification register](../spec/qualification.json)
blocks a complete keyboard order. Order only separately scoped test coupons
while those blockers remain open. Earlier packages are historical. The print manifest covers the deep-well reference. The shallow fit mock-ups are generated separately.

The v0.6.6 carrier uses four copper layers, 1.2 mm nominal FR-4, ±10% and ENIG. Quote all copper layers from the Gerber job.

## PCB fabrication

Upload each half as a separate design. Include its 11 Gerber layers, Gerber job file, and both Excellon drill files. Keep the release manifest, placement files, BOM, and ERC/DRC reports with the build record.

| Quote field | Setting |
|---|---|
| Base material and stack | FR-4 TG135, 4 layers, 1.20 mm, 1 oz nominal copper on each layer |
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

[PCB views](../../media/renders/output/v0.6.1/README.md#pcb) · [JLCPCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities) · [Production file approval](https://jlcpcb.com/help/article/how-to-confirm-the-production-file)

## Assembly

Hand-solder the underside diodes and hotswap sockets, then fit the through-hole parts and controller headers in the [assembly guide](../spec/assembly.md#mechanical-and-carrier-assembly). The Choc switches plug into the sockets.

Install the top-side power protection with the full electronics assembly option or by hand. The diode-only stencil and SMT order cover the
matrix diodes. Require 1.60 × 2.60 mm finished plated encoder slots, with
the long direction perpendicular to the B/S1/S2/C/A row, and 1.00 mm finished signal
holes. Confirm the tolerance and finished geometry on the fabrication coupon.


For diode-only assembly, submit `bom-smt.csv`, `pos-smt.csv` and
`Hojicha44-<half>-diodes-only-B_Paste.gbr`. Use the board outline from
the same half as a stencil boundary. Select the diode-only stencil by
name. The raw `*-B_Paste.gbp` represents full-board KiCad pad data and
includes socket apertures. It is not an assembly stencil for this order.

Full electronics assembly uses `bom-electronics.csv`, `pos-electronics.csv`,
the diode-only bottom stencil and the standard `*-F_Paste.gtp`. Use
`bom-electronics-manual.csv` for the remaining parts. The module charger
and pouch sensor remain manual operations.

For diode-only assembly use `bom-purchasing.csv` and `bom-manual.csv` for
post-SMT operations. The Choc switch and its CPG135001S30 socket share a
reference for traceability and are separate buying lines. Hand-solder
the sockets. Leave the optional TRRS debug jacks unpopulated by default.
The schematic `bom.csv` and full `pos.csv` are engineering records.
Automated socket assembly is outside this configuration.

## Case and plate

- Quote the tub and cover in MJF PA12. The v0.6.1 CAD volumes are approximately 60.5 cm³ per tub and 26.8 cm³ per cover.
- Through-cut `OUTLINE` and `CUTOUT` from 1.2 mm polycarbonate plate stock. Use `PORON` as a pad template. Verify Choc clip retention and the 16.2 × 14.0 mm encoder window on supplier coupons. See the [case specification](../spec/case.md) for material options.
- Buy axially magnetized N52 discs separately. Use Ø4 × 2 mm for the tub and Ø4 × 0.5 mm for the cover. Qualify the installed pull force and polarity on the sample.

Keep the PCB and print manifests, selected BOM, firmware revision, and both UF2 hashes with the first-article record. Before public supply, consult the [compliance record](../spec/compliance.md).
