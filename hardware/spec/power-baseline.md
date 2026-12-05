# v0.6.5 power baseline for the v0.6.6 redesign

The hardware baseline is `432d6f78ae7ba506754a4e93b885c6185d1ef16b`.
This record does not change the fabrication package or qualification holds.

## Protection current

In the normal connected state, battery positive drives both NMOS gates and
the two series NMOSs sink the PMOS gate bias. The battery pack supplies
three DC paths per half, all upstream of the power switch.

| Path | Resistance | Current at 3.7 V |
| --- | ---: | ---: |
| Pack positive through R4 to GND | 10 kΩ | 370 µA |
| Pack positive through harness resistor and R5 to GND | 11 kΩ | 336 µA |
| Common PMOS source through R6 and conducting Q3/Q4 | ~4.7 kΩ | 787 µA |
| Total protection circuit per half | | **1,494 µA** |

Ignoring transistor voltage drops and leakage, the ±1% resistors give about
1.478–1.509 mA at 3.7 V and 1.678–1.713 mA at 4.2 V. The two halves draw
about 2.99 mA combined from separate packs at nominal voltage. With the
controller physically isolated by the switch, a 3.7 V Ngspice run using
Diodes Incorporated DMP1045U and DMN2004K macro-models and 0.35 Ω pack
resistance gave 1.493 mA. This is a simulated constant-voltage point and
excludes the pack PCM and self-discharge. Dividing 250 mAh by 1.494 mA
gives 167 hours as a charge-budget illustration. Actual usable capacity at
the configured charge voltage, battery voltage over discharge, and
self-discharge are needed for a runtime estimate.

- **Battery connected, switch OFF, either USB state.** The three paths
  remain biased. RAW is disconnected from the battery. USB can run the
  module independently.
- **Battery connected, switch ON, USB absent.** Protection current remains
  in addition to controller current, including during sleep.
- **Battery connected, switch ON, USB present.** Protection still consumes
  current at the pack node and reduces net charge current by approximately
  that amount. The steady voltage at that node sets the bias current.
- **Pack absent or PCM output open.** There is no sustained battery current
  from these paths. The gate-enable inputs lose pack bias.
- **Reversed pack.** The protection MOSFET pair is intended to block the
  main path. R4 and the harness/R5 branch still see reverse voltage, drawing
  roughly 0.706 mA combined at −3.7 V in the resistor-only approximation.
- **PPTC tripped.** The upstream bias remains active. Trip resistance
  limits the downstream fault current and does not remove the DC bias.

The existing 22 nF gate-source capacitor makes a high-value replacement for
R6 alone unsuitable. For example, 1 MΩ raises the nominal RC time from
103 µs to 22 ms before allowing for the MOSFET capacitance. Turn-off during
contact interruption needs independent verification. The 10 µA target
remains open.

## Interfaces to close before a replacement PCB cut

| Work | Status | Design decision still needed |
| --- | --- | --- |
| Low standby and two-wire polarity protection | Unresolved | Qualify a charger-aware bidirectional disconnect in reverse hot-plug tests, including a reversed pack with USB already present. Prove recovery or define the service procedure for a pack whose PCM output is open. |
| Controller and charging | Unresolved | A carrier BQ25185 with a machine-assembled nRF52840 module is a candidate. It requires native USB routing, a shipped flashing/recovery path, and validation of the host current budget, thermistor window and battery current/voltage bounds. |
| Thinner pack and internal packaging | Unresolved | Qualify a stocked protected pack using maximum aged thickness and its charge limits. Verify clearance with the actual routing, joint heights and floor tolerances while preserving the outer envelope. |
| Full mode power budget and runtime | Partially resolved | Protection bias established above. Per-half firmware and regulator currents, usable pack capacity, peak current, and representative duty cycles are still needed. |
| Encoder, knob and external geometry | Preserved | Keep existing physical qualification holds. |

References: [TI BQ25185](https://www.ti.com/product/BQ25185),
[ADI AN-171 reverse-polarity operation with a charger](https://www.analog.com/en/resources/app-notes/an-171.html),
and the [v0.6.5 architecture](remediation-v0.6.5.md).
