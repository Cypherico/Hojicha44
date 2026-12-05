# v0.6.2 remediation and engineering hold

Historical engineering record. Use the [current hardware specification](hardware.md)
and [assembly guide](assembly.md) for the working design.

Baseline: v0.6.1, commit `3e0afbb`. The working checkout also contained
the separate low-profile render batch. The case and PCB geometry for the
fabrication candidate remain the stock-shaft versions. The prototype
images and their temporarily developed CAD are outside this candidate.

## Issue register

| ID / gate | Finding, decision and evidence | Disposition |
| --- | --- | --- |
| CAD-01 / A | [CI 47316982118](https://github.com/Cypherico/Hojicha44/actions/runs/47316982118) passed STEP comparison and rejected Left tub STL byte data. The old check passed locally with the same CadQuery 2.5.2 and OCP 7.7.2 on macOS; Linux used a different NumPy patch. STL export now compares directed facet positions at 0.001 mm, disregarding record order and cached normals, and retains BREP validity, dimensions, volume, watertightness and tessellation checks. The original runner did not publish its STL. The follow-up Linux run passed with the surface verifier described below. | Resolved — verified |
| PCB-01 / A | KiCad plot attributed two paste flashes per socket in addition to two per diode. The schematic BOM also used the switch MPN at the socket reference. The release generator now supplies a 21-diode BOM for Diodes Inc. 1N4148W-7-F, matching bottom placements and a separately plotted stencil containing exactly 42 diode flashes checked against PCB coordinates. Purchasing and manual lists separate socket and plug-in switch while preserving references. Full KiCad paste stays available as a raw plot. | Resolved — verified |
| PCB-02 / A | Fresh KiCad 10.0.6 cut ran ERC and DRC, accepted only the existing five spare ERC items and 45 exact footprint comparisons per half. PCB, netlist, CAM drills, Gerber inventory, placement and silkscreen checks are independent. Encoder slots and input reliability still depend on MEC-02 and ELEC-01. | Partially resolved |
| BAT-01 / A/B | The layout's reference battery area is 12.5 × 31 mm; it is not a qualified hard envelope. The protected VCELL VP301230 is 12.5 × 32.5 mm at maximum before harness, and nominal 100 mA is about 0.91C. Its 110 mA maximum leaves only 10 mA for charger variation. The smaller DNK 75 mAh 301230 is specified for 37.5 mA maximum. Neither is approved. Need exact module revision and charge-current limits plus a pack and complete insulated drawing with positive tolerance/expansion margin. A supported lower-current charger or a deliberately revised envelope are both options. [VP301230](https://www.vcellpower-battery.com/3.7v/3-7v-110mah-301230-mini-lipo-battery-with-connector.html) · [DNK](https://www.fpbattery.com/wp-content/uploads/2023/10/301230-3.7V-75mAh-Specification.pdf) | Unresolved |
| BAT-02 / A/B | Series PPTC is presently a harness option without an exact approved part. Specify measured nominal and transient currents, pack fault limits, worst hot hold current, cold trip time, DC resistance and insulated fit before selecting the MPN. | Unresolved |
| BAT-03 / B/C | JST keying does not ensure matching harness pinout. Series diode would block normal charge in one direction. A correctly controlled bidirectional FET arrangement could preserve the charge path, with headroom and standby-current costs. No hardware reverse-polarity block is qualified. Keep pack disconnected and meter the unplugged harness (pin 1 positive relative to pin 2) before supervised power-path tests. | Unresolved |
| BAT-04 / B | Released PCB switches pack+ to RAW. Nice Keyboards identifies RAW and B+ as equivalent and advertises nominal 100 mA charging. Opening the switch therefore isolates the battery branch even if USB powers the module. Exact module and OFF leakage/charge measurements are pending before placing a case label. [Module documentation](https://nicekeyboards.com/docs/nice-nano/faq/) | Resolved in design — physical qualification pending |
| MEC-01 / A/B | The nominal 5.00 mm leads intersect the current floor; at 3.25 mm finished projection the modeled clearance at rest is 1.40 mm, or 1.00 mm after 0.40 travel. No equivalent short-lead part has been established. A floor relief would remove slab material, and moving the switch affects the port and PCB. Retain controlled trimming without thickening the enclosure. | Resolved in design — physical qualification pending |
| MEC-02 / A | The current round Ø2.60 mm holes differ from the Alps mounting detail, which uses elongated mounting openings. A hole recommendation is not itself the actual tab envelope. Obtain the tab section and finish tolerance, or qualify both hole options on a coupon, before a full board cut. Determine shell-tab plating and slot manufacturability when selecting the footprint. [Alps drawing](https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/) | Unresolved |
| MEC-03 / B | The CAD probe covers a 12.35 × 6.50 mm overmold across modeled stack travel. Confirm insertion, load and electrical stability with the actual USB-C cable and suspended assembly. | Resolved in design — physical qualification pending |
| MEC-04 / B | Nominal 14.0−13.8 mm yields 0.10 mm per side before supplier error and housing variation. A 1.20 mm nominal plate leaves 0.05 mm to the 1.25 mm clip limit. The new four-size DXF coupon qualifies opening, corner and thickness effects without altering production geometry. | Resolved in design — physical qualification pending |
| MEC-05 / A/B | Eight pairs. For a 14.7 N loaded lift the uniform nominal requirement is (14.7 + gasket force) / 8. The earlier 7.84 N is 35 kPa × 224 mm² at the catalogue 25% reference point, giving 22.54 N / 8 = 2.82 N per pair only in that scenario. Thin mating-disc pull across the actual gap is unknown. A 1 mm cover disc would need a deeper pocket, checked against the ≥1.2 mm floor and local geometry, and increases tool-free release force. No margin yet established. | Unresolved |
| MEC-06 / A/B | Clearance gives upper and lower gaps 1.00−z and 2.55+z mm as the assembly rises by z. At +0.40 mm the nominal 1.50 mm pad sees 60% compression, before adhesive. The equilibrium condition is lower pad force − upper pad force = suspended weight; different pad thicknesses and grades require two actual force curves. A single 25% point cannot predict preload, high-strain recovery or bottoming. Account for thickness/adhesive and sample offset before adopting the stack. [Rogers data](https://www.rogerscorp.com/elastomeric-material-solutions/poron-industrial-polyurethanes/poron-4701-30) | Partially resolved |
| ELEC-01 / A/B | Alps requires 1 mA minimum for the A/B contacts. Nordic publishes 11–16 kΩ internal pull-up, giving 0.206–0.300 mA at nominal 3.3 V. The shortfall exists without a hardware sample. At an assumed 3.0 V minimum, a 2.7 kΩ ±1% external pull-up gives about 1.10 mA ignoring the parallel internal pull and negligible contact voltage. Two closed phases would add roughly 2.44 mA at 3.3 V before internal pulls, materially affecting a 110 mAh battery. Verify minimum VDD, detent state, closed-channel demand and transition timing with the exact module. A lower-load rated encoder or a validated conditioning design could avoid the static battery cost. No PCB fix is qualified or included in this cut. [Alps ratings](https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/) · [Nordic GPIO](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/gpio.html) | Unresolved |
| FW-01 / A | Explicitly disabled UART0 in the right overlay, preserving BLE split and central USB. Clean-build evidence and resolved trees below. | Resolved — verified |
| FW-02 / B | Resolved default builds leave ZMK sleep unset. Keep default and characterize current first. The isolated 900 s experimental overlay compiled for both halves with the timeout resolved in Kconfig. Runtime current, first key and asymmetric recovery are open. | Deferred — technically justified |
| FW-03 / B | Existing generator and CI assert four variants, 42 switch positions, two encoder push positions and four unused entries. Compile evidence does not exercise timing or host behavior. Bench script and recording matrix are in first-article plan. | Partially resolved |
| FW-04 / B | Project copper keepout and case clearances pass their source checks. No accepted finished-device RF evidence or exact battery placement exists. Establish range and latency targets for actual use and measure input stability with closed cases. | Partially resolved |
| ELEC-02 / B/C | UART off and battery feed disconnected from the TRRS ring. Those properties cannot make insertion shorts or foreign split cables safe. The purchasing list marks both jacks optional and the guide defaults to unpopulated. Use only an isolated bench procedure with both halves off and USB unplugged. | Resolved in design — physical qualification pending |
| CI-01 / A | Static candidate checks now run in GitHub Actions. Wrong version, missing placement, changed checksum and full-paste substitution negative controls pass locally. Cross-job full artifact assembly and a post-change remote CI run remain open. | Partially resolved |
| CI-02 / A | Baseline reported GHSA-2cp6-34r9-54xx in transitive Maker.js and the resulting Ergogen finding. Pin Maker.js 0.19.2 through the lockfile. Clean audit shows zero findings. Same-config DXFs match byte for byte; preview SVG path traversal differs. PCB and plate inputs remain pinned and checked. | Resolved — verified |
| CI-03 / A | Fabrication manifests tie the v0.6.2 package to source revision, KiCad version and hashes. Qualified physical status is explicit, separate from hashes. A complete new render-provenance and firmware archive is not yet verified. | Partially resolved |
| DOC-01 / A | README labels the lowered-shaft image experimental and links the separate fabrication package, print and plate files, BOM, assembly, firmware build guide and status. A downloadable v0.6.2 firmware release is not published. | Partially resolved |
| DOC-02 / A | README preserves the name and explains the original 44 keys and present 42 switches plus two press inputs. | Resolved — verified |
| DOC-03 / A | Ordering instructions distinguish SMT, manual, plug-in and optional debug builds. Pack and exact protection MPNs remain blockers. | Partially resolved |
| REL-01 / B | Acoustic, durability, retention and repeated service procedures are documented. No physical results are available. | Deferred — technically justified |
| COM-01 / C | Official sources confirm that supplier responsibilities and SIG fees must be checked for the actual product, member and market. The prior universal cost and no-additional-testing claims were removed. Obtain final EMC/radio and supplier labeling evidence, the actual Bluetooth qualification route and pack UN 38.3 transport documentation before sending units. [ACMA](https://www.acma.gov.au/know-what-you-must-do) · [Bluetooth SIG](https://www.bluetooth.com/fee-schedule/) · [Battery transport](https://www.iata.org/en/iata-repository/pressroom/fact-sheets/fact-sheet-lithium-batteries/) | Partially resolved |

## Gate determinations

- **First-article fabrication: blocked for a complete keyboard.** Independent
  plate and magnet coupons can proceed as scoped tests. The exact
  battery/protection design, encoder seating and
  contact load, and the coupled gasket and magnet force margin remain open.
- **Controlled powered bring-up: blocked for complete battery operation.**
  The owner must identify the actual controller revision and obtain verified
  charger, pack, harness and protection data. Commission the unpopulated
  carrier with a current-limited simulator before considering a live cell.
- **Pilot: blocked.** Complete the measured [qualification plan](first-article.md)
  including all loads, current, input, RF, acoustic and servicing records.
- **Public distribution: blocked.** Requires a physically qualified build,
  resolved electrical protection risks, documented sourcing and QC, and
  market-specific compliance and transport review.

## Digital evidence

Baseline Mac static suite and recorded STL verification passed. Remote
baseline firmware workflows 47316982112 and 47316982193 passed;
CAD verification failed as recorded above. Baseline npm audit found two
moderate advisories (one indirect dependency finding). The local
qualification status does not depend on appearance renders.

The final review checks ran from a clean detached worktree with
`npm ci --ignore-scripts`. npm audit reported zero vulnerabilities.
The static gate and its four negative controls passed. Board, netlist,
silkscreen and plate checks passed on both halves. The two schematics
matched all 122 checked PCB pin/net assignments per half. The 50 placement
rows count excludes two tooling features present in the PCB footprint count.

All four stored meshes passed STEP correspondence checks. Fresh STEP solids
matched the recorded solids within 0.01 mm³. The fit check passed at the
3.25 mm finished lead limit and rejected stock leads with approximately
0.099 mm³ overlap per lead. The check covers its defined models and probe
envelopes. Full tolerance-stack and live battery fit remain open.

All eight default variant images and the reset image compiled with the
pinned ZMK checkout and Arm GNU 13.2.1. The eight resolved devicetrees
disable UART0. Both experimental sleep images separately resolved
`CONFIG_ZMK_SLEEP=y` and a 900000 ms idle timeout. Compilation still emits
upstream EC11 qualifier, linker RWX and settings-reset warnings. No physical
input, wake or charge test was performed.

Run `python3 hardware/release_candidate.py --static` for the committed
fabrication and status checks. For a local review archive, run
`hardware/release_candidate.py --review-bundle` with the documented
case build directory, firmware output directory, build log and output ZIP
arguments. The ZIP records its exact source commit and each packaged
artifact hash. This mode omits presentation renders. The full artifact
gate still requires a versioned render receipt and current render assets.

## Follow-up verification from b2615f8

GitHub run 47444088562 passed all four STEP solid comparisons and rejected
the Left tub STL at the rounded facet comparison. It reported the same
9,372 triangles and 0.119 mm³ solid-to-mesh volume discrepancy as the
local case. That demonstrates that triangle count and global volume
cannot diagnose the platform difference. The failed run did not retain
the fresh mesh.

The updated gate preserves exact release hashes and checks both exported
and recorded meshes for manifold winding, one connected component,
nondegenerate faces, dimensions and volume. Identical directed facets
take the exact comparison path. When tessellation differs, the gate
checks area and measures the distance to the opposite triangle surface
at every vertex, edge midpoint and face centroid, in both directions.
The 0.020 mm limit is the existing STEP tessellation linear deflection.
Samples are tied to the mesh, with no uniform spacing bound across
large planar triangles. Small intervening deviations can evade sampling.
The independent STEP boolean comparison and bore and fit probes still
apply. The CI job saves fresh meshes and CAD files on failure.

The [magnet coupon](../case/coupons/README.md) is ready for isolated
fabrication. The Alps waveform confirms two closed phases at every
other stable detent, and the Alps specification gives a separate
minimum rating for encoder push. The bench plan measures both. The
existing battery and encoder hardware holds remain in force.

[Linux CAD run 47456012425](https://github.com/Cypherico/Hojicha44/actions/runs/47456012425)
on `c1ef820` passed case regeneration, STEP and STL comparison, mesh
regressions, bore and handedness checks, nominal component fit and the
stock-lead interference control. The sampled surface deviation ranged
from 0.000012 mm for both tubs to 0.005049 mm for the Right cover
against the 0.020 mm limit. The result closes CAD-01 for this unchanged
case geometry. It provides no physical fit or fabrication qualification.
