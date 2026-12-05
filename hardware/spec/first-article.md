# Hojicha44 v0.6.5 assembly and first-article checklist

Use the [parts order list](../pcb/BOM_ORDER.md) and
[matching fabrication files](../pcb/MANUFACTURING.md). Check the
[qualification holds](qualification.json) before ordering or powering
a sample. Keep the pack disconnected until the simulator and temperature
qualification pass.

Use matching PCB, plate and case files from a single revision. Confirm connector
seating, cable fit and switch lead clearance on the first pair.

Print the [A3 fit sheet](../layout/fit-sheet-a3.svg) at 100% and measure its 100 mm calibration line. Use actual-size prints for the fit checks. Verify the 19.00 mm horizontal finger-column pitch and the 19.00 mm
vertical pitch within each finger column. Compare the PCB fit sheet with the plate DXF for switch
and encoder clearance.

For self-printing the case, use 100%-infill PETG with at least four
perimeters and calibrated XY dimensions. Print the tub open-face-up
and the cover underside-up. MJF PA12 is the reference fabrication process.
See the [case specification](case.md) for the stack and clearances.

## 0. Pilot batch

- [ ] **Build 5 half-pairs (10 halves)** for the pilot after the
  engineering sample passes. Allow spares for assembly and replacement:
  20 PCBs (10 halves + 10 spares), 20 plates, 12–15
  cases (3–4 printed spares per design). Ten assembled halves use
  210 switches, 210 hotswap sockets and 210 diodes before spares.
  Allow 12–14 cells, 80 tub magnets and 80 cover magnets plus spares,
  12 modules, and 20 PPTCs.
- [ ] **Measure the finished underside before ordering the case.** The
  floor is 4.65mm below the nominal PCB top. The Würth switch has
  4.70–5.10mm stock leads below its seating surface. For this floor,
  trim the three leads after soldering and inspect the joints. Measure
  from the PCB top to the lowest lead or solder point. The 3.25mm
  maximum leaves 1.40mm nominal clearance and 1.00mm with 0.40mm downward
  motion. Keep the area directly below the switch free of foam. Check the
  encoder, JST, sockets and actual gasket travel before adding foam.

Order the plate and encoder coupons, one PCB pair, and one tub/cover
set as the engineering sample. Complete this checklist before ordering
the pilot quantities.

## 1. Paper fit test (before ordering the batch)

- [ ] **Check the fit sheets against the current boards.** Export a
  board-sized SVG per half with KiCad. If making a PDF, center the SVG
  on paper at its stated dimensions in millimetres.
  ```sh
  mkdir -p out/fit
  for half in Left Right; do
    kicad-cli pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet \
      --scale 1 --black-and-white --layers Edge.Cuts,F.Silkscreen,F.Fab,F.Cu \
      -o "out/fit/Hojicha44-$half-fit.svg" "hardware/pcb/kicad/Hojicha44-$half.kicad_pcb"
  done
  ```
- [ ] **Switch coupon.** Have the plate supplier cut 13.9, 14.0, 14.1,
  and 14.2 mm square holes in the intended 1.2 mm polycarbonate.
  Verify the measured thickness is at most 1.25 mm. The nominal 14.0 mm
  opening must accept the switch, seat its ears flush, and retain the
  clip without rocking or lifting. Measure opening size, inside corner radius,
  plate thickness, and insertion, extraction and pull-out forces for several
  switches per opening. Record supplier tolerance and wear after repeated removal.
- [ ] **Encoder coupon.** Check that the Elma E33 and bent pin row pass
  through the 16.2 × 14.0 mm window. Test all plated holes and record the fit.
- [ ] Module footprint: place a real nice!nano on the print, pin-1/USB end
  to the notch edge. All 24 pads must sit on printed copper.
- [ ] Socket rows on print measure **15.24mm** apart, 2.54mm pitch.
- [ ] USB notch measures **11mm wide**; dry-fit the actual USB cable — with
  4.5mm sockets the plug sits above the PCB so 11mm is normally enough. If
  the housing hits the shoulders beside the notch, widen it to ~14mm. Plug
  axis rides high on 4.5mm sockets with a ~9mm-inboard shell, so verify the
  housing clears the plate top in the solid-board overlap zone (seating depth), not just the notch width.
