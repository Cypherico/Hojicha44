# LP272247 reverse battery protection for nPM1304

This is a standalone protection circuit for the future nPM1304 VBAT input.
The [KiCad schematic](../pcb/circuits/npm1304/npm1304-reverse-protection.kicad_sch)
and [ngspice circuit](../pcb/circuits/npm1304-reverse-protection.cir) are
the implementation. This circuit has no connection to the existing
nice!nano or BQ24079 carrier. The first article, fabrication and live
pack holds still apply.

## Why this circuit

| Approach | Evidence and decision |
| --- | --- |
| Earlier TLV7032 / NAND disconnect | Its high output was referred to a Schottky fed supply, so the gate could sit below the PMOS source even with the gate commanded off. The MOSFET minimum threshold and leakage do not leave a guaranteed margin. The comparator power-up time was about 200 µs typical, beyond the 3–10 µs used for a biased comparator in the old fixture. |
| Earlier LTC4368-1 breaker | The shared local fixture recorded VBAT down to −1.35 V, 10.18 A peak with USB present, and a prebiased charge case settling near 4.7 mA. The controller budget alone was 81.2 µA typical and 227 µA using the rated pin currents. Its 0.27 Ω current shunt also consumed headroom. |
| ADI AN-171 and Maxim single cell reference | AN-171 describes a load-only MOSFET reopening from charger voltage, reverse hot plug droop in both active variants, and a possible off latch in the cross-coupled PMOS version with a depleted pack and a prebiased charger. The MAX1551/MAX9001 design shows charger-aware polarity detection with a low-side NMOS. Its 5 V comparator supply, shared positive node and measured results are specific to that reference. |
| Selected circuit | Keep the pack and PMIC grounds common. A pack-side return tap makes polarity observable even if USB has biased the PMIC or the input power pin. Source-referenced pull-ups default both gates off. A second blocking device and an independent gate sink cover reversal with one pass FET shorted or the main driver stuck on. A separate series fuse or current-sense shunt is outside this polarity function. |

