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

The BQ25185 is not a drop-in USB100 substitute. Table 6-1 pairs 4.1 V
with 500 mA or 1100 mA input limit. The 100 mA setting pairs with 4.2 V
nominal and the positive regulation tolerance exceeds 4.2 V. A 4.1 V
implementation needs a separately bounded USB input budget, including
startup. The nominal 10 kΩ, β3435 thermistor with the datasheet's 38 µA
bias reaches the 115 mV typical hot threshold near 60 °C, outside the
existing pack's 45 °C charge limit. An unmodified reference thermistor
network is insufficient. Keeping the BQ24079 on the carrier remains an
option. It supports USB100 at 4.1 V and specifies 6.5 µA maximum unloaded
BAT sleep current at 85 °C. It also needs a verified temperature window.

The Jauch LP402025JU (246483, 140 mAh minimum) permits 30 mA down to 0 °C.
Its 150 mA figure applies only at 15–45 °C at 4.2 V. The PKCELL LP-402025
sold as Adafruit 1317 has a two-pin JST-PH lead and specifies a 0–45 °C
charge range, 30 mA standard charge and 150 mA quick charge. For both thin
packs, confirm maximum thickness after cycling, installation allowance and
the exact available assembly before using the nominal pouch dimensions in
a clearance calculation. Neither is approved as a substitute.
[LP402025JU](https://www.jauch.com/downloadfile/5bf52a2c9e0a56365230449b91ace5d17/matd_246483_20200507_140mah_-_lp402025ju_1s1p_2_wire_50mm.pdf)
· [PKCELL specification](https://cdn-shop.adafruit.com/product-files/1317/C1515_-_Li-Polymer_402025_150mAh_3.7V_with_PCM.pdf)

References: [TI BQ25185](https://www.ti.com/product/BQ25185),
[ADI AN-171 reverse-polarity operation with a charger](https://www.analog.com/en/resources/app-notes/an-171.html),
and the [v0.6.5 architecture](remediation-v0.6.5.md).
