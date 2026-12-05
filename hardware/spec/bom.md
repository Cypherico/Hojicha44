# Hojicha44 — bill of materials (per half ×2, plus assembly notes)

Source of truth for part numbers: `hardware/spec/electronics.yaml`. Schematic symbols
carry `MPN` (all parts) and `Datasheet` (controller) properties from
`hardware/pcb/generators/gen_schematic.py`; verify with:

```sh
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
$K sch export bom --fields "Reference,Value,Footprint,MPN,Datasheet,QUANTITY" \
  -o /tmp/bom.csv hardware/pcb/kicad/Hojicha44-Left.kicad_sch
```

`Datasheet` holds a URL only where one is certain (controller docs); every
other part is identified by exact `MPN` text — no guessed vendor links.

## SMT (fab assembly)

| Qty | Part | Notes |
|---|---|---|
| 21 | 1N4148W, SOD-123 (example MPN: Diodes Incorporated 1N4148W-7-F, SOD-123 — listed at DigiKey `1N4148W-7-F` and Mouser `1N4148W-7-F`, manufacturer page `diodes.com/part/view/1N4148W`; or equivalent) | matrix diodes, underside |

## Hand assembly (through-hole / modules / mechanical)

| Qty | Part | Notes |
|---|---|---|
| 21 | Kailh PG1350 (Choc v1) switches | top side, seat into sockets — PG1350 names the family/series; builder chooses the exact feel/variant as a kit part (e.g. linear/tactile/clicky) — any PG1350 Choc v1 fits |
| 21 | KLP Lamé Normal Tilted, Choc stem and Choc size | Reference printed keycap, 42 per split before spares. MBK Choc v1 PBT is an alternative to qualify separately. |
| 21 | Kailh CPG135001S30 Choc v1 hotswap sockets | SMD bottom, hand solder for the default diode-only PCBA configuration |
| 1 | nice!nano v2 module | socketed, USB end to board notch |
| 2 | machine-pin 12-position SIP strips, 2.54mm pitch | rows 15.24mm apart. Measure **4.5–5.0mm** from carrier PCB top to the underside of the fully mated module. Qualify this spacing, contact engagement and the largest insulated pack. The Mill-Max 315-43-112-41-003000 socket housing is 1.80mm high. |
| 1 | **Alps EC11E15244G1** rotary encoder with push | Reference part for PCB, firmware and clearance checks. Qualify any alternate on the first article. |
| 1 | Knob matched to the qualified encoder shaft | Verify the bore, skirt clearance at full press, and sweep past the nearest cap. The v0.6.1 reference is Ø16.8 × 9.2 mm, with a Ø6.15 × 7.6 mm blind bore, radial M3 set screw and 7.2 mm engagement on the stock shaft. Align the set screw with the flat and qualify fit before buying a batch. |
| 1 if retained | XKB PJ-320A TRRS 3.5mm | Debug option. Leave unpopulated for a wireless-only build. |
| 1 per split if retained | Short, straight-through 4-pole TRRS cable, right-angle at both ends | Qualify the exposed shaft, required insertion depth, both boots and cable bend against the revised assembly. |
| 1 | Kapton (polyimide) tape, ≥10mm wide | cell sandwich: pouch face + nano underside before the cell goes in |
| 1 | JST S2B-PH-K-S + PHR-2 housing + 2× SPH-002T-P0.5S crimps | battery connector set, side-entry |
| 1 | Würth WS-SLTV 450301014042 | SPDT, pin 1 is common, 300mA switching rating. Trim the three soldered leads to a finished projection of at most 3.25mm below the PCB top. |
| 1 | Battery pack, selection on hold | See selection and qualification below. |

## Case and gaskets (per half)

| Qty | Part | Notes |
|---|---|---|
| 1 | Switch plate, **1.2mm** | Through-cut the `OUTLINE` and `CUTOUT` layers. Use `PORON` as a punch template. Verify switch clip retention on a same-material coupon. |
| 8 of each thickness | PORON 4701-30, 320 kg/m³ sample candidate, 7×4mm pads | Target **3.0mm** bottom and **1.5mm** top. Candidate stock is **3.18 mm** and **1.57 mm** nominal. Check total thickness including adhesive and qualify fit and preload before adopting it. |
| 8 | N52 disc magnet Ø4×2mm, axially magnetized | Tub pockets, Ø4.3×2.2mm, face up flush at the lip plane. |
| 8 | N52 disc magnet Ø4×0.5mm, axially magnetized | Cover pockets, Ø4.3×0.7mm, face down flush at the lip plane. Verify pull force on the assembled first article. |