Historical records are [v0.6.7](remediation-v0.6.7.md) and the existing
local LTC4368 breaker experiment (`hardware/spec/battery-breaker.md` in
the original checkout). Manufacturer references are [ADI AN-171](https://www.analog.com/en/resources/app-notes/an-171.html),
[MAX1551 reverse battery protection](https://www.analog.com/en/resources/design-notes/reverse-battery-charger-protection.html),
and the [LTC4368 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4368.pdf).

## Interface and operation

The sole pack is the protected LiPol LP272247, 260 mAh, 2.75–4.20 V
operating range, 4.20 V ±50 mV charge voltage, 130 mA maximum charge
and 260 mA maximum continuous discharge. It retains the factory two-wire
power connection at J1. An adapter carries J2/J3 pin 1 PACK, pin 2 PILOT
and pin 3 GND. PILOT is a separate tap of the negative lead **after the
pack PCM** through R1 = 100 kΩ at the adapter. R1 limits a pilot short
to about 43 µA at a fully charged pack. Verify J1 polarity against the
ordered pack drawing and by measurement. Keep the adapter keyed and the
pilot separate all the way to J3. A jumper from PILOT to board ground
defeats the contact detection. [LiPol LP272247](https://www.lipobatteries.net/wp-content/uploads/2022/02/LP272247_3.7V_260mAh.pdf)
· [JST SH](https://www.jst-mfg.com/product/index.php?lang=2&series=231)

- **Q1 and Q3** face the pack with both body diodes directed toward the
  PMIC. Either can block a reversed pack on its own. **Q2** has the
  opposing body diode, so an open switch also blocks forward inrush
  while the main gates are off. All three MOSFET channels conduct in
  either direction when enabled.
- **U1** compares level shifted PACK and PILOT. Ignoring input bias, its
  sink decision margin is approximately
  `V(IN−) − V(IN+) = 0.161 × PACK − 0.167 × PILOT − 0.156 × REF`.
  A 2.75 V correct pack with a 0.28 V pilot gives about +0.20 V.
  A reversed pair of equal −4.25 V values gives about −0.17 V. R2
  biases an open pilot toward PACK, making the open state invalid at
  either end of the port voltage range. U1 has a high impedance output
  during its documented POR and brownout. R8 returns the main gate
  to the shared source, and R9/C2 control connection slew.
- **Q4** independently checks PACK relative to PILOT and sinks Q1's
  gate through D2 and R12 only when that difference is positive.
  R11/C3 set the local release time. D1 limits negative gate excursions. This stage works if U1 is
  forced low, including after a correct pack has been removed while
  USB remains connected. D2 and the local gate return keep Q1's
  driver referenced correctly when either side of it is negative.
- **R10/C1** keep the comparator supply bypass capacitor from drawing
  an uncontrolled body diode inrush at connection. The nominal bias
  drop through R10 is below 1 mV. At J4, put the Nordic recommended
  nominal 2.2 µF capacitor at the future PMIC's VBAT pin.

MPNs and package pin numbers are in the schematic. The pass parts are
[Diodes DMP2035U-7](https://www.diodes.com/datasheet/download/DMP2035U.pdf)
(20 V VDS, ±10 V VGS, 62 mΩ max at −1.8 V and 25 °C). Q4 is
[Diodes BSS138W-7-F](https://www.diodes.com/part/view/BSS138W)
(50 V VDS, ±20 V VGS). U1 is [TI TLV3011BIDBVR](https://www.ti.com/lit/ds/symlink/tlv3011.pdf),
with 1.242 V reference and 1.9 ms maximum POR. D1 is
[Nexperia BAS116H](https://www.nexperia.com/product/BAS116H);
D2 is [Nexperia BAS70H](https://assets.nexperia.com/documents/data-sheet/BAS70H.pdf).
For a negative voltage at PACK, the U1 worst DC input injection through
the external megohm resistors is on the order of 2 µA, versus TI's
10 mA limit for a diode clamped input. Verify board leakage at the
high impedance inputs. Cleanliness and flux residue can materially
affect these nodes.

## Electrical acceptance

| Condition | Limit |
| --- | --- |
| VBAT pin | −0.30 to +4.65 V at every modeled event. Nordic absolute limits are −0.30 to +5.50 V; 2.30–4.65 V is its recommended operating range. At 100 mA from a 2.75 V pack model, settled VBAT must be ≥2.50 V and protector drop ≤55 mV. The future PMIC's VSYS POF threshold must allow for its internal drop as well. |
| Charge | Qualify this protection envelope through a **75 mA nominal** charge configuration. Use 84 mA at the interface for upper-current stress and keep all modeled normal pack current within the LP272247's 130 mA charge / 260 mA discharge limits. The model exercises normal CC, a conservative CV taper, representative 10% trickle, and USB headroom loss. The earlier 4.10 V / 46 mA recommendation remains the first article starting point. Do not interpret the fixture's 4.25 V stressed prebias as the programmed charge setpoint. |
| Discharge | Validate 100 mA, Nordic's battery-powered VSYS DC rating, at 2.75 V. Screen 210 mA at nominal pack voltage as Nordic's typical limiter behavior, without treating it as a guaranteed or precision pack current limit. |
| Reversed, missing or open pack | PMIC within VBAT limits, steady pack current <15 µA and no driven current through a reversed pack. Resolve contact displacement separately. Require <0.5 µC rectified charge in each window from 10 µs before to 50 µs after contact. Require <1 mA between edges after that window. This is a circuit screening threshold, not a LiPol pulse rating. A PCM-open pack stays isolated, and intentional zero-volt wake is excluded. |
| Single return or device fault during reversal | The bounded tests cover open pilot, power lead permutations, contact order, individual pass-FET D–S shorts, Q4 D–S short, R2 short and the main gate drive held low. Correct unplug and reverse or correct reinsert are exercised with USB biased. Continued operation with a failed part is irrelevant to this safety screen. |
| Semiconductors and standby | Screen pass devices below 16 V absolute VDS and 8 V absolute VGS, including shorted peer cases. Target <10 µA added no-load current in the connected protection circuit. Current includes the sensing and gate networks and excludes the PCM and nPM1304. |

Nordic references are the [absolute maximum table](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/abs_max_ratings/doc/abs_max_ratings.html),
[operating conditions](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/recommended_op_conditions/doc/recommended_op_conditions.html),
[charger description](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/charger.html),
[SYSREG thresholds](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/vbusin.html),
[VBAT capacitor](https://docs.nordicsemi.com/r/bundle/nwp_050/page/wp/nwp_050/vbat_capacitor.html)
and [Nordic limiter discussion](https://devzone.nordicsemi.com/nordic/nordic-blog/b/blog/posts/frequently-asked-questions-for-the-npm1300-and-npm1304).

## Verification results

KiCad 10.0.6 reported zero ERC violations. The exported netlist matched
all 18 expected nets, including MOSFET body-diode orientation, comparator
pins, and the adapter pin assignments. ngspice 47 met all 55 test expectations
(48 behavioral passes, one deliberate bypass rejection and six nominal
runs with the Diodes DMP2035U device model). The vendor runs use a settled
DC prebias rather than forcing initial internal model node voltages.

| Selected measurement | Result |
| --- | --- |
| 2.75 V pack emulator at 100 mA | About 25 mV nominal protection drop, 51.8 mV at the adverse resistance corner and 8.3 mV in the vendor model. Settled VBAT stayed at or above 2.675 V in the 100 mA cases. |
| USB active at 4.25 V prebias, 2.75 V pack inserted correctly | The 84 mA stress fixture settled to 83.99 mA into the pack, with a largest charge pulse of about 126 mA across the prebias and reinsert cases. Correct reinsertion also converged. |
| Reverse with and without USB | Worst dark VBAT about −14 mV. The nominal USB first case held VBAT near 4.25 V and drew about 1.7 µA from the reversed pack. The modeled hot leakage case was about 10 µA. |
| Reverse after correct unplug, with USB and the main driver's output forced low | The tested open interval was 100 ms. The hot fast-FET screen with pilot present or absent kept VBAT above 4.22 V. The 60 µs contact window contained about 0.04 µC of absolute pack charge. |
| Added connected no-load draw | About 9.2 µA nominal and 9.99 µA in the hot comparator supply-current screen. The model leaves little margin to 10 µA. Measure complete assembled standby before relying on this target. |

Some reverse fault cases show short submicrosecond current spikes higher
than the pack's continuous rating, including about 0.63 A with one pass
FET shorted. In that case the integrated contact exposure is about
0.10 µC, and the circuit blocks sustained current. The energy and charge
figures screen the design digitally and do not qualify the pack for
these pulses. The tested 100 ms open interval is not a guarantee for
arbitrary live polarity switching.

### Reproduce

Run from the worktree root.

```sh
python3 tests/npm1304_reverse_protection.py --out /tmp/hojicha-npm1304-decks
python3 hardware/pcb/generators/gen_npm1304_reverse_protection.py
kicad-cli sch erc --exit-code-violations -o /tmp/hojicha-npm1304-erc.rpt hardware/pcb/circuits/npm1304/npm1304-reverse-protection.kicad_sch
kicad-cli sch export netlist --format kicadxml -o /tmp/hojicha-npm1304.net.xml hardware/pcb/circuits/npm1304/npm1304-reverse-protection.kicad_sch
python3 tests/npm1304_reverse_protection.py --netlist /tmp/hojicha-npm1304.net.xml
```

For the six optional device-model runs, add `--dmp2035-model PATH` with
the Diodes DMP2035U SPICE text from the [part page](https://www.diodes.com/part/view/DMP2035U)
or the [mirrored Diodes library used for this check](https://github.com/peteut/spice-models/blob/master/diodes/mosfet/mosfets_p-channel_p-channel-20v.txt).
The third-party model is not vendored here.

The fixture uses a current limited CC/CV source with Nordic's VBUS
headroom, a 1.0–2.64 µF effective VBAT capacitance sweep, a limited
battery-side load, and explicit plug contacts and harness parasitics.
Forced full CC at low voltage is an adverse case in addition to trickle.
The silicon behavior of the internal PMIC clamp, battery
detection, safety timer, transient impedance and PCM rearm sequence is
outside this fixture. MOSFET and comparator corners are behavioral
envelopes based on identifiable components. They are not foundry
Monte Carlo models or supplier bounds on assembled off leakage.

The deliberate hard bypass must fail both the VBAT and pack leakage
criteria. The bypass is a negative control, not an allowed field fault.
Direct VBAT-to-ground and upstream connector shorts must be addressed
with the exact pack PCM, wire and PCB pulse data during qualification.
The pack sheet specifies a 2–2.5 A overcurrent threshold and an 8–16 ms
delay and does not establish a pulse safe operating area. The protector
permits normal bidirectional current and does not act as a short-circuit
breaker for a correctly wired pack.

First article work remains limited to a current limited bidirectional
pack simulator, followed by analysis with the actual nPM1304. Verify
the extracted connector pinout, precharge and removal times, USB active
and disabled behavior, comparator trip margins with contamination, hot
leakage and gate off margin, and MOSFET, connector and pack pulse limits.
Check gate-to-source voltage and reverse leakage directly. For a 150 mV
off-gate bench target, the 4.7 MΩ main gate pull-up leaves about 32 nA of
combined DC sink leakage budget. The LP272247's
0–45 °C charge range and Nordic's separate thermal protection
requirements still apply. The tested 60 °C electronic stress corners
do not authorize charging at 60 °C.
