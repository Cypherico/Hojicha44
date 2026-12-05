# Hojicha44 v0.6.4 electrical remediation

Historical engineering record. Use the [current hardware specification](hardware.md)
and [assembly guide](assembly.md) for the working design.

The assignment started at `50f166ed8efc7ad07729dc35a3a50cf403406518`.
The v0.6.4 [fabrication manifest](../pcb/releases/v0.6.4/MANIFEST.txt) records
its board-source commit, `23795414ea91234e7986c01bd1dc65d9fe6cd41e`. The electrical prototype requires a reworked controller
and a purpose-built battery and temperature harness on each half. Keep the pack
disconnected during carrier bring-up.

| Component | Exact MPN | Reason for selection | Supporting specification |
| --- | --- | --- | --- |
| Encoder | Elma E33-VT610-M01T | Gold-plated rotation and push contacts, 16 PPR, 32 detents, vertical THT and 6 mm D shaft | [Elma data and drawings](https://www.farnell.com/datasheets/3680775.pdf), [ordering reference](https://www.radwell.com/Buy/ELMA%20ELECTRONIC/ELMA%20ELECTRONIC/E33-VT610-M01T) |
| Encoder loads | 3 × Yageo RC0603FR-0710KL per half | 10 kΩ ±1% on each contact, as in Elma's reference circuit | [Yageo RC series](https://yageogroup.com/component-documentation/download/specsheet/RC0603FR-0710KL) |
| Battery | Jauch LP502030JH+PCM+2 WIRES 50MM, 2464844 | Protected 250 mAh minimum, 125 mA charge limit, specified after-cycling dimensions | [Jauch specification](https://www.jauch.com/downloadfile/5bf52a1a232e7aaef7e84c3116561e20c/250mah_-_lp502030jh_1s1p_2_wire_50mm.pdf), [DigiKey](https://www.digikey.com/en/products/detail/jauch-quartz/LP502030JH-PCM-2-WIRES-50MM/9560976) |
| Controller | Genuine nice!nano v2, reworked | Preserves nRF52840 GPIO, USB and existing firmware compatibility | [Nice Keyboards v2 schematic](https://nicekeyboards.com/docs/nice-nano/pinout-schematic/) |
| Charger | TI BQ24079RGTR with TMP390A2DRLR pouch monitor | 4.059–4.141 V regulation, ≤100 mA USB100 input and switch-controlled pack connection | [TI charger](https://www.ti.com/lit/ds/symlink/bq24079.pdf), [TI temperature switch](https://www.ti.com/lit/ds/symlink/tmp390.pdf) |
| Series protection | Littelfuse 0467.250NRHF | 250 mA one-time fuse, 32 V, 50 A interrupt | [Littelfuse 467](https://www.littelfuse.com/assetdocs/fuse-467-datasheet?assetguid=4a59f034-1cca-460e-a5ba-e1e66247c76d) |
| Reverse polarity | 2 × Diodes Inc. DMP1045U-7 and 2 × DMN2004K-7 per half | Opposed body diodes and independent battery-positive proof for bidirectional connection | [PMOS](https://www.diodes.com/datasheet/download/DMP1045U.pdf), [NMOS](https://www.diodes.com/datasheet/download/DMN2004K.pdf), [ADI application note](https://www.analog.com/en/resources/app-notes/an-171.html) |

## Encoder electrical and mechanical integration

The Alps EC11E15244G1 specifies 1–10 mA resistive for rotation, with alternate
resting detents both open and both closed. Its separate push minimum is
500 µA at 5 V. Nordic's 11–16 kΩ internal pulls produce 0.206–0.300 mA at
3.3 V. The v0.6.3 external-pull trial corrected phase current and exposed the
remaining 5 V push rating gap. A dedicated 5 V supply with GPIO translation
would require a separate wetting rail and a defined tolerance from Alps. Bourns
PEC11S has a similar 5 V rating. The Same Sky C14 would require a panel mount,
regulated encoder supply and decoder changes for 4 or 8 pulse periods. Elma
specifies maximum 15 V and 10 mA resistive for both sets of gold contacts and
shows a 10 kΩ pull-up per contact. [Alps](https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/)
· [Bourns](https://www.bourns.com/docs/product-datasheets/PEC11S.pdf)
· [Same Sky](https://www.sameskydevices.com/product/resource/c14.pdf)
· [Elma](https://www.farnell.com/datasheets/3680775.pdf)

- The U3 bypass ties carrier VCC to the MCU's VDD at C21. Inputs remain on
  that same rail at 1.70–3.60 V, including regulator tolerance and dropout.
  The GPIO limits are 0.30 × VDD low and 0.70 × VDD high. With ±1% initial
  resistor tolerance and ±100 ppm/°C over −20 to +60 °C, the loads span
  9.855–10.146 kΩ. A closed phase spans 0.167–0.365 mA including Elma's
  10 Ω maximum. A closed push spans at least 0.166 mA with a 100 Ω contact
  and return acceptance limit, which is a design allowance since Elma does
  not publish a separate push contact resistance. At that limit the low
  is below 0.011 × VDD. A 10 µA input leakage allowance leaves the open
  voltage at least 0.94 × VDD. Measure the open and closed levels on both halves.
- Each resistor dissipates at most 1.32 mW, against a 100 mW rating. Both
  phases closed draw at most 0.731 mA, or 1.096 mA including push.
  ZMK disables all three internal pulls. If a debugging configuration
  enables the internal pulls, the parallel path brings the maximum to
  0.693 mA per contact. The nominal 3.3 V detector produces about 0.33 mA
  per closed contact. [Nordic GPIO data](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/gpio.html)
- The existing ZMK quadrature state table works with the E33's two dry
  contacts. The E33 makes 64 physical transitions per turn. The pinned
  `behavior_sensor_rotate_common.c` truncates `360 / triggers_per_rotation`
  to integer degrees. Configuring 64/32 would accumulate error because
  the threshold becomes 11 while one detent adds 11.25. The firmware uses
  60/30 as decoder scaling. Each valid edge adds 6 decoder degrees and
  each event requires 12, giving 32 events per full mechanical turn.
  The direct push GPIO keeps its existing debouncer. The rotary inputs
  have no added timing network, leaving the phase interval available to
  the decoder. Check bounce, direction, and one event per detent through
  Elma's 60 rpm operating limit on the first article. [Elma quadrature and interface](https://www.farnell.com/datasheets/3680775.pdf)
- The shaft-centred footprint has five Ø1.00 mm plated finished drills on
  2.54 mm pitch, in the order B, push sense, push return, C, A as viewed
  from the component side. The bent terminal row is 6.85 mm from the shaft.
  The two isolated plated clip slots are 1.60 × 2.60 mm, long axis
  perpendicular to the terminal row, with 10.70 mm centre spacing. Use
  the drawing's DIN ISO 2768-m tolerances and confirm the finished round
  ends and clip fit. A 1.20 mm ±10% carrier stays within Elma's 1.0–1.5 mm
  range. The original 1.60 mm board could exceed that maximum. Solder
  both spring clips with the housing seated flush. The shaft axis is unchanged.
- The resized plate window clears the south-facing leads. The narrow cover
  opening clears the E33 body and threaded bushing through suspension travel.
  The type 01 shaft is Ø6 mm with a 4.5 mm D dimension, 16 mm long above
  its thread. Its tip sits approximately 26.9 mm above the PCB. The existing
  Ø6.15 mm knob bore and 7.2 mm engagement remain compatible in the model.
  The enclosure and bore checks use dimensioned gauges. Qualify the actual
  seating, clip retention, knob engagement and switch travel on samples.
  [Elma mechanical drawing](https://www.farnell.com/datasheets/3680775.pdf#page=2)

## Battery, charging and protection

The charger, pouch harness, pack cavity and protection circuit carry forward
from the v0.6.3 power design. Use its [exact controller rework, pack assembly
connections, switch-state analysis and SPICE record](remediation-v0.6.3.md#charger-and-pack-assembly)
with the v0.6.4 carrier, encoder and BOM. The v0.6.3 encoder section and
fabrication order are historical.

- The Jauch two-wire protected cell accepts 4.20 V, up to 125 mA charge and
  250 mA discharge, with a 0–45 °C charging range. The PCM has overcharge,
  overdischarge and overcurrent protection. The 32 × 20.5 × 5.4 mm maximum
  after cycling fits in the 35 × 23 × 6.10 mm insulated bay, with the
  harness tail and strain relief beside the pouch. JST PH pin 1 carries
  pack positive, pin 2 ground and pin 3 separate battery-end positive sense
  through 1 kΩ. [Pack limits and drawing](https://www.jauch.com/downloadfile/5bf52a1a232e7aaef7e84c3116561e20c/250mah_-_lp502030jh_1s1p_2_wire_50mm.pdf)
- Replace the module charger with BQ24079RGTR. The 7.68 kΩ ±1% ISET
  programs 103–128 mA, and the separate USB100 configuration limits total
  input to 90–100 mA. Pack charge is at most 100 mA and precharge is
  approximately 9.0–13.9 mA. Termination is 2.7–4.0% of programmed current
  in USB100, subject to the charger's termination conditions. Thermal
  regulation starts at 125 °C junction. The pouch TMP390 monitors 5/38 °C
  and replaces the module's fixed resistor. Verify actual startup and
  sensor power-loss behavior with an instrumented simulator fixture before
  connecting a cell. USB powers the module in either switch position.
  The cell can charge and supplement USB with the switch ON. OFF opens
  the pack path even with USB connected. [TI charger behavior](https://www.ti.com/lit/ds/symlink/bq24079.pdf)
- The 0603 0467.250NRHF protects against sustained downstream shorts.
  The normal charge ceiling and conservative discharge design budget are
  each 100 mA. The discharge budget is an acceptance limit for the reworked
  module, and includes the 1.10 mA worst-case encoder load and the sense
  circuits. Charging and supplement discharging run in opposite directions
  through the fuse. Littelfuse's 70 °C example gives a conservative 150 mA
  continuous limit for this part. The fuse is rated to open within 5 s at
  500 mA and within 0.2 s at 750 mA at 25 °C. A nominal 0.565 Ω cold fuse
  drops 57 mV and dissipates 5.7 mW at 100 mA. The 1.85 A brief insertion
  model gave 1.94 × 10⁻⁵ A²s over the first 100 µs, compared with the fuse's
  0.0014 A²s nominal melting integral. The pack PCM threshold is 1–6 A.
  Obtain the available fault current with a failed PCM and verify pulse
  energy, normal peaks and protection coordination at temperature before
  battery use. An opened fuse is replaced after correcting the fault.
  [Littelfuse fuse limits and curves](https://www.littelfuse.com/assetdocs/fuse-467-datasheet?assetguid=4a59f034-1cca-460e-a5ba-e1e66247c76d)
- The common-source opposed PMOS pair conducts both ways when the fused
  positive and separate PACK_ID are high. The gates are returned to the
  shared source when either sense fails. The static reverse state can apply
  8.34 V across a 12 V FET, within its rating. Gate drive is bounded to
  about 4.2 V against ±8 V. At 100 mA and 75 mΩ per FET the drop is 15 mV
  total and dissipation is 0.75 mW per FET. Simulation confirmed both
  current directions and isolation of RAW with reversed or absent battery.
  The reversed connector still sources about 0.42 mA through its passive
  detector. The nominal skew and reversed reinsertion cases produced about
  13.2 and 20.3 mA pulses respectively in the rerun. Physical simulator tests must cover
  transient inrush and hot insertion, stuck FETs, interrupted sense and fuse
  coordination before any real pack fault test.

## Digital verification

- KiCad 10.0.6 reported zero ERC errors and four documented isolated-spare
  warnings per half. DRC reported zero unwaived violations and zero
  unconnected nets, with the exact set of 50 checked footprint comparisons
  per half. PCB and schematic comparisons matched all 151 physical pin
  assignments across 52 named nets per half.
- Static checks, PCB outline and footprint checks, silk audit and the
  release negative controls passed. The released CAM contains both inner
  copper layers, separate plated and non-plated drill files and the two
  encoder slots on each half. The fabrication gate validated placement,
  purchasing BOM and the diode-only solder paste subset.
- The regenerated plate artifacts matched source. All four fresh STEP
  models matched the recorded CAD within the existing volume tolerance.
  Solid, surface, bore and mirror checks passed. The encoder and knob
  gauges showed zero interference at both travel limits. The battery
  gauge showed zero case overlap and 0.35 mm clearance to the deepest
  moving joint. The trim-length switch fit passed and the stock-lead
  negative control interfered in both tubs.
- The ZMK decoder calculation returned 3,200 detent events after 100
  turns in each direction with zero accumulated error. The engineering
  review archive records the fresh per-variant firmware builds and hashes.
- The rerun of the unchanged protection model returned 100.89 mA in the
  discharge scenario, 94.23 mA in the charging scenario, and 0.420 mA
  detector draw with reversed battery. The carrier battery node stayed
  at 4.141 V with USB and about −0.53 mV without USB in the reverse cases.

## Disposition

| Issue | Disposition |
| --- | --- |
| ELEC-01 Encoder circuit | **Design corrected; physical qualification pending.** Both contact ratings cover the implemented supply and loads. Verify voltage and decoded events. |
| MEC-02 Encoder mounting | **Design corrected; physical qualification pending.** Verify clip fit and retention on a finished coupon and check the installed knob. |
| BAT-01 Battery | **Design corrected; physical qualification pending.** Check the actual pouch, harness, sensor and strain relief through assembly travel. |
| Charging | **Design corrected; physical qualification pending.** Verify controller rework, USB100, TS startup and cutoff, and charge behavior across temperature. |
| BAT-02 Series protection | **Design corrected; physical qualification pending.** Verify thermal derating, normal inrush and fault coordination. |
| BAT-03 Reverse polarity | **Design corrected; physical qualification pending.** Verify polarity, absent battery, contact skew, switch states and USB states with a current-limited simulator. |

No hardware measurements or battery-connected operation have been performed.
The [qualification register](qualification.json) retains fabrication,
powered bring-up, pilot and public distribution holds.
