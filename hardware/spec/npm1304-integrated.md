# Hojicha44 integrated Raytac and nPM1304

Open the [left](../pcb/schematics/npm1304-integrated/Hojicha44-Left-Integrated.kicad_sch),
[right](../pcb/schematics/npm1304-integrated/Hojicha44-Right-Integrated.kicad_sch)
and [LP272247 adapter](../pcb/schematics/npm1304-integrated/Hojicha44-LP272247-Pack-Harness.kicad_sch)
projects in KiCad. The [generator](../pcb/generators/gen_npm1304_integrated.py) is
the source for these sheets. This is an engineering revision under the existing
[fabrication and live-battery holds](qualification.json).

## PCB and assembly

The [left carrier](../pcb/schematics/npm1304-integrated/Hojicha44-Left-Integrated.kicad_pcb),
[right carrier](../pcb/schematics/npm1304-integrated/Hojicha44-Right-Integrated.kicad_pcb)
and [pack adapter](../pcb/schematics/npm1304-integrated/Hojicha44-LP272247-Pack-Harness.kicad_pcb)
are the KiCad board sources. Use the 1.10 mm four-layer carrier stack and the
0.60 mm two-layer adapter. In1 is the ground reference on both carriers.
The Raytac antenna window extends to the edge on all four copper layers.
The USB4805 uses 0.10 mm minimum clearance at its locating holes. The left
eFuse divider uses 0.125 mm minimum spacing to its exposed ground pad.
Confirm the locating-hole clearance, retention slot tolerances and
stack-up with the fabricator before release. [GCT USB4805 drawing](https://gct.co/connector/usb4805)

The raised USB receptacles fit the existing openings. Generate the covers
with `gen_cover.py --integrated` for the wider blind switch pockets. Secure
the insulated adapter to the tub floor at (123.0, 7.0) on the left and
(196.5, 7.0) on the right. Place the sensor against the pouch at its lead
exit and secure the insulated leads in the floor corridor. Specify 100 mm
battery leads with an ACH plug and retain a service loop at J102. Confirm
wire, strain relief and temperature response on the first article.
[JST ACH drawing](https://www.jst-mfg.com/product/index.php?lang=2&series=9)
· [Nidec switch drawing](https://www.nidec-components.com/e/catalog/switch/cl-sb.pdf)

Program via J103 while the carrier is exposed. USB uses short full-speed
data routes with layer transitions. Verify enumeration in both orientations,
the eye and emissions, radio performance, charging behavior and pack
safety under the existing qualification holds.

The [CAD check](../case/check_npm1304_fit.py) cleared both sides over
0.40 mm of travel. It found 0.29 mm between the installed adapter envelope
and the carrier at full travel, with lead corridors of 53.51 mm on the left
and 56.15 mm on the right. The established LP272247 case stack uses a
1.65 mm protrusion, 19.54 mm desk-to-keycap height and 1.70 mm nominal
floor and walls.

## Power, USB and pack

- U101 is the chip-antenna Raytac MDBT50Q-1MV2. Pins 28 and 30 take the same 2.2 V
  rail in normal-voltage mode and pin 31 (DCCH) is open. All five ground pads are
  grounded. XL1/XL2 use an Epson FC-135 7 pF crystal and two 10 pF capacitors.
  Budget about 2 pF effective stray capacitance and check oscillator startup
  across voltage and temperature. Follow Raytac's board-edge and antenna
  clearances when laying out both halves. [Raytac approval sheet, §2.5 and §8.3](https://www.tme.eu/Document/ca89adf7c649a664a86d3b9f353f04d5/MDBT50Q-1MV2-INS.pdf)
- U102 is nPM1304-QEAA-R in QFN32 with an exposed AVSS pad. BUCK1 starts at
  2.2 V with 100 kΩ on VSET1. The regulator's ±5% DC range is 2.09–2.31 V
  before ripple, above the nRF52840's 1.75 V POR minimum. PVDD takes VSYS,
  and the 2.2 µH Samsung CIGT201610EH2R2MNE and local 10 µF input/output
  capacitors follow the QFN single-buck reference. Keep PVSS1 and the buck
  capacitor returns local to NT101. BUCK2 is strapped off. VDDIO uses BUCK1.
  Check effective capacitor values under DC bias and layout parasitics.
  [Nordic QFN reference](https://nsscprodmedia.blob.core.windows.net/prod/software-and-other-downloads/reference-layouts/npm1304/npm1304-qeaa-reference-layout-1_0.zip)
  · [Buck regulator specification](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/core_components/buck/doc/frontpage.html)
- Both USB-C ports are 5 V USB 2.0 device ports. CC1/CC2 go directly to the
  PMIC's internal Rd. The mirrored data contacts join, pass low-capacitance ESD
  protection and reach Raytac pins 34/35 through 27 Ω on each line. The
  TPS259631 feeds Raytac pin 32 from connector VBUS, independently of
  the battery and PMIC VBUSOUT. C105 still decouples the unused PMIC
  VBUSOUT per Nordic. The PMIC takes connector VBUS directly for charge
  and system power. [TI eFuse specification](https://www.ti.com/lit/ds/symlink/tps2596.pdf)
  · [Nordic VBUSOUT guidance](https://docs.nordicsemi.com/r/bundle/nwp_050/page/wp/nwp_050/vbusout_capacitor.html)
- Use only the protected LiPol LP272247, 260 mAh. Its two factory leads enter
  J201, the low-profile JST ACH battery receptacle. Verify the ordered pack
  drawing and confirm the harness polarity before connecting. J202 is the
  soldered end of the five-wire pigtail that mates with JST SH J102. Its pins
  1–5 carry PACK+, TEMP_A, PILOT, TEMP_B and PACK− in that order.
  On the adapter R1 taps PACK− after the PCM through 100 kΩ. TH201 must be
  held thermally against the pouch with insulated leads and strain relief.
  Its return stays separate from PACK− to the controller. Murata
  NXRT15XH103FA1B030 is 10 kΩ ±1%, B25/50 3380 K ±1%, matching the PMIC's
  supported curve. [LP272247 sheet](https://www.lipobatteries.net/wp-content/uploads/2022/02/LP272247_3.7V_260mAh.pdf)
  · [Murata thermistor](https://www.murata.com/en-us/products/productdetail?partno=NXRT15XH103FA1B030)
- The [provisional protection](npm1304-reverse-protection.md) keeps its parts
  and nets. Its output reaches U102.19, with Nordic's specified 2.2 µF at VBAT.
  SW101 is a gold-contact Nidec CL-SB-22B-02T. ON closes pins 1–2 to connect
  PILOT and leaves the gate shunt open. OFF opens PILOT and closes pins 5–6
  to clamp Q2/Q3 gate-to-source, isolating the battery electronically. USB
  can still power the half. Opening only PILOT left the load supplied during
  the simulated OFF interval from an already conducting state. Switching
  pack positive and PILOT separately also exposed a simulated
  −0.323 V VBAT transient when PILOT led by 5 ms with reverse battery and USB
  present. The gate shunt avoids that contact sequence and provides prompt
  cutoff. Keep its traces short and local. Physical mounting of SW101 and
  verification of the OFF switch action remain open. [C&K contact assignments](https://www.ckswitches.com/media/1429/1000.pdf)

## Controller interfaces

| Function | nRF52840 pins |
| --- | --- |
| Matrix rows 0–3 | P0.22, P0.24, P1.00, P0.11 |
| Matrix columns 0–5 | P1.04, P1.06, P0.17, P0.20, P1.11, P1.13 |
| Elma E33-VT6C2-M45T A / B / push | P1.15 / P0.02 / P0.13 |
| PMIC TWI SCL / SDA and IRQ | P0.19 / P0.16 and P0.21 (from PMIC GPIO1) |
| Reset | P0.18, with internal reset pull-up and SW102 |
| Service UART TX / RX | P0.06 / P0.08 |
| Native USB | Module 34 D−, 35 D+, 32 USB supply |

Each half retains its 21 Choc switches and COL2ROW scan. BAS70H,115 is
oriented anode toward the switch and cathode toward the row. Its published
25 °C forward drop is at most 410 mV at 1 mA under the datasheet test
conditions. At 2.2 V the active-high scan has 0.66 V nominal for combined GPIO
and diode drop before the input leaves its guaranteed high range. Check cold
scan margin and reverse leakage with multiple held keys. RN107 supplies
two 68 kΩ encoder A/B pull-ups. Configure those two inputs without internal
pulls in the future board target. The encoder push keeps its internal pull.
With ±5% resistance, 2 µA total input/board leakage and 100 pF on each line,
the open-contact high margin is at least 0.48 V and its rise to VIH is about
10 µs at the low rail corner. Qualify gold contact reliability at the weaker
bias and check the first edge, fast rotation and parked contact continuity.
[Circuit bias array](https://industrial.panasonic.com/sa/products/pt/resistor-network-array/models/EXB24V683JX)
[Nexperia diode specification](https://assets.nexperia.com/documents/data-sheet/BAS70H.pdf)
· [Elma E33 datasheet](https://www.farnell.com/datasheets/3680775.pdf)

J103 is a TC2030 SWD interface with target-voltage reference, nRESET,
SWCLK, SWDIO and GND. Configure the nRF reset pin during bring-up and use
a debugger that senses 2.2 V target I/O. SW103 is the separate SHPHLD
wake/reset input. The TRRS retains the left/right TX/RX crossover with
ground on sleeve and ring 2 open. Follow the existing unpowered service
connection sequence. BLE remains the split link, and both controllers have
native USB hardware for left USB HID and right-side programming.

## Firmware handoff and qualification

- PMIC TWI address is 0x6B. Configure GPIO1 as a push-pull interrupt output.
  Keep charging disabled until the host configures
  the 10 kΩ thermistor, automated monitoring, charge settings and faults.
  Start with 4.10 V and 46 mA nominal. Set a guarded initial 5–40 °C charge
  window within the pack's 0–45 °C limit. Verify actual cutoffs and check
  open/short sensor inhibition. The nPM1304's default 60 °C hot threshold
  is unsuitable for this pack. The protection's envelope supports at most
  75 mA nominal charge. Keep within the applicable USB current budget
  including the PHY, system and charger, and configure suspend behavior.
  [Nordic charger](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/charger.html)
  · [Nordic TWI](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/core_components/ctrl_reg/doc/frontpage.html)
- Battery-powered verification must cover cold start, radio load transients
  and USB removal. The protector reached 2.675 V at its output in the
  previous 2.75 V / 100 mA adverse corner, before the PMIC's own voltage drop.
  The default 2.7 V VSYS power-fail threshold can cause a reset near empty.
  Establish the usable cutoff with the pack simulator and the actual board
  before choosing a run-time threshold. Keep the nPM1304 battery VSYS load
  within 100 mA and observe the pack's 2.75 V minimum.
  [Nordic power-fail comparator](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/core_components/plw/doc/frontpage.html)
- Bench work still needs switch contact bounce, leakage and battery/USB
  handover checks, NTC mounting validation, charger and RF tests. The
  first-article and live-battery holds continue to apply.

## Reproducible digital checks

```sh
python3 hardware/pcb/generators/gen_npm1304_integrated.py --verify
python3 tests/npm1304_integrated_switch.py
```

The KiCad export matches 305 connected pins and 80 nets on each controller,
and 11 connected pins and five nets on the adapter. All three pass ERC
with zero errors and warnings. The standalone protector's 55 cases passed,
including six with the vendor MOSFET model. The integration fixture uses the
same standalone circuit and the existing behavioral VBAT source/load
model. Eight switch cases exercise both contact orders (±5 ms), normal
discharge, charging with USB prebiased and reverse battery with and without
USB. They check the VBAT envelope, between-edge current and settled
isolation. Forward charge settled at about 46 mA, battery-only OFF draw at
3.25 µA and reverse steady current below 1.6 µA in these nominal models.

## Power budget and simplification

The [left](../pcb/schematics/npm1304-integrated/Hojicha44-Left-Integrated.bom.csv),
[right](../pcb/schematics/npm1304-integrated/Hojicha44-Right-Integrated.bom.csv)
and [adapter](../pcb/schematics/npm1304-integrated/Hojicha44-LP272247-Pack-Harness.bom.csv)
BOMs come directly from the KiCad sheets. The controller count went from 94
to 93 in the bias optimization, then to 102 with the nine USB PHY feed
parts. The adapter has four positions. Counts include connectors and net ties
and exclude batteries and ERC flags.
RN104 replaces the two TWI pull-ups with a single dual 4.7 kΩ package.
RN107 replaces the A/B internal-pull design assumption with two 68 kΩ
pull-ups in one package. The nRF configured reset pin has an internal
pull-up, so R107 was removed. The physical reset button and SWD reset
remain. [Nordic reset guidance](https://devzone.nordicsemi.com/f/nordic-q-a/98258/clarification-on-behaviour-of-nreset-if-enabled-but-pin-floating/418378)

The DPDT and five-way adapter remain justified. The two switch poles
provide pilot isolation and immediate gate clamp. Separate Kelvin and
thermistor returns preserve protection during a contact or return fault.
The pack itself still uses its factory two leads. Mechanical OFF draws
3.25 µA from a nominal pack in the circuit model, with the PMIC and buck
unpowered. Changing the placement of the disconnect to save that small
residual would disturb verified isolation or inrush behavior. Retain the
PMIC reference decoupling, USB ESD, LF crystal and diagnostic interfaces.
There is no always-on status LED or external fuel-gauge divider.

### Battery-only estimates per half

All currents are µA. The operating rows assume one encoder A/B contact
closed, while the peak uses both contacts plus the encoder push. Parked
contact state varies with position and tolerances. Values show before → after
where the schematic changes the term. The peak row is a transient estimate.

| State | nRF core / incremental CPU at 2.2 V | BLE at 2.2 V | Encoder at 2.2 V | Matrix at 2.2 V | Aux at 2.2 V | Pack total before → after | Pack power before → after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| OFF, either half | 0 / 0 | 0 | 0 | 0 | 0 | 6.4 → 6.4 | 0.023 → 0.023 mW |
| Deep sleep, either half | 0.4 / 0 | 0 | 169 → 32 | 0 | 0.2 | 157 → 41 | 0.58 → 0.15 mW |
| Connected idle, left | 2.5 / 50 | 113 | 169 → 32 | 0 | 2 | 257 → 158 | 0.95 → 0.59 mW |
| Connected idle, right | 2.5 / 27 | 56 | 169 → 32 | 0 | 2 | 199 → 100 | 0.74 → 0.37 mW |
| Typical typing, left | 2.5 / 266 | 705 | 169 → 32 | 49 | 1 | 819 → 727 | 3.03 → 2.69 mW |
| Typical typing, right | 2.5 / 166 | 470 | 169 → 32 | 25 | 1 | 577 → 484 | 2.13 → 1.79 mW |
| Peak, either half | 2.5 / 4000 | 14800 | 600 → 265 | 709 | 960 | 14251 → 14024 | 52.7 → 51.9 mW |

- The pack-side allowance is 9.2 µA for connected reverse protection,
  0.8 µA for the PMIC and one auto-mode buck with no load combined, 3 µA
  assumed PCM and 0.2 µA miscellaneous leakage. OFF uses 3.25 µA modeled
  board draw + 3 µA PCM + 0.1 µA allowance. PCM current has no published
  limit in the pack sheet. Load conversion uses `Ipack = Irail × 2.2 /
  (3.7 × efficiency)` plus the pack-side allowances. Assumed loaded
  efficiencies are 70%, 82% and 88% for sleep, idle and typing/peak.
  Sleep conversion in particular remains a measurement item.
  [PMIC currents](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/product_overview.html)
  · [LP272247 pack sheet](https://www.lipobatteries.net/wp-content/uploads/2022/02/LP272247_3.7V_260mAh.pdf)
- Radio averages use 4.7 mA active at 0 dBm with 2.4%/1.2% left/right
  duty at connected idle and 15%/10% while typing. The left handles both
  the host and split connections. CPU budgeting uses 3.33 mA active for
  1.5%/0.8% of idle and 8%/5% of typing. The peak uses +8 dBm with nRF
  DC/DC and adds overlapping CPU load conservatively. These are duty-cycle
  assumptions using Nordic's 3 V SoC data as proxies at 2.2 V. A build
  that forces the PMIC buck into PWM or leaves high-frequency clocks or
  debug running can draw far more. Use the hardware voltage strap and
  avoid redundant BUCK voltage writes on out-of-date PMIC revisions.
  [Nordic SoC operating currents](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/chapters/current_consumption/doc/frontpage.html)
  · [PMIC buck erratum](https://docs.nordicsemi.com/r/bundle/errata_npm1304_rev1/page/err/npm1304/rev1/latest/anomaly_304_27.html)
- A continuously closed A/B input takes 169 → 32 µA at nominal voltage.
  With both A/B contacts open, deep sleep is about **14 µA** and the
  encoder savings are zero. Two closed contacts give about **301 → 69 µA**
  in deep sleep. Matrix typing assumes two left and one right concurrently
  held keys and one-sixth column duty at about 148 µA per energized key.
  In deep sleep a held wake key can draw roughly 148 µA while asserted.
  Aux load covers TWI and input leakage. TWI is near zero when idle and
  draws at most about 0.98 mA at 2.2 V with both lines low. IRQ is
  push-pull. Reset, SHPHLD, SWD and TRRS have no intended static load
  with buttons released and cables absent. VSET is sampled at startup.
  Battery-only NTC/PMIC ADC, USB PHY and port detection are budgeted
  inactive in deep sleep. Idle/typing assume infrequent sensor reads
  and no continuously enabled ADC. The USB TVS and CC/data clamps have
  no active battery supply with the cable absent.
- USB charging places the nominal 46 mA charge current on the USB source,
  plus internal PMIC consumption, controller regulation, NTC sampling
  and PHY load. At room temperature the 10 kΩ sensor and 10 kΩ bias
  give at most about 0.23 mA while biased if the bias source is at
  4.65 V. Use Nordic's 95 mA input ceiling at the 100 mA setting and
  measure the combined current. In selective suspend the PMIC alone
  lists 1.8 mA typical from VBUS, excluding the PHY. Against 2.5 mA that
  leaves 0.7 mA typical for all other VBUS loads. The independent PHY feed adds up to 0.259 mA of eFuse bias
  plus about 0.125 mA divider and 0.056 mA discharge-resistor current.
  With 0.170 mA typical PHY quiescent and 1.8 mA typical PMIC suspend,
  the total is about 2.41 mA. Bench-check the actual suspend current and
  resume, especially with the battery isolated.
  [Nordic SYSREG](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/vbusin.html)

For 2 h typing, 6 h connected idle and 16 h deep sleep per day with a
single closed A/B contact, the estimate is **33–39 → 59–69 days for the
left** and **38–45 → 78–92 days for the right**. This uses 195–230 mAh
usable from the 260 mAh pack to allow for aging, the 4.10 V charge target
and early cutoff, with 0.26 mAh/day illustrative self-discharge. The left
limits paired runtime. A half that stays connected or advertises heavily
in its unused hours will use more energy. Mechanical OFF at these same
loss assumptions is on the order of one year, dominated by cell/PCM losses.
All figures are estimates for the future controller firmware and need
current profiling.

### USB PHY and low-battery edges

A 4.75–5.50 V source, up to 350 mV upstream droop at 100 mA, and a
20 mA PHY load allowance give **4.395–5.50 V** at U101.32 using 131 mΩ
worst-case eFuse resistance and 100 mΩ board allocation. The modeled
3.73 Ω total source path is below the nRF's 6 Ω limit. The 20 mA load
is a design allowance since Nordic publishes only a 170 µA typical PHY
quiescent value. R108–R110 set the UV/OV thresholds. The corner test
includes 0.1% tolerance plus a 0.1% resistance-drift allocation per
resistor and both control-input leakage limits. OVP is a steady-state
disconnect. Qualify hot-plug, fast fault overshoot, cable removal,
inrush and signaling on the actual assembly. After OVP, remove the
fault source and reconnect to reset the hysteresis. The PMIC can defer
charging or run from a full pack on a low-line connection while the
independent PHY still sees VBUS. Until enumeration keep the PMIC at
its startup limit and charging disabled. In USB-powered operation budget
the separate PHY branch against the USB input limit.
[TI eFuse](https://www.ti.com/lit/ds/symlink/tps2596.pdf)
· [nRF power limits](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/power.html)

### Low-battery operating and recovery sequence

- Leave the PMIC default POF threshold. Its typical VSYS thresholds are
  2.8 V rising and 2.7 V falling. At 2.75 V battery-only startup is outside
  the design envelope. For the future firmware, implement a provisional
  3.15 V loaded VBAT shutdown threshold with debounced ADC readings before
  the hardware POF or pack PCM trips. Stop scan/radio and enter PMIC ship
  mode without USB. Avoid repeated high-load wake attempts. Confirm the
  threshold across actual load, temperature and measurement error.
- With the slide switch ON, a qualified USB source boots BUCK1 via
  VBUS/VSYS even with the pack disconnected. At 4.40 V at the port there is
  500 mV over the PMIC's typical 3.9 V USB POR and over 1 V of VBUS-to-VBAT
  headroom for a depleted, PCM-closed pack. The 2.2 V strap boots the MCU
  before firmware configuration. Leave charging disabled through boot and
  until the NTC and pack checks pass. Use the allowed 46 mA setting with
  the default 2.9 V trickle transition (about 4.6 mA below it). Preserve
  safety timers and leave below-minimum charging override disabled.
- With the pack below 3.30 V, keep battery operation inhibited after USB
  removal. Verify recovery above 3.30 V with charge paused before normal
  battery use. Ordinary shutdown prevents reaching the PCM-open state.
  A PCM-open, reversed, missing or faulted pack stays isolated and requires
  service if it does not expose valid output. The USB-powered controller
  may still enumerate. Verify USB-only startup, cutoff, USB interruption
  mid-recovery, thermistor opens/shorts and actual recovery with a
  bidirectional battery simulator before clearing the live-battery hold.

`python3 tests/npm1304_final_power.py` checks the USB steady-state
envelope and 4.40 V / 5 V charging fixtures at 2.75 V with a closed PCM.
The recovery fixture is a behavioral VBAT model. PMIC startup sequencing
is a datasheet analysis, with hardware POR and USB transitions still
subject to the hold. [Nordic POF](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/core_components/plw/doc/frontpage.html)
· [Nordic charger](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/charger.html)
