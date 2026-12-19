# JLCPCB order settings for v0.7.6

Use `Bare-PCB/Left-Gerbers.zip` and `Bare-PCB/Right-Gerbers.zip` for CAM upload. The corresponding folders have the review drawings, IPC test data and uncompressed exports. Use a single PCB per design. Use the included X2 Gerbers, both Excellon files and the stackup. Supply the placement, BOM and assembly drawings separately for PCBA. Request separate prices for fill/cap, X-ray, 42 manual socket placements per pair, through-hole assembly, stencil, programming and setup. Include sampling, attrition and rework costs at the intended quantities.

| Order field | Setting |
| --- | --- |
| Layers and material | 4-layer FR-4, JLC3313 controlled-impedance stack |
| PCB thickness | 1.20 mm nominal, 1.32 mm maximum finished |
| Copper | 1 oz finished outer, 0.5 oz inner |
| Finish, mask, legend | ENIG, green solder mask, white legend |
| USB | 90 Ω differential on F.Cu referenced to continuous In1.Cu GND. Request ±10% coupon acceptance and a report for each production panel. Main designed trace width 0.17 mm and gap 0.245–0.257 mm. |
| Via process | Plated resin fill, planarize and copper cap on both sides at every 0.25 mm finished via listed in each half’s Via-Treatment.csv. Nominal land diameter is 0.56 mm. Overlay Q2, the 21 left and 29 right socket paste intersections and the input-damper feed against the solder faces. Give cross-section or coupon evidence for filled, planarized and capped IPC-4761 Type VII processing. Keep all other drills and slots open as specified. |
| Outline, drills and slots | Use supplied absolute origin, separate PTH and NPTH drills and the supplied route geometry. Preserve the antenna exclusion on every copper layer. |

The standard outer dielectric request is 0.0994 mm 3313 above and below the inner copper, with 0.865 mm FR-4 core and nominal 0.035 mm outer and 0.0152 mm inner copper. Use the layer-by-layer `stackup.json`. The proposed dimensions and tolerance require shop confirmation. [JLCPCB impedance stacks](https://cart.jlcpcb.com/client/template/placeOrder/impedance.html) · [JLCPCB four-layer process](https://jlcpcb.com/features/4-layer-pcb)

Use Via-Treatment.csv in each Bare-PCB subfolder for absolute CAM coordinates. The CAM origin is the Gerber origin. CAM Y is the negative of KiCad editor Y. The current maps have 147 left and 146 right sites. Confirm all sites before ordering rather than using a global via cover setting. The map identifies nets, mask faces and paste references. Confirm all site and solder-land overlays including drill, mask and etch tolerances.

## CAM release questions

- Can the shop maintain 1.32 mm maximum and the requested 3313 build with the selected ENIG and copper weights? Return the actual cured dielectric, finished copper and mask geometry.
- What etched width and gap does the masked field solve predict for 90 Ω? Return the coupon construction, measurement method and tolerance. Submit any proposed copper change for design review before manufacturing.
- Can the shop fill and cap all mapped vias with planar solderable lands? Return the via and finish process, mask treatment, hole tolerance and coupon or inspection evidence.
- Do the two drill files, connector slots, board outline, antenna exclusions and gasket interfaces match the supplied preview? Return a marked-up preview for both halves and proposed handling tabs before adding any.
- For PCBA, return the exact MPN quote, DNP and manual-fit treatment, side and rotation review, stencil apertures and first-article QFN X-ray plan.

Submit for technical review only. Obtain a controlled proposal and resolve the remaining copper-dependent audit findings before ordering.
