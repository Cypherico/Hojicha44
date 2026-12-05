# Hojicha44 — first-article checklist (hands + parts required)

For v0.6.3, use the [electrical remediation assembly and qualification record](remediation-v0.6.3.md)
for the encoder, fuse, polarity circuit, controller rework and below-board
battery. Keep the pouch disconnected until the simulator and temperature
qualification pass. References below to a 301230 pack under the controller
or a stock charger describe the previous configuration.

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
  12 modules, and 20 polyfuses.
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
- [ ] **Encoder coupon.** Check that the installed EC11E passes freely
  through the 16.2 × 12.4 mm window. Measure the terminal-block envelope
  at 1.0 and 1.5 mm above the PCB and record the fit.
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
- [ ] Dry-fit each EC11E15244G1 in the production-thickness board. Verify
  the tabs drop into the round Ø2.60mm holes without force and the
  encoder sits flush. The Alps drawing specifies oblong openings. If
  the tabs bind or the body sits high, correct the drill pattern before
  ordering a batch. [Alps drawing 2](https://tech.alpsalpine.com/cms.media/product_catalog_ec_01_ec11e_en_611f078659.pdf)
- [ ] If TRRS is retained, compare the revised drilling at 1:1 with the
  actual jack and verify each contact with an inserted plug. At the nominal
  50.40mm face-to-face spacing, check both mating depths, boot fit in the
  10.5mm open bays, and cable routing.
- [ ] Remove the magnetic cover and test mating and unplugging the battery
  harness. If needed, lift the suspended assembly for access. Refit
  the cover and check the wire exit and bend. Test continuity
  and confirm pin 1 is pack positive on each half before connecting power.
  During a firm keypress, the connector and wires must clear the walls.
- [ ] Confirm the two-layer, 1.6 mm stack, 0.25 mm trace and 0.20 mm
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
  on an unexpected reading. The carrier has no reverse-polarity
  protection. Repeat for every replacement pack or harness.
- [ ] Solder the slide switch before any other part, and re-verify:
  on the unpowered PCB, JST pin 1 → RAW must measure <1Ω with the switch
  ON and open with it OFF. Record and label the ON position on each half.
- [ ] On a real nice!nano (not yet soldered), meter on continuity beep:
  RAW↔B+ short (<1Ω), GND↔B− short (<1Ω), RAW↔VCC open (OL, no beep).
  Power must enter via RAW; B+/B− holes stay open.

## 3. Assembly order (both halves)

- [ ] Fit 21 SOD-123 diodes per half on the underside. Match the band
  on each diode to its bottom silkscreen tick and verify the cathode
  connects to its row. Inspect solder and clearance before fitting sockets.
- [ ] Measure the installed socket stack before inserting the cell.
  Caliper from carrier PCB top to module PCB underside with all pins
  fully engaged. Accept a 4.5–5.0mm gap and check the usable space under
  the module after accounting for solder, components and insulation.
  Verify clearance for the actual cell and the USB plug, then record
  the installed gap and the measured maximum pack thickness.
- [ ] **Solder and assembly order**
  1. slide switch (installed in §2 as the charge disconnect)
  2. diodes (D_Lxx/D_Rxx, cathode tick to the row)
  3. **Choc hotswap sockets** (B.Cu, under each switch)
  4. **nice!nano machine-pin sockets** (the two 12-position headers)
  5. Solder the corrected JST and EC11, plus the corrected jack if fitted.
     Trim the power-switch leads, inspect the joints and remove clippings.
  6. Dry-fit the nice!nano and qualified pack with power disconnected.
     Measure the socket gap and check the pouch, PCM and wire exit.
  7. With USB disconnected and the switch OFF, insulate the pouch and
     controller underside, secure the pack without compression and route
     its leads beside the socket. Seat the module fully.
  8. Attach the bottom and top PORON pads to each tab. Clip each Choc
     switch into the plate with its pins aligned to the matching socket.
  9. Mate the PCB to the switches while supporting the underside of
     each hotswap socket. Verify all switches seat fully.
  10. Lower the plate and PCB onto the eight gasket shelves.
  11. Fit the polarity-tested magnets with faces flush and adhesive cured.
  12. Seat the cover. Check all pad pairs contact, the cover stays flush
      and the PCB clears the floor throughout a firm keypress.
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
  every 14×14 cutout frames its switch footprint, the 16.2×12.4 window frames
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

### 3b. Service access

- [ ] With power disconnected, practice accessing the module and cell.
  Lift the cover and suspended assembly as needed. Pull switches
  straight out with a puller and support the plate. Avoid levering
  against the plate. Record difficulty, damage, or excessive service
  time before approving the pilot.

## 4. Power-on

- [ ] Before connecting a pack, record its part number and revision,
  PCM, permitted charge limits, verified polarity and exact installed
  harness PPTC. Measure the actual module's charge current on each
  half with a current-limited bench setup or battery simulator before
  the first pack charge. Check it against the pack limit.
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
- [ ] Measure A/B contact current on the encoder. The installed
  internal pull-ups are below Alps' 1mA minimum resistive-load rating.
  Qualify a pull-up change for contact loading and battery draw before
  a batch. Check direction and counts at slow and fast turns on both
  halves. [Alps electrical ratings](https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/) · [Nordic GPIO specification](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/gpio.html)
- [ ] Stack height: 4.5–5.0mm rows swallow the 3mm cell + PCM with
  clearance; JST sits beside the cell, not under the stack.
- [ ] BLE range with battery and case: with cells fitted and halves in
  the gasket case, each half links and types at the intended desk distance
  (no dropouts); note the measured range. If range disappoints, try the
  301228 fallback before re-spinning.

- [ ] CPL: `pos.csv`/`pos-smt.csv` use KiCad convention (negated Y, board
  origin) — JLCPCB/PCBWay ingest KiCad CPL natively, do not flip axes.

## 5. Firmware bring-up (first flash)

- [ ] Flash each stock nice!nano with the matching left/right UF2 via
  its USB bootloader. Verify both halves pair and report their matrix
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
  the populated D16 inputs with both encoder pushes after the stock UF2 flash.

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
- Install the stock 20 mm EC11E15244G1 shaft and check the 7.2 mm knob
  engagement at its set screw. Turn through 360° at rest and full press with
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

## v0.6.2 qualification record

The [remediation register](remediation-v0.6.2.md) controls the current hold.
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
| Encoder seating and input, calipers, scope, force gauge and event logger | Dry-fit on the encoder footprint coupon and record shoulder-to-PCB seating. Characterize A/B active current and idle level, verify the selected contact-load specification and count 30 events per full revolution in both directions, slow, fast and with reversals. Log push events and repeat through service cycles. | Correct mounting slots or contact-load design before installing it on a keyboard PCB. |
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

The exact [Alps EC11E15244G1 drawing and waveform](https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/)
show alternate both-open and both-closed resting detents. The rotary
contacts specify 1–10 mA resistive current. The push contact separately
lists a 500 µA minimum rating at 5 V. Verify the push contact in addition
to A/B before approving an encoder. The mounting drawing shows two
1.50–1.60 by 2.60–2.70 mm rectangular openings on an outer span of
12.50 ± 0.05 mm. Compare actual lug envelopes and seating against both
the stock board holes and any routed option. A rounded slot with the
same overall width and length still needs a corner clearance check.

Use one encoder, two 2.7 kΩ ±1% resistors, a current-limited bench
supply, meter and oscilloscope. Connect common to bench ground and
each phase to the supply through its own resistor. Disconnect the pack
and carrier for this standalone test. Run at 3.0, 3.3 and 3.6 V as a
bracketing experiment. Use the measured controller supply range for
a later design calculation. At 3.0 V and +1% resistance an ideal
closed contact draws 1.10 mA per phase. At 3.6 V and −1% resistance
the two closed phases draw 2.69 mA total before parallel internal
pull-ups. At nominal 3.3 V, a constant both-closed position would use
the nominal 110 mAh in about 45 hours from the external phase loads
alone. Actual operating time depends on the controller, pack and
parked position. Keep the internal-pull-only design on hold.

At each supply, record both resting states, every transition during
one full turn in each direction, low voltage under load, contact current
and bounce. Repeat during slow turns and direction reversals. Compare
runs using the existing GPIO internal pulls only and with the candidate
load on a module after confirming GPIO electrical limits. For the
standalone push-contact reference test, use 5 V and 9.1 kΩ ±1% to
target about 0.55 mA. Keep that reference circuit isolated from the
nRF52840 GPIOs. Confirm manufacturer-supported push sensing before
changing the carrier circuit. A resistor-only rotary solution must
also meet the parked-current budget before adoption.

| Unit and lot | Supply | Pull configuration | Resting A/B | Contact currents | Bounce | Transitions and direction | Push result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | |
