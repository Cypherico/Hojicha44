# Hojicha44 v0.6.8 P0 engineering handover

## Executive summary

The v0.6.8 carrier removes the external audio jack, the exposed UART
connections, the PCB scallop and the openings in the switch plate, tub and
cover. The two halves still use BLE between themselves, with USB HID on the
left, independent USB power and UF2 recovery on both, and SWD on the socketed
modules. The reference carrier stays four-layer. The LP272247 inert-fit tub has
0.83 mm of modeled air after the full-travel stack, up from 0.38 mm in the
previous shallow study. At 2.10 mm, its external pocket is 3.75 mm shallower
than the deep reference pocket.

The retained carrier is a held charging and fault-test reference. Its revised
CAM directory contains a working-design hash and a fabrication hold. The
Raytac MDBT50Q-1MV2 and Nordic nPM1304-QEAA-R are the preferred integrated
architecture for investigation. The reference PCB and firmware still use
nice!nano v2 and the BQ24079 rework. A validated bidirectional pack disconnect,
verified charger enable sequence and signed-off pack are prerequisites for an
integrated carrier. The procurement, powered bring-up, sample assembly, pilot
and distribution gates are blocked.
[Release register](qualification.json) · [Reference CAM](../pcb/releases/v0.6.8/) ·
[Case and plate manifest](../case/print/v0.6.8/MANIFEST.txt)

## Baseline and authorities

The starting revision was `741fab638fa7`. Its active boards, deep case and
firmware targeted v0.6.6. The v0.6.7 work added a LiPol fit study and a
comparator-based disconnect experiment. The initial worktree also contained a
separate LTC4368-1 breaker experiment. Both experiments were evaluated
separately from the active battery circuit. Existing media changes and the
breaker files were preserved.

The [electronics spec](electronics.yaml), [battery circuit parts](../pcb/generators/battery_circuit.py)
and [schematic generator](../pcb/generators/gen_schematic.py) feed the KiCad
schematics and normalized netlists. The [Ergogen inputs](../layout/ergogen/config.yaml)
feed the placed [PCB and router](../pcb/generators/gen_pcb.py), whose KiCad
outputs feed CAM, BOM and assembly placements. The [plate](../plate/gen_plate.py)
and [case parameters](../case/params.py) feed the tub and cover. The
[battery screen](../case/battery_clearance.py) uses those sources and PCB
obstruction envelopes to generate the separate inert fit geometry. The
[ZMK shield](../../firmware/boards/shields/hojicha44/) remains tied to the
pinned ZMK manifest and the nice!nano v2 board.

## P0 remediation register

| Issue | Root cause and decision | Status and implemented evidence | Closure required |
| --- | --- | --- | --- |
| **P0-A** Controller and charging complexity | The plug-in module puts the charger and its fixed TS bias on the module. The present design needs charger replacement, jumpers, separate sense wiring and a remote temperature circuit. Considered stock nice!nano, standalone charger plus Raytac, and Raytac plus nPM1304. | **Partially resolved.** The v0.6.8 carrier preserves the known USB and ZMK interfaces and removes the unrelated debug connector. The integrated architecture selection is provisional. No integrated schematic, PCB or ZMK board port exists. | Close P0-C/D on an evaluation fixture. Then verify module pinout and lands, USB data and ESD, RF ground and antenna keepout on all layers, buck loops, test-pad access, SWD recovery, firmware port and assembly feasibility before any integrated order. |
| **P0-B** External TRRS | Undefined contact sequence can join tip, ring or sleeve. Exposed GPIO connected to a powered half, headphones, incorrectly wired cable or unrelated device can see contention, ground shorts, ESD or protection-diode injection into the unpowered half. Firmware UART disable removes normal drive but leaves exposed silicon and ground. BLE already carried the split traffic. | **Resolved and digitally verified.** Both PCB references, all jack copper and holes, footprint and model, PCB and plate reliefs, case openings, parts list and cable procedures removed. D0/D1 are isolated. Common DTS explicitly disables UART. Both seams pass solid probes. | Recover both physical modules through USB. Confirm SWD access with the module removed, USB plug seating, ESD handling and closed-case BLE. |
| **P0-C** Reverse connection and electrical faults | The PMOS pass pair can conduct during a fast reversal while the gate is still biased or coupled through capacitance. USB prebias and contact order alter the pulse. A keyed plug prevents ordinary mechanical reversal but can carry reversed factory crimps. | **Not resolved.** Reproduced the baseline and added contact-order, no-USB, duration and terminal-stress diagnostics. The two replacement front ends remain outside the carrier. The current circuit stays under hold after high-temperature numerical failure and unqualified pulse stress. | Bidirectional pack simulator validation and independent disconnect response/SOA. Include charger prebias, hot-plug, repeated contacts, upstream and downstream shorts, one pass-device short, protection recovery, and PCM coordination. Obtain measured pack impedance, clamp behavior and pulse limits. |
| **P0-D** Pack, charge and temperature | LP272247 catalogue form lacks NTC; body and order-specific data differ. The legacy Jauch rework relies on temperature circuit attachment and charger behavior across USB states. Nordic’s default warm region extends above the LiPol charging limit. | **Blocked by missing information.** Reviewed the manufacturer LP272247 drawing and Nordic/TI charger limits. The LP272247 remains an inert gauge. The reference Jauch wiring and temperature circuit remain tied to the legacy electrical test design. | Supplier-controlled final drawing, connector polarity, NTC curve and attachment, aged dimensions, pack/PCM/DCR limits, sample and lot documentation. Verify watchdog/reset, bootloader, USB transitions, NTC open/short/detach and communications faults with hardware-enforced bounds. |
| **P0-E** Battery packaging | The earlier shallow depth rounded the calculated stack up by a few hundredths of a millimetre. Component-free horizontal placement helps, but the 0.03 mm spare reserve left no credible allowance for a later stack revision. | **Implemented but not fully verified.** Increased the fixed recess depth by 0.45 mm, added a minimum extra-air gate, covered the lead-exit pocket and regenerated both STEP/STL gauges, sections and clearance maps. The deep Jauch case remains the electrical reference. | Verify finished pack, sensor and lead profile, loaded feet, case/PCB flex, local floor and wall thickness, strain relief and full gasket movement with maximum inert gauges. Repeat the CAD checks against the eventual integrated PCB. |
| **OFF consumption** | All three resistor-bias paths sit upstream of the switch. The battery still powers those paths while RAW is isolated. | **Not resolved.** Nominal 152.4 µA confirmed in SPICE. No OFF-current reduction is attributed to the jack removal. | Demonstrate ≤10 µA per half where compatible with safety. Use a bidirectional mechanical break upstream of all system/guard bias in the integrated design, if the switch and sense paths pass electrical and layout review. Measure assembled leakage and pack self-discharge separately. |