## Cell selection and qualification

The exact cell is still a procurement and qualification hold. The
301230 code gives a nominal package size. For example, one
[DNK 301230 datasheet](https://www.fpbattery.com/wp-content/uploads/2023/10/301230-3.7V-75mAh-Specification.pdf)
limits a 75 mAh cell to 0.5C (37.5 mA), below the 100 mA setting.
Reject packs without a manufacturer limit that covers the measured
current and operating temperature. If a selected pack requires less
current, qualify a documented charger change before connecting it.

### Reference charger on the documented nice!nano v2

The module drawing identifies TI BQ24075 at U2, a 10 kΩ ISET resistor
at R11, and a separate 2 kΩ boost branch through JP1. Keep JP1 open.
The drawing also shows TS tied to ground through a fixed 10 kΩ
resistor, so the module has no direct measurement of pouch temperature.
TI specifies battery regulation from 4.16 to 4.23 V. The published
797–975 A·Ω fast-charge factor is characterised in programmable input
mode for a 100–1500 mA fast-charge range. The module drawing shows
EN2 low and EN1 driven by VDDH. Therefore, dividing that factor by
10 kΩ gives an estimate only. It is insufficient to qualify peak
charging current or justify a smaller pack through a resistor change.
Verify the installed module revision and measure charge current versus
battery-terminal voltage and USB conditions using the simulator.
Compare the full voltage, current and temperature envelope against
the exact pack limits before attaching any cell.
[Nice Keyboards module schematic](https://nicekeyboards.com/docs/nice-nano/pinout-schematic/)
· [TI BQ24075 datasheet](https://www.ti.com/lit/ds/symlink/bq24075.pdf)

### Pack comparisons

- The VCELL VP301230 is an electrically plausible comparison part. Its
  published 110 mAh pack allows up to 110 mA charge at 0–45 °C, but the
  published PCM-equipped envelope is 3.2 × 12.5 × 32.5 mm and the harness
  is unspecified. This length exceeds the current 31 mm reference zone
  by 1.5 mm. The width consumes the full 12.5 mm reference width before
  insulation and expansion. Keep it out of the approved BOM until the
  packaging issue is resolved. [VCELL VP301230](https://www.vcellpower-battery.com/3.7v/3-7v-110mah-301230-mini-lipo-battery-with-connector.html)
- The kriscables, KEEBD and Typeractive 301230 listings are candidates.
  The nice!nano's nominal 100mA is 0.91C for a 110mAh pack. Obtain the
  exact pack manufacturer, part number and revision, PCM details,
  allowed charging limits and maximum insulated dimensions, including
  the seam and wire exit, before connecting a cell. [nice!nano FAQ](https://nicekeyboards.com/docs/nice-nano/faq/)
- Require a protected single-cell pack and a keyed, polarity-verified JST-PH
  harness. Select capacity against measured endurance, charging limits
  and the validated insulated envelope. The nominal size code alone is
  insufficient to approve a pack.
- Pack+ (red) → PPTC fuse → switch common, pack− (black) → GND; charges
  only with the switch ON. Measure DC voltage at the disconnected pack
  pigtail before connecting it. The contact mating with PCB JST pin 1
  must be positive relative to pin 2. Follow the
  [first-article polarity check](first-article.md#2-bare-board-dmm-before-soldering-modules).
- Select the exact series PPTC in the pack-positive lead and record its
  ratings, trip curve and installed placement. Qualify the pack PCM and charging
  limits independently of the harness fuse.
- First-article DMM checks (both halves): RAW↔B+ short, GND↔B− short,
  RAW↔VCC open; charge-ON orange LED.
- Hold the case charging legend until the first article verifies charge
  current in both switch positions with USB attached. Use measured pack
  current as evidence, with the indicator LED as a secondary observation.

## Fabrication

The [manufacturing guide](../pcb/MANUFACTURING.md) lists the PCB quote
settings, drill sizes, and CAM checks.

## Not parts (fab features)

3× fiducials + 2× 3.2mm NPTH tooling holes per half, placed by the
generator. Gasket mounting uses no PCB holes.

Use the measured maximum insulated pack thickness and the minimum clear
height under the fully seated module to establish the stack budget.
Allow room for the component bodies, solder, pouch seam and wire exit.
