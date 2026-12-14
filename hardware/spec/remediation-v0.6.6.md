# v0.6.6 battery and power engineering record

Historical engineering record. The [v0.6.8 handover](remediation-v0.6.8.md)
records the active candidate and qualification status.

Historical engineering record. See the [current hardware specification](hardware.md)
for the designated pack and release holds.

The local working tree contained v0.6.4 boards and a separate v0.6.5 review
archive. The v0.6.5 type 45 encoder, internal GPIO pulls, screw-retained knob
and PPTC were incorporated into the working sources and regenerated.
The carrier keeps the v0.6.5 charger and harness topology. Its protection
bias is lower. The LiPol and GlobTek shallow tubs are complete inert-fit CAD
candidates. The powered low-profile configuration remains open.
[Current specification](hardware.md) · [Assembly guide](assembly.md)

## Battery decision and packaging

| Candidate | Verified supplier information | Disposition |
| --- | --- | --- |
| LiPol LP272247 | 260 mAh minimum, 3.7 V, 4.20 V ±50 mV, 130 mA charge, 260 mA continuous discharge and 0–45 °C charge range. PCM trips are specified separately. The drawing shows 48 × 22.5 × 3.0 mm maximum. Another manufacturer listing gives 3.2 mm. The supplier advertises five-unit samples and 50 or 100 mm lead options. | Preferred. Proceed with the 3.2 mm inert gauge and seek the order-specific wrapped/aged drawing, connector polarity, model-level certificates, and a 100 mm factory lead option. Ask whether the factory NTC variant changes the dimensions. [Product](https://li-polymer-battery.com/rechargeable-lithium-ion-polymer-battery-lp272247-3-7v-260mah-0-962wh-battery-with-jst-shr-02v-s-b-connector/) · [Drawing](https://www.lipobatteries.net/wp-content/uploads/2022/02/LP272247_3.7V_260mAh.pdf) · [Alternate thickness listing](https://www.lipobatteries.net/hot-selling-lipo-battery/3-7v-rechargeable-hot-selling-lipo-batteries-lp272247-260mah/) |
| GlobTek BL0105F2635161S1PCAT | 105 mAh, 3.7 V, 4.2 V, 50 mA standard and 105 mA maximum charge, 105 mA discharge, 0–45 °C charge range and <500 mΩ listed impedance. Rev K1 lists IEC/EN 62133, UL 2054 and UN 38.3. UL 1642 applies to the cell. The pack has no charger NTC. DigiKey listed single-unit stock and ground-only shipping in the US. | Compact fallback. Confirm product compliance documents, exact protected-pack dimensions after cycling and the DF65 polarity drawing. The regular 100 mA charger configuration leaves too little margin to select it without a 50 mA-class charge/current qualification. [Drawing](https://www.globtek.com/pdf/manual-datasheets/BL0105F2635161S1PCAT.pdf) · [DigiKey](https://www.digikey.com/en/products/detail/globtek-inc/BL0105F2635161S1PCAT/10187616) |

The LiPol's 0.40 mm additional modeled protrusion buys 2.48× nominal
capacity and leaves more charge and operating headroom. The 50 mm
standard lead falls short of the measured plan route before adding the
edge bend and connector service loop. Both packs need either the
specified longer factory lead or a future header nearer the exit.
The older Jauch 246502 and 246497 fit results apply to the old bay. A
fully flat package under the bare PCB needs 1.88 mm or less before a new
expansion reserve. The 1.70 mm nominal PowerStream cell still needs a
finished, protected and aged drawing. Distribution across parallel cells
adds harness and pack qualification work and is lower priority.
[PowerStream catalogue](https://www.powerstream.com/thin-lithium-ion.htm)

### Geometry at full travel

The layout runs a 0.5 mm XY map across the full tub using the generated
case, the actual placed PCB outline and pads, installed VRML Choc envelopes
and bounded diode, connector, switch and encoder joints. Component XY
margins include 0.40 mm permitted travel and 0.25 mm registration reserve.
The map is a tessellated screen. The final mirror placements were checked
against exact CAD tub solids and conservative moving-component projections.
The section views come from the actual tub and pack STEP models.

| Height above the surrounding interior floor | Largest axis-aligned rectangle, Left | Right |
| --- | ---: | ---: |
| 1.00 mm | 60.0 × 32.0 mm | 59.0 × 31.5 mm |
| 1.80–2.93 mm | 59.0 × 29.0 mm | 51.0 × 30.0 mm |
| 3.40–4.00 mm | 1.0 × 7.0 mm | 1.0 × 7.0 mm |

The blank PCB above the selected bay moves from an underside of −1.32 mm
at rest to −1.72 mm at full travel. The nominal interior floor is −4.65 mm.
The deep reference packs sit under joints at −4.05 mm after travel.
The full travel vertical room over the proposed LiPol or GlobTek bay
without a recess is 2.93 mm. This is the improvement from moving the pack
out from under the joints. Moving diodes or power parts has little effect
in this particular bay. Moving the controller and its sockets would free
service area by the USB side, but would still require a cover and antenna
check for any upper-side pouch placement.

| At rest on desk | v0.6.5 Jauch reference | LiPol gauge | GlobTek gauge |
| --- | ---: | ---: | ---: |
| Pack bound used in CAD, L × W × H | 32 × 20.5 × 5.40 mm aged | 48 × 22.5 × 3.20 mm plus assumed expansion | 37 × 16.5 × 2.80 mm plus assumed expansion |
| Floor surface below PCB top | 10.50 mm | 6.30 mm | 5.90 mm |
| External protrusion below normal underside | 5.85 mm | 1.65 mm | 1.25 mm |
| Minimum support below normal underside | 5.85 mm | 2.05 mm nominal compressed feet | 1.65 mm nominal compressed feet |
| Keycap peak, 11.14 mm above PCB | 23.34 mm | 19.54 mm | 19.14 mm |
| Knob peak, 18.30 mm above PCB | 30.50 mm | 26.70 mm | 26.30 mm |
| Footprint center Left / Right | (98, 28) / (221.5, 28) | (56, −18.5) / (263.5, −18.5) | Same as LiPol |

The final mirror placement is −15° on Left and 195° on Right with the lead
end facing inward. The shallow models keep 1.70 mm nominal floor and
walls, including the short lead-end recess. The nearest moving parts in XY
are the left D_L14 and right SW_R14, outside the LiPol pocket by at least
2.07 mm after the model margins. The mapped floor-level lead corridors are
about 68–71 mm for LiPol and 72 mm for GlobTek to the edge beside the
nominal JST row. The vertical bend, final connector turn, strain relief and
bend radius need an assembled fixture. The map checks a 2.8 mm wide,
1.1 mm high flat bundle and does not qualify the six-wire legacy loom.

The historical 0.70 mm had no component-level tolerance allocation.
Here it is reserved as 0.125 mm insulation on each side, 0.20 mm adhesive
and 0.25 mm adverse vertical floor/installation tolerance. The separate
0.35 mm is free clearance after tolerance and expansion. A further
0.30 mm is a **provisional** expansion allowance until the exact suppliers
confirm the aged envelopes. LiPol's digital worst-case residual air is
4.58 − (3.20 + 0.30 + 0.25 + 0.20 + 0.25) = **0.38 mm**. GlobTek gives
4.18 − (2.80 + 0.30 + 0.25 + 0.20 + 0.25) = **0.38 mm**.
With 0.30 mm adverse vertical manufacturing error, both retain 0.33 mm.
Any additional supplier expansion reduces air one for one. A flat tub
overlaps each gauge in CAD and serves as the negative control.

The wall and floor volume checks keep continuous, full nominal
thickness. Leaving the same thickness preserves local section stiffness.
The bigger unsupported floor patch can still deflect more, so verify
material, flatness and deflection on a printed tub and measure the
compressed feet with loading. The foot allowance leaves 0.40 mm nominal
stand-off from the recess. Desk use must never put load into the pouch
or lead seam.

## Electrical changes and remaining architecture

The 10 kΩ, 10 kΩ and 4.7 kΩ legacy network drew 1,493.6 µA at 3.7 V
with 1 kΩ in series with PACK_ID. All three paths precede the slide
switch. The 100 kΩ, 100 kΩ and 47 kΩ network calculates **152.4 µA** at
3.7 V and **174.7 µA** at 4.2 V with adverse 1% resistance, before leakage.
It has essentially the same bias with the switch ON or OFF. The gate
capacitor changed from 22 nF to 1 nF C0G to limit the extra turn-off time.
With a typical combined 2.71 nF PMOS input capacitance, the simple RC
approximation changes from 116 to 174 µs. Gate charge, Miller coupling,
thresholds, pack impedance and connector sequence dominate the transient
waveforms. At 25 °C the 100 kΩ sense pull-down sees approximately 0.1 V
from 1 µA leakage, while 1 µA into the 47 kΩ return shifts its gate by 47 mV.
These bounds need repetition across the device and temperature range.
[PMOS characteristics](https://www.diodes.com/part/view/DMP1045U?BackID=8360)
· [NMOS characteristics](https://www.diodes.com/datasheet/download/DMN2004K.pdf)

Ngspice with vendor FET models gives 1,493.3 µA before and 152.4 µA after at
25 °C with the switch OFF. It uses a 0.35 Ω simulated pack, 0.65 Ω PPTC,
4.7 µF RAW capacitance and a limited 4.141 V/100 mA charger model. The
roughest nominal reverse test retains the positive sense for 0.5 ms
after the power reverses. RAW falls to about 0.49 V and the terminal
pulse peaks at 3.75 A, with 3.35 × 10⁻⁵ A²s over the first 100 µs.
The prior values were 0.46 V, 3.80 A and 3.38 × 10⁻⁵ A²s.
At −10 °C the prototype peak is 3.80 A and the 60 °C vendor-model
transient fails numerical integration. A separate experiment moving the
switch to the pack return was rejected after it modeled over 5.4 A with
USB present and reverse polarity. The <10 µA protection budget and safe
contact-sequence qualification are open.

The retained PPTC holds 200 mA at 20 °C, around 140 mA at 60 °C and trips
at 420 mA under the nominal rating conditions. Its 0.65–2.6 Ω initial
minimum / post-trip maximum range implies 26–104 mV at 40 mA. The 8 A
trip datum and thermal derating cannot bound clearing at a 105 mAh
pack's operating limits. LiPol gives 2–2.5 A PCM current detection with
8–16 ms delay. The simulated pulse is shorter than that delay. Assess
dissipation, body-diode and MOSFET SOA and pack pulse limits independently.
A PCM upstream of the PPTC protects wiring shorts only to the extent
of the pack's actual current and timing limits. Use a limited simulator
to exercise reverse insertion, disconnected/shorted temperature sense,
battery removal, USB sequencing and protection failures.
[PPTC data](https://www.mouser.com/datasheet/2/240/Littelfuse_PTC_1206L_Datasheet_pdf-2956225.pdf)

| Architecture | Disposition |
| --- | --- |
| Stock nice!nano, external charger | Same native USB, ZMK and service interface. Its RAW exposes the existing BAT path and stock charger, so the carrier cannot simply parallel an external charger. A separate power/data path or documented disable interface is required. [Module documentation](https://nicekeyboards.com/docs/nice-nano/) |
| Retained nice!nano, BQ24079 | Host parity and current PCB packaging retained. USB100 and 4.059–4.141 V are suitable for a lower-stress LiPol charge window. The supported ISET range makes a characterized 50 mA setting impractical. Module rework and temperature harness remain major labour and sourcing costs. [TI data](https://www.ti.com/lit/ds/symlink/bq24079.pdf) |
| Carrier BQ25185 + nRF52840 radio module | Affordable standalone power path with 4 µA typical battery mode. The 4.1 V option ties to higher input-current settings. A separate input budget/suspend path is required. Adjust the NTC window for the exact pack using the open/short limits. [TI data](https://www.ti.com/lit/ds/symlink/bq25185.pdf) |
| Carrier BQ25180 + nRF52840 radio module | Can select ~50 mA, 4.1 V and 50 mA USB input through I²C. Reset enables charging at 4.2 V and 10 mA and restores factory input/current options. A hardware startup/suspend strategy must bound all resets and bootloader cases. [TI data](https://www.ti.com/lit/ds/symlink/bq25180.pdf) |
| Raytac MDBT50Q nRF52840 module + nPM1304 on carrier | Preferred for the integrated follow-on. The module uses native USB and BLE and permits a ZMK board port with SWD recovery. The stocked PMIC integrates USB-C current supervision, independent power path, regulators and NTC. Candidate programming is 4.10 V plus ~46–50 mA after tolerance, with 100 mA USB enumeration limits. Qualify reset/USB suspend, the 100 mA battery rail, a default-off charger at boot, independent reverse-input and output fault limiting, and NTC behavior. A module removes manual charger work and fits on top within the current controller window. RF clearance and toolchain changes need a fresh PCB design. [Raytac documentation](https://www.raytac.com/document/) · [Nordic nPM1304](https://www.nordicsemi.com/Products/nPM1304) · [DigiKey PMIC](https://www.digikey.com/en/products/detail/nordic-semiconductor-asa/NPM1304-QEAA-R/27258997) |

A simple load-only P-channel polarity guard is unsuitable for the shared
charge/discharge path. A charger can sustain reverse current through the
pass device. The charger-aware two-PMOS reference also has an attach
latch case. A two-wire design should be tested with both sources active
and a disconnected or UV-tripped PCM. The LTC4368-1 integrates fault
detection and symmetric breaker thresholds and can bound both directions,
but draws about 80 µA typical before external bias and comes with a cost
and availability penalty. Its discharge/recovery thresholds also need
checking with the exact pack. [Charger reverse protection analysis](https://www.analog.com/en/resources/app-notes/an-171.html)
· [LTC4368 data](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4368.pdf)

### Operating budget

Per-half modeled battery current in mA at 3.7 V. Use these numbers to size
experiments, with the radio duties and idle currents as assumptions.
For active states the 3 V load is converted using about 85% effective
regulator efficiency (factor 0.95). The 20 µA carrier/module idle allowance
uses the module seller's quiescent spec and includes the BAT/monitoring
baseline as a planning input. It is not an empirical measurement of this
reworked module. The monitor reads VDDH without a permanent external divider.
Current through each closed encoder pull is 0.21–0.30 mA at 3.3 V.
The worst bound for three closed pulls is under 0.99 mA at 3.6 V. The
matrix bound reserves up to four 0.30 mA row pulls.
[Nordic SoC current specification](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/keyfeatures_html5.html)
· [Module listing](https://typeractive.xyz/products/nice-nano)

| State | SoC, radio, matrix and encoder assumption | Left | Right |
| --- | --- | ---: | ---: |
| OFF | Protection only, plus pack PCM and self-discharge | 0.152 | 0.152 |
| Experimental deep sleep | Radio off, ~0.02–0.04 mA module and leakage, up to ~0.90 mA held GPIO inputs if pulls persist | 0.17–1.10 | 0.17–1.10 |
| Connected idle | Radio+CPU ~0.30 / 0.13, matrix ~0.01, encoder mean 0.25, idle power and protection as above | 0.72 | 0.55 |
| Typical typing | Radio+CPU ~0.65 / 0.36, matrix ~0.12 / 0.10, encoder 0.25, plus idle and protection | 1.14 | 0.85 |
| Sustained typing | Radio+CPU ~1.9 / 1.25, matrix ~0.45 / 0.35, encoder ~0.35, plus idle and protection | 2.74 | 2.03 |
| Simultaneous activity | CPU 3.33, radio TX 4.8, pulls 2.2, other logic/sampling 1.0, possible indicator 3 | ~14 | ~14 |
| USB attached | Both halves powered by own USB where attached, left HID and split BLE, with pack supplementation if needed | ≤100 mA VBUS charger input plus applicable USB-side overhead | Same |
| Charging | 0–100 mA existing USB100 sharing, precharge approx. 9–14 mA. USB indication and system load reduce available charge. | 100 max pack input | Same |

The peak excludes inrush and fault pulses, uses 0 dBm (the built default)
and includes overlap of CPU, TX and GPIO. Doubling the approximate 14 mA
estimate for active-current uncertainty and adding 10 mA for transients
gives a **38 mA provisional operating test envelope**. Measure normal peaks
to confirm <50 mA. The historical 100 mA was a design allowance and is
still the charger ceiling. At 40 mA a 0.50 Ω pack impedance would cost
20 mV, plus up to about 124 mV for a recovered PPTC, wiring and switches
using the design bounds. Pack dynamic DC resistance and cold sag need
measurement. A 50 mA nominal charger requires tolerance margin, input
allocation and termination checks. For nPM1304 a 46 mA initial setpoint
and a 5–10% termination setting are suitable evaluation settings independent
of the present hardware. Use the narrower pack temperature interval after
NTC tolerance, attachment error and sensor delay.

### Runtime estimates

Use 2 h/day of typical typing, 6 h connected idle and 16 h switched off.
Allow 88% of nominal capacity for 4.1 V charging and regulator/PCM cutoff,
80% aged capacity, and a 90% allowance for environmental spread and sag.
These assumptions leave 66.5 mAh of 105 mAh or 164.7 mAh of 260 mAh.
Add a planning shelf loss of 0.05% of nominal per day for PCM and
self-discharge. With the candidate bias the base daily loads are
approximately 9.03 mAh left and 7.43 mAh right before this shelf loss.

| Pack | Left estimate | Right estimate |
| --- | ---: | ---: |
| 105 mAh | ~7 days | ~9 days |
| 260 mAh | ~18 days | ~22 days |

For the same schedule and hypothetical cells at the historical protection
bias, add 32.2 mAh/day per half. The historical Jauch design comes to roughly
4 days at both halves in this comparison. Leaving both halves connected
overnight or holding an encoder contact in a different state can materially
change the result. This is an analytical usage model, with simulated
protection bias, supplier specifications and no Hojicha44 measurements.

## Evidence and closure

| Requirement | Status | Evidence or remaining work |
| --- | --- | --- |
| Preserve layout, encoders, knobs and suspension | Resolved and verified digitally | Retained positions, 42 switches and two presses, type 45 screw mount and 0.40 mm travel. Plate, PCB and interface fit gates. |
| Relocate the battery and substantially reduce thickness | Implemented but awaiting physical qualification | Both mirrored CAD mock-ups, .STEP sections, .STL, continuous raster and width/height lookup in the clearance JSON. Check floor variation, retention, compression, wire restraint and desk support. |
| Flat underside | Partially resolved | Current packs need 1.25–1.65 mm; flat negative control intersects both gauges. Only a qualified thinner pack or additional clear upper bay could close flatness. |
| BAT-01 / BAT-05 finish, lifetime allowance, pack identity | Partially resolved | LiPol selected for gauge and sourcing. Finished aged dimensions, protected-pack certificates and wiring confirmation remain supplier gates. |
| PWR-01 excess drain | Partially resolved | 89.8% lower simulated bias. Below-10 µA target and measured power/runtime remain open. |
| BAT-02 overcurrent / BAT-03 reverse and contact sequencing | Partially resolved | Resettable protection integrated and checked for routing. 3.8 A severe skew model and failed 60 °C transient prevent closure. Fault clearing and SOA require qualified limits and fixture evidence. |
| BAT-04 charger, thermal sensing and simplification | Unresolved | Preferred integrated option selected for follow-on. Carrier still uses BQ24079 rework, sense lead and remote TMP390. Startup and detachment tests remain open. |
| Preserve BLE, native USB, recovery and existing keymaps | Implemented but awaiting physical qualification | Four variants on both halves and settings-reset build. Verify real BLE, USB, reporting, encoder events, sleep and wake. |
| CI-03 checks and manufacturing outputs | Resolved and verified digitally | Fresh KiCad ERC/DRC, 145 pad/net assignments across 52 named nets per half, exact 50 DRC comparisons, CAM inventory, BOM/placement/stencil checks and artifact negative controls. Remote workflows prepared locally. |
| DOC-01 current docs and fabrication holds | Resolved and verified digitally | Current hardware and assembly guides, versioned local CAM/knob kit and qualification register. |
| CAD-01 STL reproducibility | Resolved and verified digitally | Tub mesh validation, legacy STEP checks and moved-vertex negative control. |
| PCB-01 stencil and socket BOM | Resolved and verified digitally | Diode-only flashes match exactly. Purchasing separates sockets and switches. |
| PCB-02 schematic, PCB and drill agreement | Resolved and verified digitally | Fresh net/pad check and plated/non-plated drill validation on both halves. |
| MEC-01 slide-switch lead interference | Implemented but awaiting physical qualification | Trim spec 3.25 mm and CAD fit. Stock 5.00 mm leads intersect both tub floors. |
| MEC-02 encoder seating and retention | Implemented but awaiting physical qualification | Type 45 footprint, plated slots, knob CAD and interface gauges. Confirm clip pull-out, solder fillets and full press. |
| MEC-03 USB and enclosure ports | Implemented but awaiting physical qualification | Zero sweep interference for the specified USB overmold and TRRS fixture. Check actual plugs and cycling. |
| MEC-04 switch clips and plate | Implemented but awaiting physical qualification | Generated plate fits and material coupon retained. Measure clip travel and retention on fabricated parts. |
| MEC-05 magnetic retention | Partially resolved | CAD web, polarity, pockets and coupons retained. The assembled closure force remains unmeasured. |
| MEC-06 gasket travel and structural fit | Implemented but awaiting physical qualification | The 0.40 mm digital travel reserve and all fixed geometry carried forward. Measure stop travel and structural integrity of actual assemblies. |
| ELEC-01 encoder contact rating | Implemented but awaiting physical qualification | Gold-contact Elma and internal pulls. Verify contact current, resting states, bounce and decoded event counts. |
| ELEC-02 optional TRRS | Implemented but awaiting physical qualification | UART off, ring2 unpowered, jack excluded by default. Physical service fit remains. |
| FW-01 split UART disabled | Resolved and verified digitally | BLE-only split and central USB HID in the built configs. |
| FW-02 deep sleep and recovery | Partially resolved | Experimental sleep configuration and wake-capable matrix/push nodes exist. Default remains disabled while dual-half recovery and first-event behavior are open. |
| FW-03 keymap behavior | Implemented but awaiting physical qualification | Eight per-half variant images plus settings reset built. Exercise the keymap and host recording matrix. |
| FW-04 RF and latency | Partially resolved | Copper/antenna clearance passed. Range, latency and closed-case performance remain physical tests. |
| CI-01 independent automation | Resolved and verified digitally | Local fresh runs plus negative controls. Updated remote jobs have no run result for this tree. |
| CI-02 Maker.js pin | Resolved and verified digitally | Existing 0.19.2 lockfile pin retained with passing static checks. |
| DOC-02 layout identity | Resolved and verified digitally | README explains the Hojicha44 namesake count and the 42 switches with two encoder pushes. |
| DOC-03 sourcing and assembly tiers | Partially resolved | Exact current carrier BOM and matching stencil/placement profiles. Supplier confirmation and replacement paths for the shallow packs remain open. |
| REL-01 durability and service | Unresolved | Repeat assembly and service tests on the actual candidate. Acoustic work is separately deferred. |
| COM-01 commercial qualification | Unresolved | Physical RF, safety and transport evidence and any approvals required for the final marketed configuration. |
| Gasket feel, acoustic and cosmetic optimisation | Explicitly deferred by project direction | Mechanical work retained the existing suspension and knob geometry. |

The carrier has **30 machine SMT parts per half**, down from 33 in
v0.6.4 after removing the three external encoder pulls. It matches the
v0.6.5 carrier count. The charger and sensing BOM and manual work remain
the same between v0.6.5 and v0.6.6. [Purchasing list and cost](../pcb/BOM_ORDER.md)

### Rebuild locally

Run from the repository root. Use the pinned CadQuery requirements and
KiCad 10.0.6. The first command below writes a fresh disposable KiCad design
and exports both halves to verify it. The working CAM package records
the fingerprint of the local inputs and its fabrication hold.

```sh
python3 tests/fresh_kicad_checks.py /Applications/KiCad/KiCad.app/Contents/SharedSupport
python3 hardware/pcb/make_release.py --working-tree
python3 hardware/release_candidate.py --static
python3 tests/power_bias_checks.py --spice-models DMP1045U.lib DMN2004K.lib
hardware/case/.venv/bin/python hardware/case/battery_clearance.py out/battery-remediation
```

The verified local outputs are in `hardware/pcb/releases/v0.6.6/` and
`out/battery-remediation/`. Clearance maps are `Left-clearance.svg` and
`Right-clearance.svg`. Section names are `<half>-<pack>-section.svg` and
matching tub/pack section STEPs. `firmware-current/firmware` holds the nine
local UF2s and their checksums. To reproduce those images with the existing
pinned west workspace and toolchain, pass `--working-tree` as the third
argument to `firmware/build_candidate.sh`.
[FET model files](https://www.diodes.com/spice/download/3691/DMP1045U%2B.spice.txt)
· [NMOS model file](https://www.diodes.com/spice/download/1740/DMN2004K.spice.txt)