The seam, USB opening, switch/encoder positions, key matrix and gasket lands
are checked against regenerated files. The retained module’s underside SWD
pads provide service without adding a carrier header.
[Module bootloader](https://nicekeyboards.com/docs/nice-nano/getting-started/) ·
[Module SWD](https://nicekeyboards.com/docs/nice-nano/troubleshooting/)

## Architecture decisions and trade-offs

| Candidate | Charge path and USB | Size, work and disposition |
| --- | --- | --- |
| Unmodified nice!nano v2 | Native USB, BLE and UF2 support. The stock module shares BAT/RAW with its internal charger. Adding an external charger directly would put two chargers on the same node. Stock charge-window/temperature behavior would require vendor approval for the exact pack. | Familiar module and easiest USB/BLE reference. Roughly 34.1 × 18.3 mm module envelope, 3.2 mm module height and 4.5–5.0 mm socket stack. A retailer lists $25 per module. Use the module on battery-free fixtures where useful. [Module wiring](https://nicekeyboards.com/docs/nice-nano/pinout-schematic/) · [Module listing](https://typeractive.xyz/products/nice-nano) |
| Reworked nice!nano plus discrete carrier guard | BQ24079 hardware regulates 4.059–4.141 V and supports the strapped USB100 mode. Remote TMP390 plus a MOSFET inhibit chain handles temperature on the reference design. The fitted switch disconnects RAW; USB can run either half. USB suspend and the thermal fault sequence are open. | The implemented v0.6.8 board has 60 footprints per half including tooling and fiducials, down from 61. Jack and cable procurement, through-hole assembly and case machining operations disappear. All existing charger/harness rework remains. [TI BQ24079](https://www.ti.com/lit/ds/symlink/bq24079.pdf) · [Reference BOM and cost](../pcb/BOM_ORDER.md) |
| Raytac plus TI BQ25185 | Standalone charger with hardware NTC and roughly 4 µA typical battery quiescent current under its stated conditions. ILIM/VSET couples charge voltage and input limits; the supported 4.1 V setting needs separate consideration of a USB host power limit and suspend. Requires a regulated MCU supply and independent battery polarity protection. | Small 2 × 2 mm WSON charger. Useful fallback if the USB input and pack thermal window can be met with a simpler implementation. The input configuration does not resolve reverse insertion. [TI BQ25185 Rev. B, Table 6-1](https://www.ti.com/lit/ds/symlink/bq25185.pdf) |
| **Raytac MDBT50Q-1MV2 plus Nordic nPM1304-QEAA-R** | Native nRF52840 USB data and BLE, USB-C current sensing and power path in the PMIC, NTC sensing, one buck for the module and SWD recovery. Charger enable resets clear. 100 mA battery-fed system envelope must cover USB-free peak, cold sag and startup, independently of PMIC fault thresholds. Requires upstream reverse isolation and protected pack. | 15.5 × 10.5 × 2.05 mm radio plus 5 × 5 mm QFN PMIC. Those bodies occupy about 188 mm² before decoupling, antenna keepout, power parts, port and test pads. Measured routing area and assembly cost await placement. PCBA could remove both charger swaps, jumper wires and sense splices, at the cost of a board port and loss of socketed controller replaceability. A distributor lists the PMIC at roughly $3 in single quantities and $2.52 at 10. Radio and pack quotes are open. [Raytac approval sheet](https://www.raytac.com/tw/download/index.php?index_id=24) · [Nordic overview](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/product_overview.html) · [PMIC distributor listing](https://www.digikey.com/en/products/detail/nordic-semiconductor-asa/NPM1304-QEAA-R/27258997) |

Select the Nordic option for the next integrated bench article because it
has native USB-C input-current management, independent charger enable and
compatible radio firmware architecture. Keep a separate physical switch and
external protection. Avoid pack sense-splice rework by specifying the
correctly polarized factory leads and a factory thermistor. The pinned
Zephyr 3.5 workspace has no nPM1304 binding. Current upstream Zephyr does.
A ZMK/Zephyr upgrade or a bounded driver backport and board port is required.
Budget the USB transceiver separately from the PMIC. Its specified typical
1.8 mA suspend current excludes VBUSOUT and leaves little room under a
2.5 mA USB suspend budget. The bootloader also needs to enforce the input
and suspend budget with USB present. A default-disabled charger helps at
power-on. A host reset with the PMIC still powered is a different state.
[Zephyr charger binding](https://docs.zephyrproject.org/latest/build/dts/api/bindings/sensor/nordic%2Cnpm1304-charger.html) ·
[Nordic USB regulator](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/vbusin.html)

Use provisional characterization targets of 4.10 V and 46 mA charge with
10% termination. The LP272247 drawing specifies 260 mAh minimum and
3.7 V nominal, 4.2 V ±50 mV charge voltage, 130 mA maximum charge, 260 mA
continuous discharge, 2.75 V cutoff, 0 to 45 °C charging and −20 to +60 °C discharging. The drawing
reports <200 mΩ impedance. Characterize dynamic DC impedance at cold and
end of life independently. Its minimum PCM overvoltage threshold is 4.225 V. Lower charge voltage reduces
capacity and increases margin to this threshold. Verify capacity at the
lower endpoint and clamp the permitted voltage, current and NTC window
for reset/startup and persistent host faults. Charger enable must follow
read-back of limits, with a hardware enable/watchdog strategy as required
for host reset and lost I²C. Determine the thermistor guardband from its
tolerance, attachment and delay. Evaluate the undetected detached-sensor
case. Obtain certificates and UN 38.3 documentation for the exact ordered
configuration and confirm lead tolerance and ageing with the pack vendor.
[LiPol drawing](https://www.lipobatteries.net/wp-content/uploads/2022/02/LP272247_3.7V_260mAh.pdf) ·
[Nordic charger registers](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/charger.html)

Reject a load-only single FET on the shared path. It cannot establish safe
charging and discharge under USB prebias. The comparator/NAND alternative
has uncertain gate-off margin. The untouched LTC4368-1 screen showed
−1.35 V at VBAT in the adverse case, over 10 A in a nominal USB-powered
reverse case, prebias recovery failure and about 81 µA typical enabled
controller draw. These findings exclude it from the selected carrier in
its present form. Keying, incoming polarity inspection and pack PCM
should complement a circuit that also blocks wrong-wire variants. A PCM
with a 2–2.5 A, 8–16 ms trip cannot be credited for a microsecond fault
without a measured pulse envelope. The TI BQ25155 and ADI LTC4079
were also screened. Their BAT negative absolute limits are −0.3 V.
Neither can accept a reversed 1S pack directly.
[TI BQ25155 ratings](https://www.ti.com/lit/ds/symlink/bq25155.pdf#page=8) ·
[ADI LTC4079 ratings](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4079.pdf#page=2) ·
[Analog Devices charger reverse-protection analysis](https://www.analog.com/en/resources/app-notes/an-171.html) ·
[LTC4368 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4368.pdf) ·
[Breaker experiment](battery-breaker.md)

## Mechanical stack and power budget

Both LP272247 mock-ups place the pack under bare PCB. Maximum PCB thickness
of 1.32 mm and 0.40 mm downward travel set the ceiling at −1.72 mm. Against
the fixed −6.75 mm floor this gives 5.03 mm cavity height. Subtract the
3.20 mm gauge, 0.30 mm provisional expansion, 0.25 mm total insulation,
0.20 mm adhesive and 0.25 mm adverse dimensional stack. The remaining air
is 0.83 mm, including the 0.35 mm minimum air allowance and 0.48 mm spare.
The new gate requires at least 0.45 mm spare. The supplier drawing shows up
to 3.0 mm body thickness. The 3.20 mm gauge and 0.30 mm expansion reserve
are design assumptions for supplier reconciliation. The geometric pack-plus-
expansion ceiling is 3.53 mm if retaining the full new reserve. The PCB is the
limiting obstacle. The nearest screened component is 2.067 mm away in XY on
the left and 2.614 mm on the right. The nominal 1.70 mm floor/wall thickness
and gasket lands are preserved. Fixed foot landings were verified at Ø8 mm.
A modeled 2.50 mm compressed foot height holds the recess 0.40 mm above
the desk. The proposed package places keycaps 19.99 mm above the desk,
0.45 mm taller than the earlier shallow study and 3.35 mm lower than its
deep-case comparison.

Minimum floor-level wire paths are 67.96 mm left and 70.60 mm right,
before the rise, bend radius, strain relief and service loop. The catalogue
50 mm wiring is insufficient for this route. Obtain a finished drawing for
the 100 mm lead option with the factory NTC, confirm the nonconductive
barrier, and check leads clear switch solder joints through service and
loaded movement. No requirement depends on a loose thermistor or conductive
hardware touching the pouch.
[Case specification](case.md) · [CAD screen](../case/battery_clearance.py) ·
[LiPol drawing](https://www.lipobatteries.net/wp-content/uploads/2022/02/LP272247_3.7V_260mAh.pdf)

| Electrical state | Per-half reference budget at 3.7 V |
| --- | --- |
| Physical switch OFF, no USB | 152.4 µA simulated nominal board bias. 174.7 µA calculated at 4.2 V and −1% resistors before semiconductor and pack leakage. |
| Storage, pack disconnected | Board battery draw is zero at open connector. PCM and cell self-discharge apply separately. The current carrier has no ship state. Nordic quotes 370 nA typical for PMIC ship mode by itself. |
| Experimental deep sleep | 0.17–1.10 mA planning range, including held GPIO states. Deep sleep remains outside the default build until wake is qualified. |
| Disconnected standby | Baseline consists of protection, supply and any static pulls. Start with the 0.17–1.10 mA static planning range and add radio-on duty × active current, CPU retry/scan work and any indicator draw. Use the same provisional 38 mA no-USB peak bench envelope until measured. Reserve separate left scanning and right advertising rows during characterization. |
| BLE connected idle | Estimated 0.72 mA left, 0.55 mA right, including typical held encoder signals. |
| Normal typing | Estimated 1.14 mA left, 0.85 mA right. Sustained typing estimate 2.74/2.03 mA. |
| Encoder activity | Each closed pull adds approximately 0.21–0.30 mA at 3.3 V. Up to about 0.9 mA for A/B and push held together before radio/transient activity. |
| USB connected | 100 mA-mode charger input allocation plus USB-side demand outside the charger. Check startup, configured, suspend and resume with a USB power analyzer. |
| Charging | Reference 0–100 mA planning ceiling with USB100 and load sharing. Precharge approximately 9–14 mA via ISET. Integrated candidate starts characterization at 46 mA. Verify actual limits with exact pack and both OFF/ON switch states. |

The estimate includes the internal VDDH battery readout, a 20 µA
controller/supply idle allowance and GPIO loads from the reference budget.
No permanent sense divider is fitted. Log actual regulator, indicator and
backfeed currents independently. The mixed-use model of 2 h typical typing,
6 h connected idle and 16 h OFF, applying 0.88 × 0.80 × 0.90 usable-capacity
factors and 0.05% of nominal capacity/day shelf loss, gives about 17/21 days
left/right for the 250 mAh reference pack. A 260 mAh sensitivity case
with protection reduced to 8 µA and the same state loads gives about
29/40 days. These are planning estimates. No new hardware was measured.
[Reference current model](remediation-v0.6.6.md#operating-budget) ·
[Nordic PMIC current table](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/product_overview.html)

## Digital verification

| Command or check | Result |
| --- | --- |
| Baseline `python3 hardware/release_candidate.py --static` | Spec/keymap/print hash checks passed. The v0.6.6 working-design CAM digest was stale at the starting revision. The original artifacts are retained in history. |
| Baseline `python3 -u tests/fresh_kicad_checks.py /Applications/KiCad/KiCad.app/Contents/SharedSupport` | The restricted launch aborted in PCB DRC. Repeated from a disposable archive of `741fab638fa7` with working KiCad access. Both halves passed with 145 matching pins, 52 exported schematic nets, 50 exact DRC waivers and four spare-node ERC warnings per half. |
| `node_modules/.bin/ergogen -d hardware/layout/ergogen/config.yaml -o out/p0-ergogen` | Board DXF byte-identical; the committed points retain their existing YAML formatting with the two unused helper records removed. |
| `python3 hardware/pcb/generators/gen_schematic.py` and `python3 hardware/pcb/generators/gen_pcb.py` | Both schematics, boards and netlists regenerated. Each board has 253 pads and matches 141 pin assignments on 51 nets exported independently from the schematic. The PCB generator now checks staged boards against the staged netlist and installs both artifacts together. |
| Revised `tests/fresh_kicad_checks.py`, `hardware/pcb/make_release.py --working-tree` and `hardware/release_candidate.py --static` | Both halves verified with exact 49 W1 footprint waivers and four spare-node ERC warnings per half. KiCad Fontconfig cache warning on macOS. CAM includes 11 Gerbers, job, split drills, placement, BOM, stencil and reports. |
| `python3 hardware/pcb/generators/check_board.py --self-test`, `python3 hardware/pcb/generators/audit_silk.py` and `python3 hardware/plate/gen_plate.py --check` | Placement, frame, drill-to-cutout, polarity silk, outline mirror, exact D0/D1 isolation and plate windows checked. The plate still has 21 switch cuts, one encoder opening and eight gasket tabs per half. |
| CAD checks in [case guide](../case/README.md), `battery_clearance.py out/p0-battery` and `check_component_fit.py` | STEP/STL, plug bores, closed seams, mirrors and reference and mock-up component sweeps checked. The flat-floor gauge and untrimmed switch leads are retained negative controls. The JST fit uses KiCad 10.0.6’s SHA-256-pinned STEP. |
| `bash firmware/build_candidate.sh out/layout42/zmk out/p0-firmware-final --working-tree` with pinned workspace and GNU Arm 13.2 | All eight per-half UF2 images and settings reset built and matched the baseline SHA-256 list. Existing Zephyr deprecated GPREGRET and ELF RWX-segment warnings remain. |
| `python3 tests/power_bias_checks.py --spice-models DMP1045U.lib DMN2004K.lib --reverse-diagnostics` | At +60 °C both original reverse-skew tests still abort. The runner exits nonzero and keeps all scenarios. Gear and trapezoidal reruns, convergence tolerances, 20–500 nH series lead screening and slower reverse edges did not close the vendor-model instability. Failure occurs at nonlinear model elements in Q1/Q4 during the step. The model has no independently validated PMIC fault clamp or PCM dynamic model. |
| `python3 tests/battery_breaker_checks.py --accept --compare DMP1045U.lib` | Existing breaker experiment rejected on VBAT excursion, prebiased reconnection, enabled IQ and missing SOA/pulse evidence. The test uses behavioral parts and does not prove circuit survival. |

At +25 °C the original-reference reverse pulse reproduces with a 0.35 Ω
source model, 4.7 µF RAW capacitance, 1 µs programmed reversal and a
limited 4.141 V charger source. The extra diagnostic reports duration
above the pack's 260 mA continuous rating as a pulse descriptor.
The energy column is calculated in the modeled 0.35 Ω source resistance
over the first 100 µs. It does not establish cell energy absorption or
FET SOA. Peak terminal excursions occurred at different instants.
Vendor models and original limits are in the [reference analysis](remediation-v0.6.6.md).

| Case, +25 °C | Peak | Time above 260 mA | First 100 µs I²t | Source resistance energy | RAW min |
| --- | ---: | ---: | ---: | ---: | ---: |
| Power terminal reverses before sense release, USB attached | 3.75 A | 13.34 µs | 33.50 × 10⁻⁶ A²s | 11.7 µJ | 0.487 V |
| Sense released 0.50 ms before power terminal reversal, USB attached | 2.06 A | 24.32 µs | 22.65 × 10⁻⁶ A²s | 7.93 µJ | 0.208 V |
| Power terminal reverses before sense release, USB absent | 3.63 A | 11.56 µs | 29.68 × 10⁻⁶ A²s | 10.4 µJ | 0.326 V |

The USB/late-sense case retained approximately −3.84 V minimum Q1 VGS
and reached −6.04 V minimum Q1 VDS. Earlier sense release reduced the
peak and gate excursion, yet the pulse lasted longer and lowered RAW
further. This supports the need for a qualified disconnect across
sequencing and prebias, in addition to a correctly wired connector.
Component stress closure needs coincident VDS, VGS and current
waveforms, transient thermal impedance and pack limits.

### Independent review and negative controls

Compared footprint coordinates and rotations against the starting boards. Only
the jack was removed. All remaining placements, including tooling and
fiducials, matched. Injected a track on the isolated D1 net in a disposable
copy of each board. The board gate rejected both copies. Independently
summed the vertical dimensions and tested the preceding −6.30 mm pocket
against the new reserve. It failed on both sides. The committed 5.00 mm
untrimmed switch-lead control also failed on all six pins. These checks
complement the CAM, ERC and DRC results.

Reviewed charge enable at host reset, open/short and detached temperature
sensors, USB charger prebias with pack removal, reverse polarity across
contact order, and pack terminal bias in the OFF state. The legacy static
qualification hold remains warranted. The SPICE model still lacks a validated
current-limited switch replay and the integrated charger/pack fault models.
No powered sample or closed-case RF range was measured.

## Physical qualification and release gates

Use rated protected bench fixtures and documented current/energy limits. Start
with two bare unpowered coupons or carriers on a nonconductive surface.
Record build and component lots, polarity at the mating pins, solder joint
projections and continuity. Use a USB power analyzer, fused/current-limited
USB source, current-limited bidirectional battery simulator able to absorb
charge, a scope with differential probes and calibrated low-resistance current
sense, temperature chamber and isolated thermistor simulator. Use an inert
pack gauge, depth indicator, straightedge and force gauge for loaded fit.
Keep live lithium batteries out of all intentional electrical fault tests.

1. **Ordering prototype PCBs.** Independently audit the integrated schematic,
   manufacturer pinouts and land patterns, ground continuity, rail decoupling,
   USB-C CC routing and ESD, antenna keepouts and final BOM. Close the pack
   sourcing, reverse-protection architecture, encoder, battery mechanical and
   USB path blockers in the register. Agree to a build scope, label and hash
   the exact PCB/CAM, then approve a matched pair and associated coupons.
2. **Controlled powered bring-up.** Start with pack absent and current-limited
   USB. Check rails, thermal rise, USB enumeration, suspend/resume, UF2 and
   SWD. Select simulator voltage within the procured pack range. Exercise
   USB absent/present, pack absence, normal attach and removal, OFF/ON, dead
   pack recovery, interrupted contact and charge/discharge transitions.
   Replay reversed polarity, contact bounce, downstream faults and selected
   single faults with restricted fixture energy. Characterize inrush and log
   simultaneous terminal stress against component SOA and the approved pack
   pulse envelope. Test temperature corners, open/short/missing sensor,
   detach and sensor-to-pouch lag. Check reset with retained PMIC power,
   bootloader, I²C loss and USB toggling. Pass only when charging stays
   within supplier limits under every state and faults clear safely.
3. **Complete engineering samples.** Confirm the exact protected pack,
   polarity, supplier expansion, insulation and sensor assembly. Fit a
   worst-case dummy on both sides. Sweep suspension through at least
   0.40 mm downward travel under key, thumb and switch-service loads. Verify
   the floor/walls, compressed foot height, retention, no abrasion or pouch
   compression, and enough wire slack. Confirm switch, USB and encoder
   access and the 14.7 N loaded straight-pull criterion. After gate approval,
   use supervised normal charging for actual temperature and capacity.
4. **Pilot production.** Measure sleep/advertising/connected/typing/encoder
   and OFF modes on both halves, including asymmetric battery depletion and
   wake. Measure shared charging and USB draw with the host types of
   interest. Log closed-case BLE and USB event parity, dropout/reconnect,
   range, latency and per-detent counts with the full OS/keymap matrix.
   Establish pack incoming inspection, fixture repeatability, rework policy,
   case loading and sampling across lots before approving the pilot.
5. **Commercial distribution.** Close product safety, EMC/radio, pack
   traceability and transport, regional documentation and product lifecycle.
   Obtain the exact pack UN 38.3 test summary and appropriate route-specific
   compliance evidence. Confirm labels, servicing, support and sign-off.
   [UNECE testing and transport guidance](https://unece.org/transport/dangerous-goods/rev8-files)

Use the [first-article procedure](first-article.md) for the reference
hardware and [qualification register](qualification.json) for the formal
holds. The digital work confirms geometry, connectivity and build
consistency. It leaves electrical fault survival, charging safety, pack
fitness, mechanical durability and radio/USB behavior to physical qualification.
