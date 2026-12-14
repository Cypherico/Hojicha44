# v0.6.7 engineering work in progress

Historical engineering record. The [v0.6.8 handover](remediation-v0.6.8.md)
records the active candidate and qualification status.

The checked-in v0.6.6 electrical reference remains the only generated
PCB and firmware design. Fabrication, live battery bring-up, pilot and
distribution remain blocked. Use the [hardware specification](hardware.md)
and [assembly guide](assembly.md) for the scope of the reference work.

## LP272247 order requirements

The LiPol FD_2247_73 drawing dated 2020-04-10 specifies a protected
1S1P pack, 260 mAh minimum, 3.7 V nominal, 4.2 V ±50 mV charge, 130 mA
maximum charge, 260 mA continuous discharge, 2.75 V discharge cutoff
and a 0–45 °C charge range. It specifies <200 mΩ internal impedance and
500 cycles to ≥80% capacity at 0.5C and 23 ±5 °C. PCM thresholds are
4.275 ±0.050 V overvoltage, 2.75 ±0.050 V undervoltage and 2–2.5 A
overcurrent with 8–16 ms delay. The drawing shows no NTC, 50 ±3 mm
leads and a maximum body of 48 × 22.5 × 3.0 mm. The listing identifies
a JST SHR-02V-S-B housing. The 100 mm lead is a catalogue option.
[LiPol pack drawing](https://www.lipobatteries.net/wp-content/uploads/2022/02/LP272247_3.7V_260mAh.pdf)
· [LiPol catalogue](https://li-polymer-battery.com/3-7v-li-polymer-battery-thickness-from-2-0mm-to-2-9mm/)

For the ordered pack, obtain a revision-controlled finished drawing with
PCM, wrap, seam, sensor and lead exit dimensions. Obtain the maximum
aged dimensions and required swelling space, mating connector and pin
polarity, factory 100 mm lead length including tolerance, NTC resistance
curve and attachment, capacity at the selected charge voltage and cutoff,
and cold/end-of-life DC impedance. Request the pack's applicable IEC
62133-2 evidence and UN 38.3 test summary, plus sample quantity, price,
lead time, production MOQ and replacement availability for that exact
build. The drawing's conformity statement and the catalogue's general
certification and stock claims leave those confirmations open.

## CAD evidence

The LiPol-only model uses the existing local PCB geometry. The pack gauge
is 48 × 22.5 × 3.20 mm with 0.30 mm provisional expansion. PCB underside
moves from −1.32 to −1.72 mm at full 0.40 mm travel, relative to PCB top.
The recess floor is −6.30 mm. At full travel the 4.58 mm cavity leaves
0.38 mm after 3.20 mm pack, 0.30 mm expansion, two 0.125 mm insulation
layers, 0.20 mm adhesive and 0.25 mm adverse stack tolerance. The 0.35 mm
air requirement therefore leaves only 0.03 mm beyond the reserved stack.
The pack and expansion together must fit within **3.53 mm** under these
assumptions. The flat-case negative control intersects the gauge.

| Dimension | v0.6.5 reference | LP272247 gauge, both halves |
| --- | ---: | ---: |
| External protrusion | 5.85 mm | 1.65 mm |
| Desk-to-keycap | 23.34 mm | 19.54 mm |
| Desk-to-knob | 30.50 mm | 26.70 mm |
| Compressed foot height | 5.85 mm minimum | 2.05 mm nominal |
| Nominal structural floor and wall | 1.70 mm | 1.70 mm |
| Gasket travel | 0.40 mm | 0.40 mm |

Nearest component to the pocket is left D_L14 at 2.067 mm and right
SW_R14 at 2.614 mm in XY after model margins. The bare PCB determines
the Z limit. Floor-level wire corridors are 67.96 mm left and 70.60 mm
right. Those lengths exclude the vertical bend, retention, connector turn
and removal slack. Verify those features with the actual finished pack
and new PCB before fixing connector position. The section and map exports
are engineering fit evidence against the v0.6.6 boards.

## Electrical findings

- Nordic specifies 4–100 mA charge in 0.5 mA increments, typical 370 nA
  ship current, typical 600 nA with regulators disabled and 100 mA maximum
  battery-powered VSYS DC load. The Zephyr binding lists a nominal 125 mA
  discharge limit. Nordic describes it as device short-circuit protection
  without accurate current limiting. None of these figures bounds the
  upstream pack fault or the complete keyboard OFF current.
  [Nordic charger](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/charger.html)
  · [Nordic electrical specs](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/product_overview.html)
  · [Zephyr binding](https://docs.zephyrproject.org/latest/build/dts/api/bindings/sensor/nordic%2Cnpm1304-charger.html)
- Charger enable resets clear. The 4 mA and 4.0 V startup settings are
  configuration defaults. A 60 °C default NTC hot threshold exceeds the
  pack's 45 °C charge limit, so the enable sequence must verify the NTC
  configuration and guarded thresholds before enabling charge. A candidate
  for bench characterization is 4.10 V, 46 mA, 10% termination (4.6 mA)
  and default 2.9 V transition out of trickle (4.6 mA nominal). The lower
  voltage gives margin to the 4.225 V minimum PCM trip. Capacity and
  charging time at 4.10 V require measurement. Keep low-voltage charge
  override disabled until the PCM recovery sequence is qualified. Do not
  silently reset the safety timer after a fault.
  [Nordic charger](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/charger.html)
- Nordic requires pack overvoltage, undervoltage and overcurrent
  protection, plus a thermal fuse in the absence of an NTC. A thermistor
  short, open or ground interruption must inhibit charging. A detached
  sensor may still read a plausible temperature, so retention and tracking
  have to be demonstrated on the ordered factory assembly.
  [Nordic pack requirements](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/product_overview.html)
- The PMIC needs external protection against reversed supply. A shared
  charge/discharge path requires a guard that also disconnects with USB
  sustaining the charger. LM74502 has a 3.2 V minimum and draws about
  60 µA typical enabled. MAX16141 has a 3.5 V minimum. Neither closes the
  full LP272247 voltage range and always-connected current budget.
  [Nordic EK](https://docs.nordicsemi.com/r/bundle/ug_npm1304_ek/page/ug/npm1304_ek/power_supply.html)
  · [TI LM74502](https://www.ti.com/product/LM74502)
  · [ADI MAX16141](https://www.analog.com/en/products/MAX16141.html)
- Default USB input limit is 100 mA (95 mA maximum in the electrical
  table). USB suspend needs a TWI command, pauses charging and leaves
  VBUSOUT active. The USB transceiver current has to be added to the PMIC
  suspend current. Firmware and recovery images both need this analysis,
  including no-battery operation and USB suspend/resume.
  [Nordic SYSREG](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/vbusin.html)

The v0.6.6 circuit still simulates 152.4 µA OFF per half. The +25 °C
reverse-skew case repeats at 3.75 A peak and 3.35 × 10⁻⁵ A²s over the
first 100 µs. Both v0.6.5 reference and v0.6.6 prototype +60 °C reverse
runs abort. The verifier now returns failure on an aborted transient or
missing measurements. These results establish neither a safe transient
envelope nor an integrated candidate power or runtime figure.

## Power sensitivity

The reference operating budget is in the [v0.6.6 record](remediation-v0.6.6.md).
The following calculation changes only the reference protection contribution
from 0.1524 mA to an illustrative 0.008 mA combined allowance for replacement
protection and its OFF-state supply. Active radio, CPU, matrix, regulator and
encoder assumptions come from the reference analysis. The sensitivity omits
changes in the prospective controller's sleep behavior, switching losses and
LED loads.

| Battery current, mA per half | Reference left / right | Sensitivity left / right |
| --- | ---: | ---: |
| OFF, before pack shelf loss | 0.1524 / 0.1524 | 0.008 / 0.008 |
| Connected idle | 0.72 / 0.55 | 0.576 / 0.406 |
| Typical typing | 1.14 / 0.85 | 0.996 / 0.706 |
| Sustained typing | 2.74 / 2.03 | 2.596 / 1.886 |

Use 260 mAh × 0.88 charge/cutoff allowance × 0.80 age factor ×
0.90 temperature and sag factor = 164.7 mAh, and 0.13 mAh/day of
illustrative pack shelf loss. Divide available capacity by the sum of
state current × hours and the daily shelf loss. These are analytical
projections, with the reference OFF bias taken from simulation.

| Daily usage or storage | Reference days left / right | Sensitivity days left / right |
| --- | ---: | ---: |
| 2 h typical typing, 6 h connected, 16 h OFF | 18 / 22 | 29 / 40 |
| 2 h typical, 6 h sustained, 4 h connected, 12 h OFF | 7 / 9 | 8 / 11 |
| 24 h connected idle | 10 / 12 | 12 / 17 |
| Switch OFF continuously | 43 / 43 | See storage limit below |

At 8 µA, system drain would use 5.76 mAh in 30 days versus 109.73 mAh
from the simulated reference bias alone. A constant-rate storage model
would extrapolate to 512 days, beyond the supplier's stated one-year
storage condition at up to 30 °C. Use the monthly comparison until the
exact pack's self-discharge and PCM drain are measured. Deep sleep is
particularly sensitive to held encoder and matrix inputs. The reference's
0.17–1.10 mA planning range corresponds to roughly 6–39 days if held
continuously. This does not establish a validated sleep current or an
integrated board budget.

## Closure

| Requirement | Status | Evidence or remaining dependency |
| --- | --- | --- |
| Single designated battery | Resolved and verified digitally | CAD screen, mock-up fit command and CI use LP272247 only. v0.6.6 electrical reference files are retained under the existing hold. |
| Shallow pack geometry and height | Implemented but awaiting physical qualification | Both full-travel maps, sections, negative collision control and toleranced stack against v0.6.6 PCB. Repeat against integrated PCB. Check support deflection, pack expansion and loaded feet. |
| LP272247 final integration | Partially resolved | Supplier drawing reviewed. Factory sensor and lead build, connector polarity, certificates, order terms and aged pack fit remain open. |
| Integrated controller, charger, routing and simplifying assembly | Unresolved | Raytac nRF52840 and nPM1304 remain evaluated components. No integrated board or assembly package. |
| OFF drain, idle, peak load and runtime | Unresolved | Reproduced reference bias. Integrated regulator and protection topology, state load budget and physical current data remain open. |
| Reverse insertion, hot plug, short circuit and thermal protection | Unresolved | Reverse transient reproduced. The incomplete temperature corner now fails the checker. Exact pack, disconnect SOA, PCM coordination and fail-safe thermal chain need qualification. |
| Firmware and bootloader parity | Unresolved | Baseline firmware targets retained. Integrated board port, PMIC support, suspend, wake, USB recovery and repeat builds remain open. |
| Manufacturing, BOM, cost and component count | Unresolved | Existing v0.6.6 manufacturing package and reference cost only. |
| Release controls and CAD repro | Partially resolved | Single-pack CAD and simulation failure handling updated. Existing qualification register and holds apply. |
| Acoustics, gasket feel, knob height and cosmetics | Explicitly deferred by project direction | Accepted geometry retained. |

Local evidence is under `out/v0.6.7-battery` and
`out/v0.6.7-verification`. Rebuild the fit maps with
`hardware/case/.venv/bin/python hardware/case/battery_clearance.py out/v0.6.7-battery`.
Use `python3 tests/power_bias_checks.py --spice-models DMP1045U.lib DMN2004K.lib`
with the vendor models linked in the [v0.6.6 record](remediation-v0.6.6.md).

The local CAD, component fit and static release checks passed. Fresh
KiCad regeneration and CAM export passed for both reference halves, with
145 pin assignments matching 52 schematic nets per half and the existing
enumerated waivers. The electrical transient check exited 1 on the two
+60 °C convergence failures. No integrated firmware build, updated CAM
release, or physical qualification result is available.
