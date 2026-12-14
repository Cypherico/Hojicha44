# Changelog

Release numbers refer to fabrication sets. Earlier CAD development is summarized below.

## v0.7.2 — integrated engineering candidate

- Integrate the Raytac nRF52840 module, Nordic nPM1304, USB-C and SWD on both keyboard PCBs.
- Add a local battery-guard bypass capacitor and precision threshold divider. Preserve the 1.65 mm battery hump and include an inert fit gauge.
- Package fabrication data and charging-disabled firmware for conditional first-article review. [Qualification register](hardware/spec/qualification.json) · [Engineering package](hardware/pcb/releases/v0.7.2/Hojicha44-v0.7.2-engineering.zip)

## v0.6.8 — held engineering candidate

- Remove the external audio jack, associated GPIO routing and enclosure openings. Keep BLE split, USB and module recovery.
- Regenerate PCB, CAM, plate and enclosure files. Increase full-travel air around the shallow LP272247 inert gauge from 0.38 to 0.83 mm.
- Record the reverse-contact fault results and separate the prototype fabrication, powered bring-up, complete sample, pilot and distribution gates. [P0 handover](hardware/spec/remediation-v0.6.8.md)

## v0.6.6 — local engineering candidate

- Integrate the type 45 Elma encoder, screw-retained knob, internal GPIO pulls and resettable carrier PPTC.
- Reduce the modeled polarity-circuit bias from 1.49 mA to 0.152 mA per half. Reverse hot-plug and the integrated charger redesign remain open.
- Add shallow LiPol and GlobTek tub mock-ups, per-half clearance maps and CAD sections.
- Regenerate and verify both boards, firmware and local CAM. The [engineering record](hardware/spec/remediation-v0.6.6.md) lists the fabrication and powered bring-up holds.

## v0.6.4 — gold-contact encoder candidate

- Use the Elma E33-VT610-M01T and 10 kΩ external loads on the phase and push contacts.
- Use a 1.20 mm four-layer carrier with the Elma plated anchor pattern and adjusted mechanical clearances.
- Retain the Jauch pack, charger rework, fuse and bidirectional battery protection from v0.6.3.

## v0.6.3 — electrical remediation candidate

- Added encoder contact loads and manufacturer-dimensioned plated anchor slots.
- Added a carrier fuse and bidirectional battery disconnect with independently
  sensed power and polarity contacts.
- Specified an exact protected Jauch pack, a below-carrier battery bay,
  and the controller charge and temperature-sense rework.
- See [the qualification record](hardware/spec/remediation-v0.6.3.md)
  before ordering a board or connecting a pack.

## v0.6.2 — engineering review, fabrication hold

- Added separate purchasing, manual assembly, and diode-only SMT BOMs.
  Exported matching diode placement and stencil files for both halves.
- Updated STL verification to compare geometry independently of binary facet
  order and cached normals. Added a Choc retention coupon.
- Explicitly disabled right-side UART0. Added a separate experimental sleep
  configuration, while keeping the default firmware configuration.
- Recorded open battery, encoder and first-article issues in the
  [engineering remediation report](hardware/spec/remediation-v0.6.2.md).

## v0.6.1 — engineering candidate remediation

- Rebuilt the case print meshes and render assets against the 42-key
  fabrication geometry. Added checks for source provenance, assembly
  registration, current STL tessellation and candidate archive contents.
- Kept the stock encoder shaft and modeled a mating reference knob.
  Documented the keycap reference, both debug jacks and BLE split operation.
- Added an actual-size ergonomic fit sheet and first-article checks for
  stack travel, plate retention, magnets, charging and input behavior.

## v0.6.0 — historical 42-key engineering candidate

- Lowered the outermost finger columns 4.5 mm and the adjacent columns 3 mm.
- Reduced the thumb cluster to three keys per half, with L1 and L2
  aligned beneath minus and apostrophe. Escape and Delete are on L2.
- Increased the nominal split width to clear the case walls at the inner
  thumb keys. Updated the 21-switch-per-half matrix while retaining the
  controller GPIO assignments and both encoder presses.

## v0.5.4 — engineering sample

- Moved the matrix diodes to the underside so the 1.2 mm plate can be through-cut. Checked diode and socket clearance through gasket travel.
- Added routed PCB reliefs for the TRRS plug boots and recorded the matched PCB, plate, and case files.
- Recorded the power-switch lead projection limit for the current tub floor and the matching first-article fit checks.

## v0.5.3

- Added the current 3.20 mm cover thickness, lowered thumb lip, and lined USB-C passage with a 1.25 mm sill.
- Separated the power-switch actuator opening from the adjacent USB passage and enclosed the component recesses.

## v0.5.2

- Published matched case and render records for the earlier geometry. The recorded case can obstruct the modeled USB-C envelope at the low end of the socket stack. The v0.5.4 engineering sample superseded that geometry. Use matching files from the current candidate for new qualification.

## v0.5.1 and earlier

- Corrected the Choc locator drilling and audited plated versus non-plated holes against the placed footprints.
- Corrected the Gerber export frame so Choc drill artwork aligns with the as-designed plate. Earlier fabrication archives remain for traceability.
- Replaced independent right-side geometry walks with mirrored plate and case features. Added registration, bore, magnet and component-clearance checks.
- Adopted the low magnetic cover, specified Choc clip coupons, and widened the encoder window. See the [engineering decisions](hardware/decisions/README.md) for design trade-offs.
