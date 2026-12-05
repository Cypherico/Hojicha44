# Hojicha44 v0.6.6 hardware specification

**Local engineering candidate.** Complete fabrication, battery-connected
bring-up, pilot and distribution are blocked. [Qualification register](qualification.json)

| Item | Current design |
| --- | --- |
| Key field | 21 Kailh Choc v1 sockets per half, 4 × 6 COL2ROW matrix with 1N4148W diodes. Layout, thumb positions and GPIO map are fixed. |
| Encoder | Elma E33-VT6C2-M45T and generated Ø16.8 × 7.4 mm knob, axial ISO 14580 M2 × 4 screw. The carrier has finished 2.60 × 1.60 mm plated slots and 1.00 mm signal drills. A/B/push use internal pulls. |
| Suspension | 1.20 mm polycarbonate plate, magnetic enclosure and 0.40 mm downward travel. PCB top is z = 0. Plate spans +1.00 to +2.20 mm, PCB thickness is 1.20 mm nominal and 1.32 mm maximum. |
| Carrier | Four-layer ENIG, 1 oz each layer. Exact connection, GPIO and footprint specifications are in the source files. |
| Power | Socketed genuine nice!nano v2 with BQ24079 charger configuration, protected pack, 1206L020/30YR PPTC, polarity disconnect and separate pouch temperature circuit. Local v0.6.6 lowers the protection bias. |
| Reference pack | Jauch 2464844 in the 35 × 23 mm deep well. It provides the retained electrical reference for simulator development. |
| Low-profile packaging | 260 mAh LiPol LP272247 is the preferred inert gauge and supplier qualification candidate. GlobTek BL0105F2635161S1PCAT is the compact fallback. The two shallow tubs are mechanically evaluated samples with independent electrical qualification pending. |
| Firmware | Pinned ZMK, BLE split, left central and right peripheral, existing keymap variants, battery reporting and native left USB HID. Both USB-C ports retain power, charging and bootloader access. |

[Electronics source](electronics.yaml) · [Geometry and materials](case.md) ·
[Assembly guide](assembly.md) · [Change and verification record](remediation-v0.6.6.md)

## Host operation

| State | Behaviour |
| --- | --- |
| Both halves on battery | Right sends keys, encoder and battery data to left over BLE. Left owns the host profile and output selection. |
| Left USB-C connected | Left can present wired USB HID while the right uses the BLE split. ZMK output selection can choose BLE with USB attached. The left can charge if its switch is ON and the sensor permits it. |
| Right USB-C connected | Right can power the split link or charge. The right firmware leaves host HID disabled. |
| Both USB-C ports connected | Each half is powered independently. Left remains the sole USB HID endpoint. |
| USB connected, switch OFF or pack absent | USB can power that half and load its bootloader. OFF opens the charge and discharge path to the pack. |
| USB absent, switch OFF | The controller is off. The protection bias still draws from a correctly inserted pack. |
| Split debug jack | The optional PJ-320A is an unpowered bench UART footprint. The shipped firmware leaves the link disabled. |
| Recovery | Use each nice!nano UF2 bootloader and the matching per-half image. Use the reset image to clear persistent pairing state on both halves. |

The [firmware guide](../../firmware/README.md) covers output selection, builds
and recovery. Closed-case RF, latency, sleep and wake are physical checks.