- [ ] **Case port bores.** Seat the actual USB-C plug and its full
  overmold through the 14.0mm passage in a matching printed tub and
  cover slice. Test the low and high module positions and the full
  measured gasket motion. If debug TRRS is populated, check both plugs.
  Measure shaft reach, boot clearance at both ends and cable bend at the
  planned half spacing. Verify each routed PCB relief is behind the
  jack face with the actual fitted jack.
- [ ] **Power-switch aperture.** With the real switch installed, check that the
  cover seats against the tub without contacting the switch body and
  that the actuator is reachable across its full travel on both halves.
- [ ] **Magnets.** Dry-fit eight Ø4 × 2 mm tub magnets and eight
  Ø4 × 0.5 mm cover magnets per half. Seat the faces flush and check
  every station attracts before gluing. Check that the unloaded cover
  sits level at 3.20 mm. Install the padded assembly and check contact
  at all tabs, key travel, and cover movement during cable insertion
  and sideways loading. With the tub restrained, record straight-lift
  force with and without the plate. Require at least 14.7 N (1.5 kgf)
  with the loaded gasket stack on each half before approving the pilot.
- [ ] **Cover dry-fit.** Close the cover flush with the tub without
  rocking. Check that all top pads make contact and the keycaps travel
  freely. With the cover closed, confirm both plugs seat and both power
  switches can be operated.
- [ ] **Knob fit.** Verify shaft engagement, clearance above the cover at
  full press, and clearance from the nearest cap through a full turn.
  Use the knob matched to the reference encoder.
- [ ] Use the installed socket rows to check the maximum finished pack
  dimensions, including seam, PCM, insulation and wire exit. Dry-fit a
  gauge to that envelope before fitting the qualified pack. Reject a
  pack that needs force, seam compression or contact with pin tails to fit.
