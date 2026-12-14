# Two-wire breaker qualification record

The LTC4368-1 candidate is a held electrical design for the LP272247
and nPM1304 VBAT interface. It is excluded from the active carriers.
Use a current-limited pack simulator for qualification. Fabrication and
live-battery bring-up remain on hold.

## Fault criteria

Ordinary reversed insertion, factory wire reversal and rapid contact
sequence changes must leave the pack and PMIC within their safe
electrical and thermal envelopes, with USB present or absent. A keyed
housing reduces orientation errors. It cannot detect reversed crimps.
Use authenticated pack pinout drawings and voltage-polarity inspection
at incoming inspection and assembly.

IEC 62368-1 Annex M treats reverse charging as a battery hazard and
includes reversed orientation plus a single charging-circuit failure
where reverse charging is judged possible. Retain that combination in
qualification given the serviceable pack and the credible wrong-crimp
case. The safety criterion is prevention of a battery hazard, even when
a component fails and the keyboard loses functionality. No requirement
for continued operation during the combined fault is assumed. Applicability
and compliance are end-product decisions.
[IEC 62368-1 clauses](https://citationregulator.vofoxsolutions.com/iec/120)
· [IEC explanatory report](https://citationregulator.vofoxsolutions.com/iec/125)

The digital screen uses −0.3 V as a conservative lower design guardrail
and 4.65 V as the nPM1304 recommended upper VBAT limit. It requires
less than 10 µA after settling in reverse, less than 10 µA protection
consumption and 2.50 V at VBAT in the loaded 2.75 V pack case. A bench
fault replay must additionally bound maximum instantaneous VBAT, each
FET's VDS/VGS and current over time, resistor pulse energy and pack
charge/removal transient limits. Obtain the actual pack pulse envelope,
temperature-dependent source impedance and PCM behavior first. 260 mA
continuous discharge is only a reporting threshold for pulse duration.
[Nordic VBAT range](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/recommended_op_conditions/doc/recommended_op_conditions.html?contentId=SeRkZ2_piSR6Tz_XWv2jFg)

## Implemented candidate

Eight protection parts across six part types, plus the existing-function
physical switch. A two-pin JST SH and separate sensor interface can be
used without PACK_ID. This schematic assigns pin 1 positive for the
fixture only. Match the actual supplier polarity before specifying the
header on a carrier. Opening SW1 removes the pack from the whole path
in either direction, including charging, consistent with the active
carrier's OFF behavior.

The LTC4368-1 uses a 0.27 Ω sense element in both directions. At 1%
resistor tolerance the datasheet's 40–60 mV forward range gives
approximately 147–225 mA. The −42 to −58 mV reverse range gives
154–217 mA in magnitude. These are trip thresholds, with additional
dynamic overshoot and test-condition dependencies. Two output-facing
NMOS blocking junctions address a pass-device short with a reversed
pack. They share a controller, so controller failures still need
separate review. The third FET is neither an independent voltage
detector nor a substitute for pack PCM. There is no 2.2 Ω ballast or
PPTC in this research schematic. Independent protection for faults
upstream of the shunt and coordination with the PCM remain open.
[ADI LTC4368](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4368.pdf)

The fixture predicts about 41 mV at 100 mA across the sense resistor
and three 48 mΩ model channels. This omits switch/contact and PCB drop.
The isolated OFF model yields picoamps from its idealized switch.
A hardware leakage bound still requires the switch insulation and
assembled leakage across contamination and humidity. In the conducting
state the controller estimates are 81.2 µA typical and 227 µA using
datasheet pin-current maxima under their specified conditions. This
alone fails the enabled protection target. Electronic shutdown alone
would not guarantee the OFF target.

## Experiment comparison and remaining qualification

The comparator/NAND experiment is retained as a reference. Its off
gate margin is the difference between the Schottky-fed logic rail and
the common source, plus the logic high-level drop. Those drops are
not guaranteed below the 0.3 V minimum magnitude of the DMP1045U
threshold over all relevant conditions. Even meeting threshold would
not demonstrate low drain current. The TLV7032 specifies about 200 µs
typical power-up time in addition to its propagation delay. The old
3/10 µs model therefore screens only a biased comparator. Its 1/4 µA
aggregate bias inputs omit independently bounded diode, gate, dielectric
and partial-power leakage. Neither model establishes a worst-case
less-than-10-µA claim for that experiment.
[TI TLV7032](https://www.ti.com/lit/ds/symlink/tlv7032.pdf)
· [Diodes DMP1045U](https://www.diodes.com/datasheet/download/DMP1045U.pdf)

The common fixture can run either design without using the old
historical 3.75 A setup as a direct comparison. It is a limited CV/CC
source and selectable VBAT capacitance, with no model of the PMIC's
negative clamp or internal fault recovery. The LTC4368 behavioral
driver and MOSFET channels rank fault cases. They cannot establish
current limits, pulse SOA, gate timing or qualification. The active
design remains held because fast reversal can drive VBAT below the
design limit, a prebiased charger can interrupt charging in the model,
and enabled protection exceeds the leakage target. Verify actual
silicon with a supplier-qualified model or bidirectional pack simulator
before considering carrier integration.

The script's default run reports modeled regressions and open gates.
Use `python3 tests/battery_breaker_checks.py --accept --compare PATH_TO_DMP1045U.lib`
to fail the acceptance command while any gate remains open. The old
shorted-FET test remains a negative control in its original runner.

In the 25 °C common fixture, the USB-powered reverse transition
produced 10.18 A for 2.41 µs above 260 mA in the breaker screen
versus 1.68 A for 26.5 µs in the previous prototype. The corresponding
first-100-µs exposures were 1.15 × 10⁻⁴ and 9.13 × 10⁻⁶ A²s.
The breaker's adverse USB case reached −1.35 V at VBAT. The 25 °C
breaker result implies about 31 µJ in the sense resistor over that
window if its current equals the pack current. That approximation
excludes transient displacement and controller current. The largest
screened output-side FET VDS was about 8.23 V in a shorted-peer case.
Neither number establishes safe FET SOA or pack pulse behavior.

With USB and a static reversed pack, the separate Q1/Q2/Q3 shorts
gave 8.90/7.14/7.14 µA of modeled sustained reverse current. The
fixture carried approximately 100 mA charge after normal connection,
while the nominal prebiased case settled at only about 4.7 mA.
KiCad exported the standalone netlist and reported zero ERC findings.
The acceptance runner rejected the candidate.

A load-only ideal diode interrupts the required charging direction.
The Analog Devices AN-171 charger-aware designs support both
directions, but their reverse hot-plug discussion shows transient
conduction before cutoff. With a two-wire interface, USB backfeed
can also hold the connector node up after unplugging. A replacement
must exercise removal, prebias and reconnection rather than assume
its sense node follows a disconnected battery. The integrated
breaker avoids the comparator/NAND turn-off stack but fails the
pulse and enabled-current objectives above.
[ADI reverse protection for chargers](https://www.analog.com/en/resources/app-notes/an-171.html)
