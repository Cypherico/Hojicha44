# Hojicha44 v0.6.5 hardware refinement

Historical engineering record. Use the [current assembly checklist](first-article.md) for fabrication-sample assembly.

Baseline v0.6.4 on main, `c1f7fd538280f86141ccd068e941b53c58834790`.
See the [PCB fabrication manifest](../pcb/releases/v0.6.5/MANIFEST.txt) and
[case, plate and knob manifest](../case/print/v0.6.5/MANIFEST.txt) for release provenance.
Maintain the [physical qualification holds](qualification.json).

## Linux regressions

The plate job could not find the three-pin JST because its local resolver ended
at a macOS-only KiCad path. The plate now uses the PCB generator's repository
lookup and coordinate frame. The test substitutes an unavailable system
library and checks that the JST resolves to the repository geometry.

In the CAD job, the exact failing command was `sha256sum --check` on the
KiCad 10.0.6 S3B-PH-K STEP, before `check_component_fit.py` executed.
The remote logs and the regenerated STEP/STL diagnostic archive showed that
the geometry comparisons and negative controls passed. The workflow now pins
the correct hash for the upstream model. Both jobs passed on the regression
commit without geometry tolerance changes.
[Original failed run](https://github.com/Cypherico/Hojicha44/actions/runs/47486584897)
· [Linux regression verification](https://github.com/Cypherico/Hojicha44/actions/runs/47500673796)

## Low-profile encoder

Use Elma E33-VT6C2-M45T (Farnell 3935226, Newark 30AK6031). Farnell listed
15 in stock, MOQ one. The 5 mm long, 4.5 mm square type 45 shaft takes an
axial M2 × 0.4 screw. Use the generated Ø16.8 × 7.4 mm cap and an ISO 14580
M2 × 4 screw. The 4.65 mm square recess is 5.15 mm deep. Nominal shaft
engagement is 5 mm and screw engagement is 2.8 mm. Inspect the recess and
screw reach before assembly.
[Elma dimensional and electrical data](https://www.farnell.com/datasheets/3680775.pdf)
· [Farnell stock](https://uk.farnell.com/elma/e33-vt6c2-m45t/rotary-encoder-mechanical-incremental/dp/3935226)

| Assembly | Body top above PCB | Shaft tip above PCB | Installed knob and reference cap height above PCB |
| --- | --- | --- | --- |
| v0.6.4 type 01 | 5.55 mm | 26.90 mm | 28.90 mm knob with 7.2 mm engagement |
| v0.6.5 type 45 | 5.55 mm | 15.90 mm | 18.30 mm knob with 5 mm engagement |
| Choc KLP Lamé | | | 11.14 mm reference cap peak |

The knob is 10.60 mm lower and still stands 7.16 mm above the reference caps.
The level difference follows from the 5.35 mm threaded bushing and the space
needed for the screw, socket wall and 0.7 mm maximum push travel. The type 03
is a 6 mm D shaft with 8.5 mm length and single-unit distributor lead time.
Types 15, 30 and 37 offer 10.5, 11 and 8.5 mm shaft projections respectively.
Threadless or SMT Elma configurations require a different mounting footprint
or a specifically sourced short-shaft configuration. The stocked type 45
uses the existing 1.20 mm carrier thickness, plated slots and plate and cover
openings. Its PPR, detents, gold contacts and switch ratings match the earlier
electrical envelope. The nRF52840 internal 11–16 kΩ pulls supply each contact from its own GPIO
rail; carrier VCC is unused. The Elma gold-plated contacts specify only
maximum voltage and current and its interface example uses 10 kΩ loads.
At 1.7–3.6 V, closed-contact currents span 0.106–0.327 mA before the
conservative 100 Ω push-contact allowance. With that allowance the low is
at most 0.91% of the rail. A 10 µA input leakage allowance puts the open
node at or above 90.6% of the rail. The GPIO thresholds are 30% and 70%.
All three closed draw at most 0.982 mA. This keeps both sets of contacts
within their ratings and eliminates the U3 bypass. The ZMK integer decoder
scale is unchanged. Qualify real switch bounce, contact resistance and edge
counts with both hands. The independent push input remains debounced.
[Nordic GPIO characteristics](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/gpio.html)


## Resettable protection

F1 is Littelfuse 1206L020/30YR, an orderable 1206 PPTC. Its 20 °C hold and
trip ratings are 200 and 420 mA. It holds 140 mA at 60 °C, leaving 40 mA
above the inherited 100 mA charging limit and 100 mA discharge design
budget. The 160 mA family part holds 100 mA at 60 °C and leaves no margin.
Voltage and available-fault ratings are 30 V and 100 A. The data give
0.65 Ω minimum initial resistance and 2.6 Ω maximum resistance one hour
after trip. The latter is a cooled recovery bound. At 100 mA it corresponds
to 260 mV and 26 mW. Maximum opening time is 0.10 s at the specified 8 A
test point. The typical time/current curves guide lower-current analysis.
[Manufacturer characteristics](https://www.mouser.com/datasheet/2/240/Littelfuse_PTC_1206L_Datasheet_pdf-2956225.pdf)
· [Assembly stock](https://jlcpcb.com/partdetail/Littelfuse-1206L02030YR/C3761078)

The PPTC sits after the back-to-back polarity switches and before the slide
switch. Both gate-enable inputs are upstream of the PPTC. This preserves
gate bias when the polymer resistance rises. The pack PCM protects the
segment upstream of F1 and may clear a short before F1, depending on the
actual PCM's 1–6 A trip threshold and pack impedance. F1 limits downstream
faults. It passes residual current after trip. A first approximation using the
datasheet's typical 0.6 W fault-state dissipation is about 143 mA into a
short from a 4.2 V source. This is not a guaranteed thermal or current limit.
Cooling can be impeded by USB and the persistent fault. Disconnect both
sources, remove the fault and let the PPTC cool before restarting.

Ngspice used the vendor PMOS/NMOS models, 0.35 Ω pack ESR, switch resistance
and timing-independent PPTC resistance sweeps. A clipped 100 mA CC/CV branch
approximated the BQ24079 BAT port. With −4.2 V reversed, the static pack
terminal current was about 0.42 mA through the input pull-down, and the
charger node stayed at 4.141 V with USB and close to zero without it. An absent
pack or missing ID opened the MOSFET path in both switch states. With a
0.05 Ω load and PPTC resistance swept from 0.65 to 1000 Ω, total modeled
battery-terminal fault current fell from 3.46 A to 5.5 mA, while the PMOS gate
drive remained 2.88–4.20 V. In a modeled reversal with the ID contact opening 0.5 ms before the
reversed power contact, the charger node stayed at or above 4.140 V
and the reverse-contact pulse peaked at 6.5 mA. These are electrical
operating-state and contact-skew models. Use a
current-limited simulator for actual PPTC trip/recovery, startup, sustained
fault, contact skew, MOSFET stress and pack PCM coordination. Charger
precharge and the full thermal loop remain physical checks.

## Charger, harness and battery packaging

The specified controller and power source remain the reworked nice!nano v2,
BQ24079RGTR, TMP390A2DRLR and Jauch LP502030JH+PCM+2 WIRES 50MM. Apply the
[v0.6.4 charging, harness and controller rework instructions](remediation-v0.6.4.md#charger-and-pack-assembly).
The three-pin keyed connection still carries independent pack polarity sense.
Use the v0.6.5 encoder and PPTC instructions above. Leave U3 installed and C21
untouched. The original module U2, R11, EN1 and TS rework still applies.

Move the existing DMN2004K-7 TS isolation MOSFET to the pouch-side sensor
assembly. Connect drain pin 3 to the incoming charger TS conductor, source
pin 2 to the sensor's TS_LOCAL node and gate pin 1 to the local sensor VDD
after the supply conductor. Keep the existing 100 kΩ gate-to-local-ground
pull-down. The module TS land connects directly to the harness conductor.
This makes an open supply wire deassert the isolation MOSFET as well as
powering down the TMP390. A disconnected TS wire opens the charger TS
circuit. An open sensor ground removes its normal return path. A shorted TS
wire to ground is interpreted as hot. Keep all harness conductors insulated
and strain-relieved. The TMP390's 5/38 °C settings and 5 °C hysteresis
carry forward. Validate combined sensor and charger timing during startup,
as well as tracking, connector interruptions and sensor attachment. The
digital sensor cannot establish that it is in thermal contact with the pouch.


An unmodified nice!nano can expose its stock charger to the same battery via
RAW. An independent carrier charger consequently needs isolation and either
separate USB input or a module with documented VBUS access. A BQ25185 is a
candidate for a separate power path and 4.1 V charge rail. That migration
requires a documented controller interface, USB routing and a verified pack
temperature window. Charger rework and the custom pack harness are still required. Simplifying them and closing the TMP390 startup case remain open. Keep the battery disconnected pending
instrumented qualification.

The unchanged rear well has a 35 × 23 × 6.10 mm pack envelope. The maximum
pack after cycling is 32 × 20.5 × 5.4 mm. The nominal modeled clearance is
0.35 mm to the deepest moving joint after allowing 0.40 mm travel. With an
assumed 0.20 mm adverse floor tolerance only 0.15 mm remains before other
unmodeled production variation. Qualify actual adhesive, insulation,
harness and tub dimensions. The nominal foot support plane is 12.20 mm below
the PCB top, giving 23.34 mm at the keys and 30.50 mm at the knob, versus
41.10 mm at the earlier knob. Well depth and the minimum 5.85 mm feet are
still required. The battery packaging height and wiring remain open.

## Manufacturing

For the full carrier-electronics option use `bom-electronics.csv`,
`pos-electronics.csv`, the raw front paste plot and the diode-only bottom
stencil. Use `bom-electronics-manual.csv` for sockets and through-hole
parts. Controller replacement and pouch harness wiring remain manual.
The diode-only option is still available as a separate order.

## Digital verification

KiCad 10.0.6 reported zero ERC errors, four documented spare-pin warnings,
zero unwaived DRC violations and zero unconnected items on each board.
All 145 pin assignments and 52 named nets per half match. Both 1.20 mm
four-layer cuts include split drill files, inner copper and the unchanged
encoder mounting slots. Both paste stacks and both assembly choices are
checked against the placement and manufacturing BOM.

The recorded tub and cover remained geometrically equivalent to fresh
exports. The knob and screw gauges fit the generated STEP. The full-travel
knob envelope cleared the case, with 3.13 mm minimum modeled projected
keycap clearance. Physical dimensions, ergonomics, charger safety,
fault behaviour and all aggregate release holds remain pending.
