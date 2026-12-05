# v0.6.3 electrical remediation candidate

Historical engineering record. Use the [current hardware specification](hardware.md)
and [assembly guide](assembly.md) for the working design.

Start from `50f166ed8efc7ad07729dc35a3a50cf403406518`. This experimental
configuration requires controller rework and battery-harness qualification.
Do not connect a pack during carrier bring-up. The v0.6.2 artifacts and register
remain historical records.

| Component | Exact MPN | Reason for selection | Supporting specification |
| --- | --- | --- | --- |
| Encoder | Alps Alpine EC11E15244G1 | Retains 6 mm flat shaft, 20 mm actuator, 30 detents, 15 pulses and push switch | [Alps electrical ratings and drawings](https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/) |
| Encoder loads | Yageo RC0603FR-072K2L, three per half | 2.2 kΩ ±1%, 0.1 W footprint, separate load on each contact | [Yageo RC series](https://www.yageo.com/upload/media/product/productsearch/datasheet/rchip/PYu-RC_Group_51_RoHS_L_12.pdf) |
| Battery | Jauch LP502030JH+PCM+2 WIRES 50MM, 2464844 | 250 mAh minimum, 125 mA maximum charge, 250 mA maximum discharge, specified insulated dimensions | [Jauch pack drawing and specification](https://www.jauch.com/downloadfile/5bf52a1a232e7aaef7e84c3116561e20c/250mah_-_lp502030jh_1s1p_2_wire_50mm.pdf), [DigiKey 9560976](https://www.digikey.com/en/products/detail/jauch-quartz/LP502030JH-PCM-2-WIRES-50MM/9560976) |
| Controller | Genuine nice!nano v2, reworked per below | Retains established MCU, USB, pinout and bootloader | [Nice Keyboards drawing](https://nicekeyboards.com/docs/nice-nano/pinout-schematic/) |
| Charger | TI BQ24079RGTR | 4.059–4.141 V regulation, USB100 power path, TS remains active with open sensor | [TI BQ2407x datasheet](https://www.ti.com/lit/ds/symlink/bq24079.pdf) |
| Temperature switch | TI TMP390A2DRLR | Pouch-coupled independent hot and cold trips | [TI TMP390 datasheet](https://www.ti.com/lit/ds/symlink/tmp390.pdf) |
| Series protection | Littelfuse 0467.250NRHF | Fast one-time fuse, 250 mA, 32 V, 50 A interrupt | [Littelfuse 467 datasheet](https://www.littelfuse.com/assetdocs/fuse-467-datasheet?assetguid=4a59f034-1cca-460e-a5ba-e1e66247c76d) |
| Reverse polarity | 2× DMP1045U-7 and 2× DMN2004K-7 | Opposed body diodes with two independently qualified inputs | [ADI rechargeable battery topologies](https://www.analog.com/en/resources/app-notes/an-171.html), [PMOS](https://www.diodes.com/datasheet/download/DMP1045U.pdf), [NMOS](https://www.diodes.com/datasheet/download/DMN2004K.pdf) |

## Encoder and mechanical interface

The Alps waveform specifies alternate detents with both contacts OFF and both
ON. A/B are rated 1–10 mA resistive and the independent push switch lists a
500 µA minimum at 5 V DC and 200 mΩ maximum resistance after life. The Nordic
11–16 kΩ internal pull originally provided 0.206–0.300 mA at 3.3 V.
The external 2.2 kΩ resistors replace those pulls. The original GPIO assignment,
quadrature polarity, 60 deltas per revolution and 30 triggers per revolution
remain. The circuit adds no filter capacitor.

For a GPIO-rail acceptance range of 2.50–3.60 V, allowing 1% resistor
tolerance and a 100 Ω design allowance for phase contact and return
resistance, the minimum closed phase current is 2.50/(2222+100) =
1.077 mA. The maximum for any contact is 3.60/2178 = 1.653 mA.
At 100 Ω the low voltage is at most 0.044 times the rail, below Nordic's
0.3×VDD low-input limit. The open node follows VDD, above 0.7×VDD. The push
switch draws at least 1.125 mA using its documented 0.2 Ω limit. All three
closed draw at most 4.96 mA and dissipate at most 5.95 mW per pull-up.
The 100 Ω phase allowance is a design limit for qualification, since the
public sheet does not specify a guaranteed closed phase resistance.
Confirm the actual REG0 voltage and output-current budget with the installed
controller and firmware. Written Alps confirmation is required for the
push-switch minimum-load rating at the chosen sensing voltage.
[Alps specifications](https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/) · [Nordic GPIO and regulator limits](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/gpio.html)

The mounting drawing shows five finished Ø1.00–1.10 mm contact holes,
the phase contacts on 2.50 mm centers, the switch pair on 5.00 mm centers,
and 14.50 mm between the phase and switch rows. The lugs use nominal
1.50–1.60 × 2.60–2.70 mm openings, long axis parallel to the push/phase
rows, with 12.50 ±0.05 mm between the outer edges. Carrier targets are
Ø1.05 mm and 1.55 × 2.65 mm plated slots, with 10.95 mm nominal slot
pitch and 0.35 mm nominal annular copper. Specify finished sizes and use
a fabricator that can hold the drawing tolerances. Confirm that the actual
lug corners fit the milled radii and the body seats flush on the 1.6 mm
carrier. Both lugs are isolated solder anchors.
A section of the project’s third-party STEP shows approximately 2.50 ×
0.56 mm tab sections near the carrier. The proxy's tab centers do not
match the exact Alps hole drawing, so the drawing controls the footprint.
Confirm fit in a plated coupon before ordering a full first article. The original stock shaft
axis, plate opening and knob remain. [Alps mounting drawing](https://tech.alpsalpine.com/cms.media/product_detail_fig_ec11_d_83_en_1f3da99620.gif)

## Charger and pack assembly

Use only the Jauch two-wire PCM build named above. The manufacturer specifies
0–45 °C charge, 4.2 V, maximum 125 mA charge and maximum 250 mA discharge.
The PCM specifications include 4.28 ±0.025 V overcharge detection,
3.00 ±0.05 V overdischarge detection and 1–6 A overcurrent detection. It has
no specified pack temperature cutoff. The pack body is at most
32 × 20.5 × 5.4 mm after cycling and the red/black AWG26 leads are 50 ±3 mm.
Use SPH-002T-P0.5S contacts. Crimp the red power lead to PHR-3 pin 1 and
black to pin 2. Run an independently insulated AWG30 sense lead from pin 3
to an insulated splice in the red wire at the pack end, through a
Yageo MFR-25FBF52-1K (1 kΩ ±1%, 0.25 W) resistor. The resistor limits a
shorted sense wire to 4.25 mA and presents about 91% of the correct pack
voltage to Q3. Do not short pins
1 and 3 in the plug or on the carrier. The splice stays outside the pouch
and PCM wrapping. Provide mechanical strain relief at the splice.
Use dimensioned inspection and a pull test on the actual crimp and insulation.
Lay the pouch flat in the lower bay with the seam and lead exit facing inward.
The 35 × 23 × 6.10 mm clear zone reserves 0.70 mm above the after-cycling
thickness for insulation, adhesive and free space. This covers Jauch's general
10% thickness-growth guidance from a 5.0 mm delivery height, leaving
0.60 mm after 5.50 mm of pack thickness.
[Jauch pouch design guidance](https://www.jauch.com/blog/design-in-lithium-polymer-batterie/) Restrain the pouch at its
edges without squeezing the faces. Extend the two AWG26 power leads with 20 mm AWG26 stranded
extensions at the prepared splice so the terminal can reach the header
without tension. Insulate each connection and the resistor separately.
Support the sleeved three-wire bundle at the bay's inward exit and
route it around the carrier's inward edge to the header. The case fit
checks cover the bay and installed connector. Verify the flexible harness
through the full assembly travel on the first article. Check the actual bend, strain relief, sensor body, terminal
seam and assembly sequence before ordering the tub. Use ≥5.85 mm anti-slip
feet on the surrounding floor to clear the local battery projection.

Compare the reference module with the official v2 drawing before rework.
Some v2s have been reported with BQ24072, hence the explicit U2 replacement.
Keep the original VIN, BAT and OUT bypass components and CE, EN2 and
SYSOFF connections. Confirm pin 15 is grounded before fitting BQ24079RGTR.
Isolate U2 EN1 (pin 6) from VDDH and strap it to GND. Replace module R11 with
Yageo RC0402FR-077K68L (7.68 kΩ ±1%). Leave JP1 open, TMR floating and ILIM
in its USB100 configuration. Remove the TS-to-GND fixed resistor R1 and run
its TS land to the pouch sensor. Remove U3 to isolate the external VCC rail
and connect U3 pin 5 (VOUT) land to VDD_NRF at the non-ground C21 land.
Trace the nets on the actual module before soldering. Verify VCC↔VDD_NRF
continuity and VCC↔VDDH isolation with the module disconnected. The module
rework is a build requirement for the direct-to-GPIO circuit.

Use the following hand-wired pouch sensor subassembly. The board-to-pack
temperature harness has three insulated AWG30 conductors, GND, VDDH and TS.
The sensor circuit sits against a flat face near the lead end, with a
thermally coupled insulated joint, individual lead insulation and strain
relief anchored to the tub. Keep the thick solder joints and insulation
bundle beside the pouch in the 8 mm tail passage. The housing and thermal
contact of this subassembly must be qualified on the first article.

| Circuit connection | Part |
| --- | --- |
| TMP390 pin 1 (SETA) to pin 3 (GND) | RC0603FR-071K87L, 1.87 kΩ ±1%, 38 °C hot |
| TMP390 pin 2 (SETB) to pin 3 (GND) | RC0603FR-0718K7L, 18.7 kΩ ±1%, 5 °C cold and 5 °C hysteresis |
| TMP390 pin 5 (VDD) to VDDH, bypass to GND | GRM188R71C104KA01D, 100 nF ±10% |
| TMP390 pin 6 (OUTA) and pin 4 (OUTB) tied to `TS_LOCAL` | Wired open drains pull the node low on either trip |
| `TS_LOCAL` to GND | RC0603FR-0710KL, 10 kΩ ±1% |
| Module TS isolation | DMN2004K-7 pin 3 (drain) to module TS, pin 2 (source) to `TS_LOCAL`, pin 1 (gate) to VDDH with RC0603FR-07100KL (100 kΩ ±1%) to GND |

At normal temperature and with sensor power present, TS is 0.71–0.79 V
from its 72–78 µA current source, within the TI window. The charger-side
TS is on the reverse-blocking side of the NMOS body diode. Loss of VDDH
opens the isolation MOSFET and leaves TS open, which disables the
BQ24079. Either asserted open drain brings TS below the 270 mV
minimum hot threshold. The 5/38 °C setpoints reserve margin for the
TMP390A2 full-range ±2.5 °C specification and temperature tracking error.
Verify low-supply behavior and worst-case delay through sensor startup
and the charger TS deglitch. [TI TMP390](https://www.ti.com/lit/ds/symlink/tmp390.pdf)
· [TI BQ24079](https://www.ti.com/lit/ds/symlink/bq24079.pdf)

Programmed ISET corresponds to 103–128 mA at TI's characterized setting.
The hardware USB100 limit holds total charger input within 90–100 mA
across tolerance. Load and charger bias further reduce available charge
current, so pack charge ranges from zero to 100 mA. The precharge factor
70–106 AΩ gives approximately 9.0–13.9 mA when precharge is active.
The 2.90–3.10 V precharge transition overlaps the pack PCM cutoff.
Termination is specified at 2.7–4.0% of programmed current in USB100 when
voltage, timer and thermal conditions qualify. DPPM prioritizes OUT and
can permit supplement current from the pack. The charger reduces current
at a 125 °C junction and shuts down at 155 °C junction. Those limits
supplement the pouch cutoff. Keep the stable 5 V USB source within the
reference module's input requirements.

| USB | Pack and switch | Intended behavior |
| --- | --- | --- |
| Out | Correct, ON | Pack powers the module through its power path |
| Out | OFF, absent or reversed | Module unpowered. With a correct pack and OFF the polarity detector still draws current |
| In | Correct, ON | USB powers the module, charging the cell when TS allows. Battery can supplement USB during peaks |
| In | Correct, OFF | USB powers module; RAW is isolated from the pack |
| In | Absent or reversed, either switch position | USB powers module; opposed FET path blocks current between RAW and the connector |
| Either | Pack protection open or zero output | Pack cannot turn on the disconnect. Remove and follow the pack manufacturer's disposition |

## Fuse and polarity disconnect

The fuse protects the carrier against sustained low-impedance pack faults
downstream of F1. It does not protect the wire segment upstream of F1 or
replace the pack PCM. Use the 100 mA USB current ceiling and the 250 mA
pack discharge limit as separate design constraints. Charge and discharge
use the same path with opposite net current. Continuous discharge and
hot-plug inrush need measurement on the reworked module. F1 at 100 mA and
0.565 Ω nominal drops 57 mV and dissipates 5.7 mW cold. Use the Littelfuse
time/current curve and temperature derating for coordination. Its 50 A
interrupt rating exceeds the PCM's 1–6 A trip threshold, which is a
detection specification and does not give available fault current with a
shorted PCM. Measure with a current-limited simulator and obtain the pack
short-circuit boundary before a destructive fault qualification. The
selection favors a fast non-resetting opening for a sustained hard fault.
[Littelfuse 467](https://www.littelfuse.com/assetdocs/fuse-467-datasheet?assetguid=4a59f034-1cca-460e-a5ba-e1e66247c76d)

Q1 and Q2 share sources and gates. Q3 and Q4 form a series pull-down.
Their gates sense the independent PACK_ID conductor and the fused power
contact respectively. Each input has a 10 kΩ pull-down. Both sensed
voltages must be positive to pull the PMOS gates below the shared source.
With reversed power leads, the ID pin follows actual pack positive to
carrier ground and the fused power contact becomes negative. An open fuse
also removes Q4's enable. If USB drives RAW while the disconnect is off,
Q2's body diode can raise the shared sources. Q1's opposed body diode
blocks the path to the connector.

Q1 can see at most 4.141 + 4.20 = 8.34 V in the static reverse state,
within its 12 V rating. Maximum normal PMOS gate drive is approximately
4.2 V within ±8 V. Using 75 mΩ maximum per FET at 1.8 V gate drive and
25 °C gives 15 mV drop and 1.5 mW total dissipation at 100 mA.
DMN2004K is rated 20 V and ±8 V, and each device specifies at most 0.9 Ω
at 1.8 V gate drive and 25 °C. The 4.7 kΩ gate return draws less than
1 mA when the path is on, resulting in less than 2 mV across the two
NMOS drivers. The 22 nF capacitor reduces capacitive gate drive during
hot-plug. Reverse current through the 10 kΩ fused-input pull-down is
bounded to 425 µA at 4.2 V and 1% tolerance, separate from off-state
semiconductor leakage. It discharges a miswired pack slowly if it
remains connected. A shorted FET or gate driver can compromise the
disconnect in a fault state. Verify leakage and transients in hardware,
including fuse opening with a valid ID contact.

### Circuit simulation

ngspice 47 used Diodes Inc. DMP1045U and DMN2004K models with 4.7 µF at
BAT, 0.35 Ω cell series resistance, a 4.141 V charger setpoint and a 100 mA
input-current ceiling represented as a charge-current limit. The switch
was closed. The pack ID and main connector contact events were independently
driven. Conditions below are nominal models with 1 µs mating transitions.

| Condition | Steady current at pack power contact | Carrier battery node |
| --- | --- | --- |
| Correct 2.95 V pack, USB absent and 100 mA load | 100.89 mA out | 2.851 V |
| Correct 4.04 V pack with USB | 94.23 mA in | 4.131 V |
| Reversed −4.2 V pack with USB | 420 µA magnitude | 4.141 V |
| Reversed −4.2 V pack, USB absent | 420 µA magnitude | −0.53 mV |
| Correct pack unplugged, then reversed after a 2 ms gap while USB remains connected | 420 µA magnitude | 4.141 V |

The modeled reverse reconnection after the open interval produced a
20.3 mA transient at the power contact. One reverse mating sequence
applied power and ID 0.5 ms apart, followed by the return contact 0.5 ms
later. It produced a 12.4 mA peak, compared with 7.72 A in a trial that
enabled the power path from ID alone. Correct insertion exceeded 1 A
briefly while BAT and the power path changed state. Use the battery
simulator to verify contact timing, temperature corners, fuse coordination,
inrush and the actual charger loop before connecting a pack.
[Diodes Inc. PMOS model](https://www.diodes.com/spice/download/3691/DMP1045U%2B.spice.txt)
· [Diodes Inc. NMOS model](https://www.diodes.com/spice/download/1740/DMN2004K.spice.txt)

### Alternatives considered

The DNK402030 200 mAh data give a 100 mA ceiling and only a 0 mA
current guard band at the selected architecture's limit. Jauch's
LP402025JU is smaller, but its 140 mAh pack's charging limits require a
different current configuration. The selected Jauch variant provides
25 mA published headroom and a maximum after-cycle thickness. A stock
nice!nano charger has a fixed TS resistor, published and reported U2
variants, and a possible 4.23 V regulation corner. Merely changing ISET
leaves those issues. The pin-compatible 4.1 V BQ24079 and dedicated
pouch monitor preserve the original USB and MCU wiring. An external
charger would need the same isolation and thermal control plus a dedicated
USB or power path connection.
[DNK402030 pack](https://www.dnkpower.com/wp-content/uploads/2023/11/DNK402030-3.7V-200mAh-Lipo-Battery-Specification.pdf)
· [Jauch range](https://www.jauch.com/en-INT/products/battery_technology/getPrm/batteries/Lithium%20Polymer%20Batteries/)
· [BQ2407x](https://www.ti.com/lit/ds/symlink/bq24079.pdf)

The Bourns PEC11S gives 15 PPR but also specifies a 5 V load and needs
an SMD footprint. A 3.3 V CUI C14 provides open-collector quadrature with
4 or 8 PPR and a substantially different mounting envelope and switch
rating. Retaining the EC11E preserves the plate geometry and decoder.
A separate 5 V wetting supply and level shifter can be considered if Alps
cannot support the push contact at the GPIO rail voltage.
[Bourns PEC11S](https://www.bourns.com/docs/product-datasheets/PEC11S.pdf)
· [CUI C14 datasheet](https://communitycad.dev/models/awesome-keebs-77/datasheets/130)

## Verification and disposition

The active board source is `30105d0468c81f66a20f498d08542a7307c1a1cb`.
The [fabrication manifest](../pcb/releases/v0.6.3/MANIFEST.txt) binds both
boards, their reports and exported files to that source. The carrier
uses a 1.60 mm nominal four-layer stack to route around the component
bay and preserve the antenna keepout. Both internal copper layers are
in the release. Earlier fabrication packages remain identified by their
original commits.

| Issue | Disposition |
| --- | --- |
| ELEC-01 encoder sensing | **Unresolved.** The implemented phase loads meet the 1 mA current target for the design’s specified rail and phase-resistance bounds. The public Alps rating for the independent push contact specifies the minimum at 5 V. Operation at the selected GPIO rail requires a formal load rating for the push contact and confirmation of the minimum GPIO rail on the reworked module. |
| MEC-02 encoder anchors | **Design corrected; physical qualification pending.** Both CAM sets carry correctly oriented plated slots. Confirm the finished dimensions, tab fit, solder anchoring and knob travel on a coupon. JLCPCB's standard plated-slot tolerance exceeds the manufacturer drawing's width band. Secure a tighter CAM agreement or qualify actual tab and coupon tolerances before releasing a full board order. |
| BAT-01 battery | **Design corrected; physical qualification pending.** Order the exact Jauch PCM configuration. Check the insulated pack, strain relief, sensing assembly and lead excursion in both halves. |
| Charging | **Design corrected; physical qualification pending.** The BQ24079 replacement and sensor wiring are controller and harness rework operations. Verify module pads and actual USB100 mode, charge voltage and current, precharge, termination and hot/cold cutoff with a simulator and instrumented thermal fixture first. |
| BAT-02 series protection | **Design corrected; physical qualification pending.** Exact one-time fuse on both carriers. Verify short-current coordination and inrush with the simulator before conducting a pack fault test. |
| BAT-03 reverse polarity | **Design corrected; physical qualification pending.** Separate polarity sense and dual MOSFET enable on both carriers. Exercise all USB and switch states, reversed polarity, contact skew and hot reconnect with the simulator. |

[JLCPCB manufacturing capability](https://jlcpcb.com/capabilities/Capab)
· [Eurocircuits finished slot tolerances](https://www.eurocircuits.com/technical-guidelines/understanding-manufacturing-tolerances-on-a-pcb/finished-slot-size-tolerances/)

Digital checks passed for fresh KiCad 10.0.6 ERC (zero errors and four
documented spare warnings per half), DRC (zero unconnected and zero
unwaived violations, 50 checked footprint exceptions per half),
151 matching schematic-to-board assignments per half, pad and outline
geometry, all 62 placements per half, plated and non-plated drill
checks, Gerbers, diode assembly subsets and release negative controls.
Case and plate checks passed for both halves, including fresh STEP
comparison, case surface controls, component fit, port bores and mirror
geometry. The 35 × 23 × 6.10 mm pack gauge had zero overlap and 0.35 mm
vertical clearance to the deepest moving joint. The firmware built all
eight split variant UF2s and the settings-reset image on pinned ZMK with
Zephyr 3.5.0, Arm GCC 12.2, SDK 0.16.8 and CMake 3.27.9.

Fabrication and pack-connected operation remain on hold. No physical
parts, charge cycles or fault currents were measured in this work.