- [ ] Dry-fit the E33-VT6C2-M45T on a 1.20 mm coupon. Inspect two
  finished plated 1.60 × 2.60 mm slots and five Ø1.00 mm holes. Solder the
  anchor clips after confirming flush seating and lug corner clearance.
  Pull-test the anchors and inspect the solder joints. [Elma mounting drawing](https://www.farnell.com/datasheets/3680775.pdf#page=3)
- [ ] If TRRS is retained, compare the revised drilling at 1:1 with the
  actual jack and verify each contact with an inserted plug. At the nominal
  50.40mm face-to-face spacing, check both mating depths, boot fit in the
  10.5mm open bays, and cable routing.
- [ ] Remove the magnetic cover and test mating and unplugging the battery
  harness. If needed, lift the suspended assembly for access. Refit
  the cover and check the wire exit and bend. Test continuity
  and confirm pin 1 is pack positive on each half before connecting power.
  During a firm keypress, the connector and wires must clear the walls.
- [ ] Confirm the four-layer, 1.20 mm ±10% stack, 0.25 mm trace and 0.20 mm
  spacing with the fabricator. Confirm signal vias of 0.30 mm in
  0.65 mm pads and power vias of 0.50 mm in 1.00 mm pads.
- [ ] Approve the manufacturer's CAM for the two drill files. Confirm
  the controller and jack G85 slots are routed end to end and plated.
  Confirm the Choc and jack locator holes are non-plated. [Order guide](../pcb/MANUFACTURING.md)
- [ ] Approve the paper and CAM checks before placing the PCB order.
  Complete the bench checks on the sample before ordering the pilot.

## 2. Bare-board DMM (before soldering modules)

- [ ] ×2 **Polarity before first plug-in.** With the pigtail disconnected
  from the PCB, meter DC voltage on the finished pack harness. Put the
  positive probe on the contact that mates with PCB JST pin 1 (`+` mark)
  and the negative probe on the contact that mates with pin 2. Record
  a positive reading within the pack's specified voltage range. Check
  the unpowered board continuity from pin 2 to GND separately. Stop
  on an unexpected reading. Repeat for every replacement pack or harness.
- [ ] With USB and the pack disconnected, verify continuity across the
  switch common and RAW contacts in ON and isolation in OFF. Record
  the ON position on each half. Verify the full JST-to-RAW path with the
  battery simulator. The unpowered polarity MOSFETs block continuity.
- [ ] On a real nice!nano (not yet soldered), meter on continuity beep:
  RAW↔B+ short (<1Ω), GND↔B− short (<1Ω), RAW↔VCC open (OL, no beep).
  Power must enter via RAW; B+/B− holes stay open.

## 3. Assembly order (both halves)

- [ ] Fit 21 SOD-123 diodes per half on the underside. Match the band
  on each diode to its bottom silkscreen tick and verify the cathode
  connects to its row. Inspect solder and clearance before fitting sockets.
- [ ] Measure the installed socket stack before inserting the cell.
  Caliper from carrier PCB top to module PCB underside with all pins
  fully engaged. Accept a 4.5–5.0 mm gap and check clearance
  over the top-side components and for the USB plug. Measure the pack
  thickness separately for the lower bay.
- [ ] **Solder and assembly order**
  1. Fit and test the slide switch as described above.
  2. diodes (D_Lxx/D_Rxx, cathode tick to the row)
  3. **Choc hotswap sockets** (B.Cu, under each switch)
  4. Populate the carrier power SMT parts if omitted from factory
     assembly. Check F1 is Littelfuse 1206L020/30YR and inspect Q1–Q4
     orientation. Fit the two 12-position machine-pin socket strips.
  5. Solder the JST and Elma E33, plus the corrected jack if fitted.
     Trim the power-switch leads, inspect the joints and remove clippings.
  6. Dry-fit the module and battery-envelope gauge with power disconnected.
     Measure the socket gap and check the PCM, wire exit and sensor space.
  7. Follow the controller and harness instructions below. Check the lead
     route in the lower well and leave the pack unplugged.
  8. Attach the bottom and top PORON pads to each tab. Clip each Choc
     switch into the plate with its pins aligned to the matching socket.
  9. Mate the PCB to the switches while supporting the underside of
     each hotswap socket. Verify all switches seat fully.
  10. Lower the plate and PCB onto the eight gasket shelves.
  11. Fit the polarity-tested magnets with faces flush and adhesive cured.
  12. Seat the cover. Check all pad pairs contact, the cover stays flush
      and the PCB clears the floor throughout a firm keypress. Fit the matched
      type 45 knob with an ISO 14580 M2 × 4 screw. Verify the 4.65 mm square
      recess seats and the screw engages before checking full push travel.
- [ ] If a corrected debug jack is fitted, switch both halves OFF and
  disconnect both USB cables before inserting or removing a TRRS plug.
  The battery switches leave USB power available.
- [ ] Antenna end: 5mm copper-free respected, no case material within 3mm.
  Case shell near the antenna end must be plastic/wood — no metal, no
  carbon fibre (both detune/kill 2.4GHz).
- [ ] **Underside clearance.** Inspect all 21 diodes beside the hotswap
  sockets on each half. The PCB must clear the tub during a firm press.
  If using optional case foam, cut it away around the diodes and sockets.
  Verify the foam stays off those parts and does not limit gasket motion.
- [ ] Plate fit (DXFs in `hardware/plate/`): 1:1 print over the real PCB —
  every 14×14 cutout frames its switch footprint, the 16.2 × 14.0 mm window frames
  the encoder body, W1/W2 windows clear switch/module/JST/TRRS bodies,
  outline matches edge-for-edge including the USB notch. Seat one real
  Choc switch per region (corner/edge/thumb): clips engage, no rock.
  (Laser kerf enlarges cutouts ~0.1–0.2mm, so expect a slip fit, not
  interference — rock is the reject criterion. If loose in every region,
  the cutout tightens 14.0 → 13.9.)
- [ ] **Poron pads.** Use eight 7×4mm pads per side of the plate, per
  half, with 3.0mm stock below and 1.5mm stock above. Record the exact
  grade, measured sheet thickness, tolerance and adhesive for the lot.
  Keep the pads on the tabs and away from adjacent cutouts.
- [ ] **Gasket preload.** The 4.75mm shelf-to-cover distance allows
  3.55mm for the two pads beside the 1.20mm plate. For nominal 4.50mm
  free foam this gives 0.95mm total compression. Measure the PCB's
  actual rest height, clearance under load and contact at every tab.

### Controller rework

Use a genuine nice!nano v2 in each half. Identify the actual module revision
and trace the charger nets before rework. Work with USB and the pack
disconnected.

1. Confirm U2 pin 15 is grounded, then replace U2 with BQ24079RGTR. Keep
   the VIN, BAT and OUT bypass components and the CE, EN2 and SYSOFF
   connections.
2. Isolate U2 pin 6 (EN1) from VDDH and strap it to GND for USB100. Verify
   EN2 is low, JP1 is open, TMR floats and ILIM retains the USB100 setup.
   Replace R11 with Yageo RC0402FR-077K68L (7.68 kΩ ±1%).
3. Remove the fixed TS-to-GND resistor R1. Connect its TS land directly
   to the temperature harness. Leave U3 and C21 in their stock configuration.
4. Verify the changed connections and inspect for shorts. Fit the module
   in the carrier sockets with
   its USB end facing the notch.

The intended regulation range is 4.059–4.141 V with at most 100 mA into
the pack in USB100 mode. Verify it on both modules with a simulator.
[TI charger data sheet](https://www.ti.com/lit/ds/symlink/bq24079.pdf)

### Battery and temperature harness

Use Jauch LP502030JH+PCM+2 WIRES 50MM (2464844), JST PHR-3 and
SPH-002T-P0.5S contacts. Connect pin 1 to red pack power, pin 2 to black
pack return and pin 3 to independent pack-positive sense through an
AWG30 lead and Yageo MFR-25FBF52-1K (1 kΩ ±1%). Make the sense splice at
the pack end of the red lead, outside the pouch and PCM wrapping. Keep
pins 1 and 3 separate at the plug and carrier. Use 20 mm AWG26 stranded
extensions on the two power leads. Insulate each splice and the resistor,
strain-relieve the bundle, and inspect and pull-test each crimp.
[Jauch pack specification](https://www.jauch.com/downloadfile/5bf52a1a232e7aaef7e84c3116561e20c/250mah_-_lp502030jh_1s1p_2_wire_50mm.pdf)

Run three insulated AWG30 conductors from the module to the pouch sensor.
They carry GND, VDDH and TS. Build and insulate the following circuit at
the pouch end.

| Connection | Part or setting |
| --- | --- |
| TMP390A2DRLR pin 1 (SETA) to pin 3 (GND) | RC0603FR-071K87L, 1.87 kΩ ±1%, 38 °C hot |
| TMP390 pin 2 (SETB) to GND | RC0603FR-0718K7L, 18.7 kΩ ±1%, 5 °C cold and 5 °C hysteresis |
| TMP390 pin 5 (VDD) to local VDDH | GRM188R71C104KA01D, 100 nF bypass to local GND |
| TMP390 pins 6 (OUTA) and 4 (OUTB) to TS_LOCAL | RC0603FR-0710KL, 10 kΩ ±1% from TS_LOCAL to GND |
| DMN2004K-7 pin 3 (drain) to incoming module TS, pin 2 (source) to TS_LOCAL | Pin 1 (gate) to **local** VDDH after the harness wire, with RC0603FR-07100KL (100 kΩ ±1%) to local GND |

Attach the insulated TMP390 to a flat pouch face near the lead end for
thermal contact. Anchor strain relief to the tub and keep the thick joints
in the 8 mm tail passage beside the pouch. Never solder to the pouch or
its PCM. Verify temperature tracking, sensor startup and loss of TS,
VDDH or GND using the simulator before connecting a pack.
[TI temperature switch data sheet](https://www.ti.com/lit/ds/symlink/tmp390.pdf)

Lay the pouch flat in the lower bay with the leads facing inward. Check
the 35 × 23 × 6.10 mm installation envelope with a nonconductive gauge
before fitting a pack. The specified pack is at most 32 × 20.5 × 5.4 mm
after cycling. Allow for insulation, adhesive, the sensor, the seam and
future expansion. Restrain the edges without compressing the faces. Route
the sleeved leads around the inward PCB edge with a relaxed bend. Fit at
least 5.85 mm anti-slip feet to clear the existing well. Keep the pack
unplugged until the tests below permit battery bring-up.

With the switch OFF, USB still powers the module and the pack cannot
charge. The battery protection circuit remains powered by a connected
pack, with about 1.49 mA of calculated bias at 3.7 V per half. After
qualification, unplug the pack for storage. With the switch ON, USB
powers the module and can charge a connected pack when the sensor allows.
Without USB, the pack powers the module only with the switch ON.
[Standby analysis](power-baseline.md)

### Service access

- [ ] With power disconnected, practice accessing the module and cell.
  Lift the cover and suspended assembly as needed. Pull switches
  straight out with a puller and support the plate. Avoid levering
  against the plate. Record difficulty, damage, or excessive service
  time before approving the pilot.

## 4. Power-on

- [ ] Before connecting a pack, record its part number and revision,
  PCM, permitted charge limits, verified polarity and exact installed
  carrier PPTC. Measure the actual module's charge current on each
  half with a current-limited bench setup or battery simulator before
  the first pack charge. Check it against the pack limit. Test normal,
  absent and reversed pack states with USB present and absent. Verify
  PPTC limiting and recovery with a current-limited source. Include a
  disconnected temperature sensor and its cold and hot trips. Use a
  simulator for fault tests.
- [ ] Monitor the first charge of the qualified pack outside the
  enclosure. Record current, pack temperature, termination and
  resting voltage. Verify charging stops with the switch OFF. Check
  installed clearance, restraint and abrasion through full gasket
  travel before enclosing the cell.
- [ ] If TRRS debug jacks are installed, check continuity over a straight
  cable. Left TIP→right TIP, left RING1→right RING1 and sleeve→sleeve
  must measure <1Ω each. RING2 must remain open on both ends.
- [ ] Inspect solder, mask and edge registration at the USB notch
  shoulders and TRRS reliefs. Compare the physical boards with the
  matching-revision CAM preview. On printed covers, inspect the TRRS relief for
  cracking or permanent distortion after cable mating.
- [ ] ×2 Encoder: spin both directions + push click register; knob
  clears the cover rim and the nearest cap through full rotation +
  full push (skirt ≥0.9mm off the cover at max travel).
- [ ] Measure A/B and push contact current and static levels with the
  internal pulls and controller charging rework installed. Check 32 clicks and
  64 transitions per revolution in each direction on both halves.
  [Elma ratings](https://www.farnell.com/datasheets/3680775.pdf) · [Nordic GPIO specification](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/gpio.html)
- [ ] Stack height: verify the 4.5–5.0 mm mated controller spacing. Check the
  battery envelope and harness travel below the carrier separately.
- [ ] BLE range with battery and case: with cells fitted and halves in
  the gasket case, each half links and types at the intended desk distance
  (no dropouts); note the measured range.

- [ ] CPL: `pos.csv`/`pos-smt.csv` use KiCad convention (negated Y, board
  origin) — JLCPCB/PCBWay ingest KiCad CPL natively, do not flip axes.

## 5. Firmware bring-up (first flash)

- [ ] Flash each reworked nice!nano with the matching left/right UF2 via
  its USB bootloader with the packs unplugged. Verify both halves pair and report their matrix
  keys. Document a verified programmer and bootloader recovery procedure
  before using a full chip erase.
- [ ] Verify D16 is usable as GPIO on each half and check both encoder
  pushes send Mute to the host over BLE.
- [ ] Record each half's battery report, idle current and wake behavior
  with the exact firmware build and hardware used for the first article.
- [ ] To qualify deep sleep, build a trial pair with `CONFIG_ZMK_SLEEP=y`
  and `CONFIG_ZMK_IDLE_SLEEP_TIMEOUT=900000` in the shared shield config.
  On battery power, measure both halves before and after the timeout.
  Wake each half in both orders using a matrix key, measure reconnection
  time, and check the first keystroke and split input after wake. Repeat
  with encoder push and verify USB operation after wake. Adopt the
  setting only after the measured runtime and wake behavior are acceptable.
  [ZMK low-power states](https://zmk.dev/docs/features/low-power-states)
- [ ] D10/P0.09 is spare and the keyboard assigns it no pull or behavior.
  If needed, check continuity at its unpowered header contact. Exercise
  the populated D16 inputs with both encoder pushes after flashing.

## 5b. Firmware keymap checks

Use the [keymap guide](../../firmware/keymap.md) as the reference.

Record which variant was flashed: ________ (files:
`firmware/config/variants/hojicha44_<v>.keymap`; active = `firmware/config/hojicha44.keymap`).

Matrix/base:
- [ ] Two per-half type-throughs on the base layer (finger-by-finger on
  each 6-column half while the sample text is visible): every QWERTY
  letter and `` `~ | \ - ' [ { ] } , . : ; /`` appears exactly as
  printed. Record any missing key or incorrect binding.
- [ ] Both thumbs: Space (or Enter on right-space variants) and
  Tab/Backspace fire from the correct thumbs; Esc/Delete reachable.
- [ ] Encoder per layer: base = volume ±, L1 = scroll ±, L2 =
  previous/next track. Confirm each direction on both halves.
- [ ] Encoder push on each half sends Mute to the host. Complete the
  firmware bench with the two halves paired.

Home-row mods (all 8 home positions A S D F / ; L K J):
- [ ] For a cross-hand copy shortcut, hold right K and tap left C.
  Expect Command+C on macOS variants and Control+C on Windows/Linux.
  Repeat with Shift held on one hand while tapping letters on the other.
- [ ] Fast roll (type "asa", "dfd", ";l", "jk j" quickly): letters only,
  no stray modifier bursts (require-prior-idle doing its job).
- [ ] Same-hand chord: hold a home-row mod past ~0.3 s, then tap a
  same-hand key — the mod applies (balanced + hold-trigger-on-release
  path).
- [ ] Double-tap-hold a letter (quick-tap-ms): it repeats the letter,
  not the modifier.
Layers and chord:
- [ ] Left outermost thumb hold = L1: digits 1–0 in QWERTY order; the
  shifted symbols row; F1–F12 sanity (F1/F10).
- [ ] Right outermost thumb hold = L2: arrows as an inverted-T
  (↑ above ↓), PgUp/PgDn/Home/End/Ins/PrtSc/Caps, media cluster, BT
  select 0 (pair ring must not leave the host — cancel with one press).
- [ ] L1+L2 chord → Adjust: `&bootloader` reachable at W — before pressing,
  stage a recovery: have the second .uf2 + flasher ready and confirm
  the half re-enters the bootloader (this is the deliberate-brick
  protection test, not an accident).
- [ ] While Adjust is active, normal keys stay dead (&none) — type a
  few letters and confirm nothing appears.
- [ ] Tapping term / flavor belong to the generator (firmware/keymap.md
  §3); if rolls or holds misfire on the bench, record which position,
  timing and intent — retune `firmware/config/gen_keymap.py` constants, never
  the generated files.

## 6. Case labels (apply before daily use)

- [ ] Each half, at the switch: `CHARGE ONLY WHEN ON`.
- [ ] Each half, at the TRRS jack: `TRRS: POWER OFF + USB OUT BOTH SIDES`.
- [ ] Inside the battery bay: `+ RED PIN1 — METER BEFORE PLUG-IN`.

## 7. Review the sample

- [ ] Measure the drop from pack positive to RAW under load.
- [ ] Record the underside and antenna checks from assembly and power-on.

Record the build revision and measured results. Resolve any failed check before approving the pilot.

## v0.6.1 qualification records

- Record the exact keycap, encoder, magnet, pad, adhesive and protected battery
  part numbers. The render reference is Choc stem KLP Lamé Normal Tilted.
  Repeat key travel checks with any substitute.
- Measure the unloaded and closed stack at every tab and plot force against
  displacement on both halves. Include adhesive thickness and measured pad
  thickness. Sweep 0.40 mm in each vertical direction and press the outer thumb
  keys off-centre. Record any lift, hard contact, permanent set, plate twist
  or failure to return. Repeat with the closed cover after a dwell under load.
- Measure cover straight pull on each assembled half, with the tub fixed
  and a central pull fixture. Require at least 14.7 N with the gaskets fitted.
  Repeat from each corner, recording peak peel load and release displacement.
  Any cover lift during typing, plugging or normal handling blocks the pilot.
- Use the Elma E33 type 45 square shaft and verify the 5 mm nominal knob
  engagement and axial screw retention. Turn through 360° at rest and full press with
  neighbouring caps both up and depressed. Verify the push returns at both
  ends of suspension travel and the shaft has no perceptible slip.
- Confirm the cell manufacturer's charge limit at the minimum permitted
  charging temperature against measured 100 mA-mode current. Keep boost
  open. Check that both USB ports can charge with the corresponding switch
  on, that switch-off isolates the battery, and that cable/USB disconnects
  leave the expected operating mode. Check charger cutoff and pack temperature.
- Verify battery space with the actual wrapped pack, PCM, leads and insulating
  barrier. Document the supplier's maximum dimensions and required expansion
  allowance. Inspect for solder contact and wire pinching after controller and
  battery removal and refit. Check switch replacement without disturbing the PCB.
- For each OS and thumb variant, log 42 physical key events and both encoder
  pushes, clockwise and counter-clockwise across multiple full rotations.
  Require one event per detent, then repeat quickly and with direction
  changes. Check both thumb layers, transparent bindings, home-row holds,
  rolls and shortcuts. Test USB HID, battery reporting and settings reset.
- Test assembled BLE split and host pairing, host switching, sleep, wake
  and reconnection. Record host, firmware, latency, dropouts and achieved range
  with both cases closed, people in normal typing position, battery fitted,
  and the modules at their installed offsets. Compare with open cases and
  keep the build on hold if intended use shows missed or delayed input.

## Qualification record

The [qualification register](qualification.json) controls the current holds.
A coupon is an independent experiment. Start with unloaded and unpowered
samples. Obtain sign-off on the applicable gates before assembling or
energizing a complete keyboard.

Record the date, operator, exact artifact hashes, PCB and printed-part lots,
component part numbers, sample ID and half, tool calibration, temperature,
raw measurements and pass/fail. Repeat on both handed halves and capture
the worst observation. Photograph the assembly and keep raw force, current,
timing and sound records with the result. When a limit is still open, record
the result as characterization and keep the corresponding gate closed.

| Test and fixture | Procedure and acceptance | Failure response |
| --- | --- | --- |
| Battery enclosure, nonconductive gauge, calipers | Start with a dummy at the supplier's maximum wrapped, protected and insulated size. Include the seam, wire exit and required expansion allowance. Sweep the full travel about measured equilibrium and verify that installation and removal leave the pouch free of pressure, abrasion, exposed leads and pinched wires. | Rework cell selection, insulation or the socket and harness envelope before fitting a cell. |
| Charger and switch, battery simulator and current meter | With a current-limited simulator at verified JST polarity, record both switch states for USB on/off at the selected pack's simulated low, nominal and CV voltages. Verify that actual current, terminal voltage and isolation agree with the selected module and pack limits before using a real pack. Record temperature in subsequent supervised charging. | Stop if any limit is exceeded or an OFF path carries unexpected charge. Review charger hardware, polarity protection and connector wiring. |
| Encoder seating and input, calipers, scope, force gauge and event logger | Dry-fit on the encoder footprint coupon and record shoulder-to-PCB seating. Characterize A/B active current and idle level, verify the selected contact-load specification and count 32 events per full revolution in both directions, slow, fast and with reversals. Log push events and repeat through service cycles. | Correct mounting slots or contact-load design before installing it on a keyboard PCB. |
| Power switch, straightedge and depth gauge | Inspect all three soldered leads under magnification. Measure from the PCB top to the lowest lead or solder point, maximum 3.25 mm. Confirm 1.00 mm after 0.40 mm downward travel in the finished stack. | Remove excess projection, then inspect solder quality and repeat the travel test. |
| Magnetic cover, force gauge and fixed tub | Record pull at centre and at each corner with and without the plate. Measure part and recess depth, face separation and polarity. Require ≥14.7 N loaded straight pull, and no lift during typing, plug extraction or normal handling. Repeat after a recorded opening-cycle plan. | Review magnet thickness/spacing, pocket floors, adhesive, seating and restoring load together. |
| Gasket stack, displacement indicator and force gauge | Measure pad and adhesive thickness, preload and equilibrium. Sweep at least ±0.40 mm or to the first stop, centrally and at end thumbs. Record loading/unloading curves and recovery after dwell, hard contacts, cover lift and residual set. | Adjust gasket grade/preload or stop and enclosure clearances. Repeat magnet tests. |
| Choc plate coupon, thickness gauge and force gauge | Cut [the coupon](../plate/coupons/choc-v1.dxf) in the intended process and stock. Holes left to right are 13.9, 14.0, 14.1 and 14.2 mm. Record finished opening, corner radius, measured plate thickness ≤1.25 mm, insertion and pull-out force. Require flush seating, positive clip engagement and no lift, housing damage or permanent play after repeated removal. | Select a measured successful opening within the qualified supplier process, or revise the plate geometry. |
| USB-C, calipers and continuity/HID logger | Check the modeled 12.35 × 6.50 mm candidate overmold against actual plugs. Check seating and signals at both travel limits with the cover fitted. Require no plug-to-case contact, unintended load or disconnect during the sweep. | Narrow the supported envelope or revise the USB liner and repeat bore checks. |
| Wireless and runtime, event logger and two hosts | With the assembled pair, log every physical input against all intended OS and Space-thumb maps. Include holds, typing rolls, layer release, Adjust, profiles, USB/BLE switching, settings reset, deliberate split dropout and reconnection. Record distance, orientation, reconnect time and missed/duplicate events. Require zero incorrect events per scripted sequence. Set range and latency targets from the intended use before declaring a pass. | Identify hardware, antenna, firmware or USB dependency before rerunning the sequence. |
| Sleep and current, regulated supply and current logger | Log each half during active typing, idle, reconnection and any experimental deep sleep, with USB connected and disconnected as applicable. Confirm recovery from wake on each half and asymmetric depletion. Record missed first keys and encoder ticks. Estimate run time from measured duty-cycle current and usable pack capacity. | Keep deep sleep out of the default until wake and reconnection meet the agreed targets. |
| Acoustics and servicing, microphone and force gauge | Record near, centre and thumb keys with fixed caps, switches, desk surface, microphone geometry and cable routing. Compare unplugged and cable-connected modes. Track buzz, bottoming, permanent set, clip/socket retention and adhesive movement across a prescribed cycle count. | Isolate the noisy or worn part. Rerun relevant fit, force and retention checks after a change. |

### Magnet station screening before a complete enclosure order

Use the [magnetic coupon pack](../case/coupons/README.md) for the existing
and thicker mating discs. Record all gap and force measurements before
reviewing the cover pocket depth and gasket loading together.

### Encoder contact loading without a battery

The Elma E33 has the same manufacturer load limits for its gold-plated
rotary and push contacts. Test each contact at both 11 kΩ and 16 kΩ with a current-limited
supply at 1.70, 3.30 and 3.60 V. Connect the A/B
common and the push return to ground. Record each detent state, all
transitions in both directions, low voltage under load, closed current and
bounce. Repeat on the reworked carrier with USB and a simulated battery.
Check idle, push and reversal and confirm one decoder event per detent.
[Elma rating and wiring diagram](https://www.farnell.com/datasheets/3680775.pdf)

| Unit and lot | Supply | Pull configuration | Resting A/B | Contact currents | Bounce | Transitions and direction | Push result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | |
