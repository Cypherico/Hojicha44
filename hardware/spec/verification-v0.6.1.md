# Hojicha44 v0.6.1 engineering verification

Historical engineering record. Use the [current hardware specification](hardware.md)
and [assembly guide](assembly.md) for the working design.

The 42-key geometry, three thumbs per half, lowered pinkies and 319.5 mm
reflection spacing remain canonical. Physical first-article qualification
is required before any pilot order.

| Area | Confirmed issue, repair and result |
| --- | --- |
| Case STL | Replaced four old meshes with triangulations from the current STEPs. Each is a connected, watertight volume with consistent winding and no zero-area faces. Maximum volume difference is 0.554 mm³. XY envelope is 179.813 × 139.015 mm, with 9.55 mm tub and 3.20 mm cover heights. The prior tub fails the tessellation check. |
| Render cache | Built board STEP/GLB, plate and case GLBs, part meshes, cutouts and placements in an empty directory from canonical hardware and checksum-verified keycap STEPs. Stale cache rejected. Both halves register all 21 switches with 0.0000 mm reported centre offset. |
| Power switch | Confirmed 0.099 mm³ floor overlap per untrimmed 5.00 mm lead, on all six pins. Retained the 3.25 mm finished lead-and-solder limit. That leaves 1.40 mm nominal clearance and 1.00 mm after 0.40 mm downward travel. |
| Encoder | The Alps EC11E15244G1 retains its stock 20 mm shaft. The candidate knob has a 7.6 mm blind bore, 7.2 mm engagement and M3 set screw. The shaft tip is modeled at 24.54 mm above PCB and the knob skirt at 17.34 mm. The skirt has over 10 mm to the highest cover after full press and downward stack movement. [Alps drawing](https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/) |
| Keycaps | The reference uses KLP Lamé Normal Tilted on all 42 positions. Documented MBK PBT as an alternative. Caps peak at 11.14 mm above PCB. Both halves passed 2,730 sampled cap-to-cover states through 3 mm press, ±0.40 mm vertical stack movement and 0.20 mm lateral allowance per axis. Minimum projected cap-to-cap clearance is 1.127 mm under the assumed allowance. |
| Split transport | Removed the link cable from the desk mat scene and corrected the README and right overlay. Both jacks remain debug-only. UART is disabled on both sides. The left controller serves BLE and USB HID. |
| Board and placement counts | The PCB has 52 footprint instances and 46 named nets per half. Placement exports have 50 entries because they omit two tooling features. The SMT placement export has 21 diodes on each half. |

## Digital checks

- Ergogen 4.2.1 regenerated points and outlines. The canonical board outline
  is unchanged. The outer and adjacent columns are respectively 4.50 and
  3.00 mm lower across all three rows than the 44-key baseline. The KLE check round-tripped all 42 switches and two encoder
  positions. The A3 layout has a 100 mm print calibration line.
- The plate gate passed. Minimum thumb-to-key web is approximately 6.48 mm
  per side and encoder-to-window web is 2.55 mm. The 14.00 mm production
  openings and 1.20 mm plate remain in place. The coupon adds 13.9, 14.0,
  14.1 and 14.2 mm openings with thickness and retention measurements.
- Fresh CadQuery 2.5.2 solids compared within 0.01 mm³. Mirror deviation peaks
  at 0.0094 mm for tubs and 0.0011 mm for covers. The 0.50 mm displaced
  controls fail the 0.05 mm tolerance. Both nominal case gaps are 4.275 mm.
  The tub generator reports 2.64 mm minimum sidewall, 2.45 mm pocket web,
  1.69 mm magnet web and a 1.70 mm floor.
- Port and mounted-component checks pass on both halves for modeled USB-C and
  TRRS plug sweeps, the USB liner, power switch and actuator, JST header and
  service envelopes, and diode clearance. The diode reserve under modeled
  tolerance and travel is 1.090 mm. The stock lead negative control fails.
  The mesh audit also found zero tub or cover contacts in 405 sampled
  states per side using the modeled PCB, plate, switch bodies, controller,
  encoder, knob and jack at −0.40, 0 and +0.40 mm. The CAD clearance
  checks and first article cover hardware that is absent from the render
  model, including the selected battery, wire routing and realized socket stack.
- Fresh KiCad 10.0.6 ERC and DRC recorded five documented spare ERC warnings,
  45 exact design-frame footprint mismatches and zero unexpected DRC
  violations or unconnected pads per half. A raw board-frame run reported
  28 library footprint comparisons and zero unconnected pads per half. No
  additional waiver was added. Independent KiCad XML netlists matched all
  122 pin assignments on 46 named nets per half. The board and CAM checks
  cover matrix pads and diode polarity, crossover, drilled slots and holes,
  diode placement and rotation, copper clearance and plate registration.
  Rebuilding the schematic and routed PCB in a detached checkout reproduced
  both canonical schematics and boards after UUID normalization. Gerber
  function tags show all nine layers per half. Excellon contains 28 plated
  slot commands per half and zero slots in the non-plated file.
- A clean npm installation and the complete npm test suite passed, including
  the extra-footprint DRC negative control. The direct js-yaml dependency is
  declared. npm still reports two moderate Ergogen dependency findings.
- Across two empty-cache generation runs, the board, plate and case GLBs and
  placement data matched byte for byte. The knob mesh changed between the
  two runs as designed. Raw KiCad STEP output varied in timestamps and
  CAD entity ordering. Provenance hashes the exact STEP files in the pack.

## Physical hold

The exact protected battery part is open. The VCELL VP301230 permits 110 mA
charge but is 1.50 mm longer than the reference battery zone before harness
clearance. Confirm the finished package,
insulation and service envelope and obtain the manufacturer's charge
limits before connecting it to the 100 mA charger. Leave the 500 mA
boost jumper open. Actual PCM, wire exits, expansion allowance, RF
performance, plug overmolds, controller/battery removal and switch
replacement require a physical assembly.

At +0.40 mm modeled movement, the upper 1.50 mm pad reaches 60%
compression before adhesive. Measure the actual pad grade and adhesive
stack and record the force-displacement curves. The plate gate does
not qualify thumb deflection or clip retention. Magnet retention must meet
14.7 N loaded straight pull, with corner-peel data from both halves. Case
warp, knob retention and all firmware behavior remain physical checks.
[First-article protocol](first-article.md)

## File groups changed

- Case generators, checked STEP-derived mesh export, print manifest and CAD CI.
- PCB release builder and v0.6.1 fabrication set, plus independent netlist audit.
- Layout metadata and A3 sheet, plate qualification, reference BOM and first article.
- Firmware right-side USB configuration, pinned build recipe and transport docs.
- Render assets and provenance, stock encoder model, wireless environment,
  fit audit, gallery and previews.
- Candidate gate, lockfile and static checks for version and inventory.

## Firmware evidence

Clean builds used ZMK edf5c0814fd3ea202e43aad2d68fd32e882a518c,
Zephyr dacab4875df72109b96cc8977547a0dc04875bcd, west 1.5.0,
CMake 4.5.1 and GNU Arm 13.2.1. All eight variant/half builds and the
settings-reset build produced checksum-verified nRF52840 UF2 files in the
application partition. Peak utilization was 26.98% flash and 20.68% RAM
on the central, 21.22% and 13.59% on the peripheral, and 5.59% and 4.40%
for settings reset. The project-controlled USB warning was removed by
explicitly disabling HID on the peripheral.

Remaining warnings are from the pinned upstream board, Zephyr and ZMK:
deprecated GPREGRET reboot storage, an EC11 thread argument qualifier,
RWX ELF load segments and zero-length keymap or mock-scan arrays in
the settings-reset build. ELF inspection places the RWE segment at
the flash application address 0x26000 with the RAM segment RW. The
reset build explicitly enables reset-on-start. Warnings remain visible
in the archived build log. A valid UF2 does
not demonstrate safe runtime reset or detent behavior. Confirm reset and
BLE recovery on sacrificial or recoverable first-article modules.

The matrix has 42 physical switches, two encoder pushes, four unused
positions and 48 total logical entries. Space-thumb selection in the
four OS variants does not change the central role. Verify the modeled
60 quadrature edges and 30 detents per rotation on both halves.

## Render review

The gallery contains 12 presentation images at 3200 × 2000 and six
KiCad images at 1960 × 1400. Reviewed studio top, hero, both orbits,
exploded, play, artisan, wireless desk mat, and each top, underside and
populated PCB view. The exploded view records assembly order and includes
the suspended plate and gasket pads. The desk mat image has no inter-half
cable. The camera and material audits ran on Blender 5.3.0. The material
census reports flat finishes on some meshes and Blender emits the
World.use_nodes deprecation. The gallery previews were generated from the
current images and layout diagram.
