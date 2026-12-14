# Engineering decision records

These records explain design choices. The [current specifications](../spec/) and [fabrication records](../pcb/MANUFACTURING.md) define the sample. The [changelog](../../CHANGELOG.md) records when the geometry and releases changed.

## v0.6.8 P0 decisions

The [P0 handover](../spec/remediation-v0.6.8.md) records audio-jack removal,
the fixed-depth inert LiPol pocket, the preferred integrated charger and
radio, and the remaining battery and release decisions. The entries below
record decisions made during earlier development.

## Enclosure and fabrication

**Decision.** Suspend a 1.2 mm switch plate on discrete PORON pads and enclose it with a low, magnetically retained cover. Use MJF PA12 as the reference case process and qualify 100%-infill PETG for self-printed tubs and covers.

**Rationale.** The plate position is set by the Choc clips, so lowering the cover and thumb lip preserves switch retention while improving key access. The cover encloses the acoustic volume and provides access without exposed fasteners. The PETG review checked thin webs, floor thickness, cover deflection and magnet pocket loads. Warping and dimensions remain the main print qualification risks. The plate stays shop-cut so its clip seating is repeatable.

## Switch retention and encoder clearance

**Decision.** Use 14.0 mm switch cuts and a shaft-centered 16.2 × 12.4 mm encoder window. Qualify both features on material cut by the intended supplier.

**Rationale.** The earlier 15.0 mm switch holes and thicker plate relied on friction instead of clip engagement. Lowering the plate into the clip band brought it into the encoder terminal blocks, which exceed the earlier 12.7 mm square window. Centering the new window on the shaft preserves mirror symmetry without relying on the plate to locate the encoder.

## Case ports and magnet stations

**Decision.** Size ports from the plug and switch envelopes, extend them through the actual skin, and mirror one magnet station set. Use 7 × 4 mm gasket pads on the existing tabs.

**Rationale.** A fixed cut depth could leave the USB mouth blocked where the expanded case rim bridged the PCB notch. Independent magnet station walks produced different counts. Mirror validation and minimum webs keep the two halves consistent. The narrower gasket pad improved minimum corner clearance from about 0.35 mm to 0.71 mm.

## Layout and firmware

**Decision.** Keep the left key geometry and widen the split by 16 mm. Keep QWERTY on the base layer, with modifiers on the home row, separate thumb layers, and Space and Enter swappable across variants.

**Rationale.** The original 4.5-key-pitch split left about 4.4 mm between the optional debug jack mouths. Translating the right half created room for right-angle plugs with the existing key positions. Moving modifiers to the home row freed the thumb keys for layer holds and common controls. The layer holds sit nearer the neutral thumb position, and the variants accommodate different modifier orders and Space preferences.

## Power, controller, and debug link

**Decision.** Use a protected 301230 pack under the socketed controller, a qualified pack-positive harness fuse, and a disconnect switch upstream of RAW. Keep BLE as the normal link and leave the debug cable’s Ring 2 unconnected. Retain the controller through its sockets.

**Rationale.** A 302030 pack fouled the socket rows. Socketed controllers are serviceable and avoid imposing clamp loads on the module. Separating the batteries at the jack avoids linking the charging paths. The first-article checks qualify the actual cell, charge rating, polarity, insulation, and BLE range. A cable can still short contacts during insertion, so both switches must be off and both USB cables disconnected for debug cable changes.

## Schematic boundaries and sample orders

**Decision.** Maintain one schematic and PCB project per half. Fabricate coupons and one matched engineering-sample pair before a pilot order.

**Rationale.** Separate projects give KiCad an unambiguous board-specific netlist. A physical sample is needed to verify the actual clips, sockets, connector housings, magnets, and gasket travel. The release checks and rendering model cover geometry and artifacts before those tests.

## Distribution

**Decision.** Limit the current engineering sample to personal builds. Assess Australia and New Zealand first if the project moves to public supply.

**Rationale.** Finished-device classification and evidence for the actual controller revision need to be established before public supply. See the [compliance record](../spec/compliance.md) for the research and open checks.
