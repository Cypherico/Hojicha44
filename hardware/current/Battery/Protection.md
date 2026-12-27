# H44-BAT-01 A  /  Pack protection design study

**Hold all energy sources.** This is an electrical specification and executable model for a factory pack designer. No pack has been approved. The keyboard copper still uses the v0.7.6 electrical protection topology. A stock pack leaves the sustained fault unresolved. The logic fixture includes a hypothetical external latch. No latch or thermal sensor was secretly added to either keyboard.

## Proposed factory circuit

The switch, F1, R12, LTC4365, Q1/Q2, C11, C13 and R11 remain in place. A cell-side device can act on a fault in the positive lead upstream of F1. Keep the floating temperature pair independent of the protection electronics. The board bonds the fourth contact to ground.

```text
                         OEM protection module                              J2
 Cell+ ──── opposed high-side N-FETs ─── RB 3.00 Ω ─── independent cut ─── 1 P+
   │            ▲            ▲                                │
   ├─ BAT      DSG          CHG                               │
   └─ VDD     BQ298014RUGR   PACK ─────────── sensed protected output
              CTR    VSS   CS
                       │    │
 Cell− ────────────────┴─RS─┴───────────────────────────────────────────── 2 P−
                       150 mΩ   Kelvin sense

 Insulated pouch sensor only       3 NTC ───── 10 kΩ at 25 °C ───── 4 return
```

| Function | Engineering requirement |
|---|---|
| Controller U-P | [TI BQ298014RUGR, SLUSCS3M, tables on pp. 3–8 and sections 7.3–8.2](https://www.ti.com/lit/ds/symlink/bq2980.pdf). BAT 1 and VDD 2 sense and power from the cell. VSS 3 and CS 4 use dedicated shunt traces. CTR 5 requires a defined state. PACK 6 senses the output. DSG 7 and CHG 8 independently control opposed FETs. OEM to design the input network and filter delay. |
| RS | 0.150 Ω total sense resistance, 0.147–0.153 Ω including TCR, ageing, assembly and Kelvin errors. Test sense open and short. |
| RB | 3.00 Ω series pulse resistor, 2.94–3.06 Ω effective. Screen component transient power, temperature, pulse repetition, fault-open behavior and failure short. Place and thermally separate within the finished-pack allowance. |
| FETs | Low-leakage, opposed high-side pair. OEM must provide actual gate charge, drive, resistance and SOA through all trips. Verify bidirectional recovery with pack and USB present. |
| Independent cut | Separate, monitored, normally inhibited service latch or equivalent containment. Must remain off after a fault through charger attachment, load removal, MCU reset and power cycling. Require fault clearance and service intervention. Also interrupt USB-supplied energy at its source where it can feed a fault. This second interrupt channel and its sensor locations need hardware design and testing. |
| Thermal | Independent of the pack NTC and firmware. Require fail-off response to missing sensor or lost supply. Characterize the two connector ends, switch, F1, R12, FETs, R11, lead insulation and cell. A remote sensor cannot establish the temperature at these sites. |

The orderable -014 option has 4.25 V nominal OV, 2.60 V UV, disabled internal thermal trip and zero-volt charge capability. It can recover automatically after load removal. It cannot by itself provide the independent latch, thermal protection or depleted-cell policy. Confirm charge overvoltage limits against the exact cell, including tolerance and the detection delay. Reject the option if the OEM cannot guarantee these limits. No depleted pack recovery is authorized.

## What the calculations show

* At 3–5 V controller supply, use ±1 mV on the 10 mV discharge threshold and a provisional ±3 mV for 30 mV. TI’s PDF renders the upper end of the intermediate accuracy band ambiguously. Obtain written confirmation before crediting the fast band. The resulting discharge window is 58.82–74.83 mA. The short and reverse charge magnitudes are 176.47–224.49 mA. Detection is 16–24 ms, 125–375 µs and 5.6–10.5 ms respectively. No guarantee below 3 V follows from this table. Charge overcurrent protection at this level cannot enforce a 46 mA charger limit.
* A bare 150 mΩ shunt can exceed the CS pin’s recommended ±0.25 V and absolute ±0.30 V in a hard short. A 4.30 V ideal source and minimum RB bound static sense voltage at 0.213 V and current at 1.393 A under the assumptions in screen.json. Verify fast excursions, ballast bypass, contact resistance and cell pulse survival independently. RB can see roughly 5.7 W briefly. Neither this calculation nor the 200 mA board fuse covers a shorted RB.
* At 4.20 V the original 10 Ω pre-R11 sensitivity was 1.22 W indefinitely pending fuse or pack action. Adding the new minimum passive resistance gives 0.278 A and 0.773 W until interruption. Under the assumed fast trip and an additional **unverified 250 µs** to interrupt, the DC estimate is 0.483 mJ. The timing deck including a parallel 1 kΩ load gives 0.480 mJ. Its 20 Ω case gives 13.46 mJ over about 24.25 ms. These are conditional figures, excluding inductive and capacitive energy. The ideal switch models no FET drive dynamics.
* The 100 Ω control **stays on**. A sustained discharge just below the high trip edge could still draw about 0.314 W from a 4.20 V source. At 25 K allowable rise this would require an effective thermal resistance below 80 K/W if all heat were local. This example is not a material limit. Fast pulsed faults that repeatedly reset timers, stuck or shorted FETs, charger feed, contact heating, output backfeed and the protector’s own internal faults remain open. Do not count a delayed trip as thermal containment.
* The 384 DC combinations cover three sites and 16 loads. The 24 ngspice startup cases reuse the prescribed v0.7.6 gate and 220 Ω load, with added minimum series resistance, 0.4 Ω F1, 1.47 Ω R12, 2.2/5.17 µF, 100/500 nH, 0.05/0.50 Ω source and −20/25/60 °C. Peak current was 0.497 A. Total time above the lowest fast and slow thresholds was at most 47.1 and 108.3 µs respectively. This suggests initial separation from the fastest detect times. Screen real cell pulses, cable inductance, FETs, sensor offsets, cold starts and repeated attach. The saved startup.cir is the last corner. The Python generator reproduces all 24.
* RB and RS add up to 148 mV drop at 46 mA before FET and harness resistance. Recheck the guard’s low-pack margin, minimum PMIC voltage, real termination and capacity. The running and charging voltage at the PMIC differs from the cell voltage. A 150 mAh, 8 µA PCM assumption changes the left planning estimate from 23.96 to 13.54 days with manual OFF, and from 9.12 to 5.22 days continuously connected. These sensitivities keep other existing assumptions, including usable fraction and self discharge, fixed. They omit lost usable capacity from the additional drop.

## Acceptance still required

Require a controlled assembly drawing, pulse and thermal ratings, lot traceability, an independent electrical and battery safety review, approved current-limited emulator fixture, single-fault measurements, thermal containment and a hardware-bound charging profile before considering a live pack. Record maximum measured temperature and time-to-interrupt for each fault location and each available source. Acceptance needs demonstrated limits for every installed material. A passed simulation cannot grant permission. The branch’s historical 704 firmware profile selector is inapplicable. This package includes no charge profile, qualified header, firmware or authorization to energize either half.

The [LP252038 catalogue entry](https://www.lipobatteries.net/ultra-thin-battery-lipo-batteries/) is a dimensional lead. The [LP272247 standard drawing](https://www.lipobatteries.net/wp-content/uploads/2022/02/LP272247_3.7V_260mAh.pdf) lacks this harness and protection specification. H44-BAT-01.svg is our unsigned envelope drawing for the OEM. Enquiry.txt is an unsent request.

## Fault injection after integration into main

**Reject a pack current cutoff as the sole protection.** With the charger enabled in simulation, the detector sees the difference between load and charger currents. The fault dissipates power from both sources. The ordinary issued firmware disables charging. These are future charging and failure-mode screens only.

The 28 ngspice timing replays use the original behavioral ten-ohm fixture, including the 1 kΩ parallel load. They span both early and late detector corners and 1 and 0.25 µs maximum steps. Each matched pair agreed within 1% on integrated fault energy. These checks deliberately require the adverse results to remain visible.

| Injection | Result in 32 ms study |
|---|---|
| 10 Ω continuous | Ideal pack latch interrupts current. |
| 10 Ω for 100 µs every 150 µs | Timer resets each cycle. Mean local power over 2–32 ms is about 0.512 W at both corners. Actual detector reset behavior requires characterization. |
| Switch bypassed by 1 mΩ | Command opens but 0.767 W persists. |
| Shunt bypass, effective 0.1 mΩ | No command. Approximately 0.783 W persists. |
| 20 Ω after R11, 46 mA source active | The pack opens but about 41 mW remains at the fault from the other source. |
| 45 Ω after R11 | Charger off trips. With the charger active the fixture stays on at 0.327 W. |

For an independent cross-check, charger_overlap.py uses the existing carrier fault deck, including the guard, 220 Ω operating load, lead inductance, reservoir and bounded 4.10 V charger. This explains the difference from the 1 kΩ fixture. The guard is prescribed on and the pack remains connected to measure threshold exposure. These 12 runs cover 3.6 and 4.2 V, −20, 25 and 60 °C, each at 0 and 46 mA charger limits. Extremes are electrical sensitivities outside the proposed charging temperature window. The deck does not model PMIC state transitions or permit operation at those temperatures.

At 4.2 V and 25 °C the 45 Ω fault draws 91.85 mA from the pack with charging off, above even the 74.83 mA high trip edge. With charge enabled it draws 54.37 mA from the pack, below the 58.82 mA low edge. Local dissipation rises from 0.260 to 0.311 W. All six enabled combinations fall below the low edge in the 2–27 ms window. These are DC-like exposures within a transient simulation. A charge timeout, PMIC state change or independent shutdown could alter duration.

To close the gate, independently interrupt both energy paths or demonstrate containment at every credible fault site. Measure pulsed heating, detector reset and recovery, open and short sensor faults, stuck switches, and loss of shutdown supply on an approved emulator fixture. Verify that a latched fault cannot re-energize on USB insertion or load removal. [TI section 7.3.4](https://www.ti.com/lit/ds/symlink/bq2980.pdf) describes automatic discharge fault recovery. The ideal external latch in these decks is a requirement without a qualified implementation.

The build stores the decks and measurements in Battery/stress. In results.json, heat and finalheat are average watts over 2–32 and 30–32 ms, energy is joules and enabled is the ideal cutoff command at 31.9 ms. In guard.json, imin and imax are signed amperes with discharge negative. localw is average fault power in watts.
