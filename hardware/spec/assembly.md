# Hojicha44 v0.6.6 assembly guide

The current package is for engineering review. Use inert battery gauges for the
shallow tubs and a current-limited simulator for electrical bring-up. Follow
the qualification register before ordering a complete keyboard or connecting a
pack. [Hardware specification](hardware.md) · [Qualification register](qualification.json)

## Mechanical and carrier assembly

1. Use matching Left and Right carrier outputs. Check the printed alignment
   sheet and confirm clip retention on a coupon cut from the intended 1.20 mm
   polycarbonate.
2. Populate the 21 bottom-side SOD-123 diodes per half, with the cathode stripe
   on the marked side. For full electronics PCBA, the top layer also carries
   F1, Q1–Q4, R4–R6 and C1. Use the BOM, placement and stencil for the chosen
   assembly option. The hotswap sockets, headers and other through-hole parts
   are fitted separately. [CAM and order guide](../pcb/MANUFACTURING.md)
3. Install the Choc sockets and check the contacts and locating posts. Fit
   the side-entry JST, slide switch, optional debug jack, controller sockets
   and type 45 encoder. Pin 1 at the JST is positive. Trim slide-switch
   leads to a finished projection of at most 3.25 mm below the PCB top.
4. Fit the plate and switches with the clips engaged. Seat the magnet
   pairs with attracting polarity and fit the upper and lower Poron pads.
   Check the switch and port sweeps with the cover seated. Fit the
   4.65 mm square-recess knob and M2 × 4 axial screw. Check screw reach,
   retention, the 0.70 mm push reserve and the nearest keycap through rotation.
5. The Jauch reference takes the deep well and a support plane at least
   5.85 mm below the surrounding underside. Use wear-resistant insulation,
   smooth edges, strain relief and a relaxed lead around the inward PCB edge.
   Fit the powered reference only after the battery and fault gates close.
   For an inert LiPol or GlobTek fit trial, use the matching shallow mock-up
   and compressed feet of 2.05 mm or 1.65 mm respectively. [Case specification](case.md)

## Reference controller and harness

This applies to the v0.6.6 simulator and Jauch electrical reference. Use a
genuine nice!nano v2. Identify the physical module revision and trace the
connections before work. Disconnect USB and pack power.

1. Confirm U2 pin 15 is grounded. Fit BQ24079RGTR in place of U2, retaining
   VIN, BAT, OUT bypass and CE, EN2 and SYSOFF connections. Isolate U2 pin 6
   (EN1) from VDDH and strap it to ground. Confirm EN2 low, JP1 open,
   TMR floating and USB100 selected. Fit 7.68 kΩ ±1% at R11.
2. Remove fixed TS-to-ground R1 and route the TS land to the remote
   temperature network. Leave U3 and C21 in their factory configuration.
   Verify USB100 and 4.059–4.141 V on each module with a simulator.
3. The three-way JST PH harness uses pin 1 for pack positive, pin 2 for pack
   negative and pin 3 for a physically separate pack-positive sense lead
   through 1 kΩ at the pack end. Keep pins 1 and 3 separate at the connector.
   Use insulated external splices, support the leads at the tub, and leave the
   pouch and PCM wrapping intact.
4. Attach the insulated temperature network against a flat pouch face
   beside the wire exit. Run dedicated VDDH, GND and TS leads to the sensor.
   Qualify retaining pressure and sensor thermal tracking.

| Sensor connection | Part or setting |
| --- | --- |
| TMP390A2DRLR pin 1 to pin 3 (GND) | 1.87 kΩ ±1%, 38 °C hot |
| Pin 2 to GND | 18.7 kΩ ±1%, 5 °C cold, 5 °C hysteresis |
| Pin 5 to local VDDH | Bypass locally with 100 nF to GND |
| Pins 4 and 6 to TS_LOCAL | Pull TS_LOCAL to local GND with 10 kΩ ±1% |
| DMN2004K-7 pin 3 to module TS, pin 2 to TS_LOCAL | Pin 1 to local VDDH after the harness, 100 kΩ gate-to-local-GND |

Keep the sensor joints beside the reference pouch in the tail passage.
The polarity circuit uses 100 kΩ for R4/R5, 47 kΩ for R6 and 1 nF C0G for C1.
The resistor paths are live with a correctly connected reference pack in OFF.

## Bring-up and service

- Inspect the diode, JST and MOSFET orientation. Use the generated pinout
  and the [first-article qualification](first-article.md) for continuity,
  polarity, hot-plug, thermal fault and charge checks.
- Boot both halves with USB and the battery absent. Flash the corresponding
  per-half UF2 from one keymap variant. Confirm the right joins the left
  over BLE, then test host BLE and left USB HID. The reset UF2 is a separate
  service image. [Firmware guide](../../firmware/README.md)
- Keep the narrow-pack mock-ups unpowered while the finished pack envelope,
  wire path, connector and charger compatibility are being qualified.
  The stock LiPol JST SH and GlobTek Hirose DF65 cannot mate with the
  reference carrier JST PH.
