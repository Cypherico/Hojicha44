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
| 22 | 1N4148W, SOD-123 (example MPN: Diodes Incorporated 1N4148W-7-F, SOD-123 — listed at DigiKey `1N4148W-7-F` and Mouser `1N4148W-7-F`, manufacturer page `diodes.com/part/view/1N4148W`; or equivalent) | matrix diodes, underside |

## Hand assembly (through-hole / modules / mechanical)

| Qty | Part | Notes |
|---|---|---|
| 22 | Kailh PG1350 (Choc v1) switches | top side, seat into sockets — PG1350 names the family/series; builder chooses the exact feel/variant as a kit part (e.g. linear/tactile/clicky) — any PG1350 Choc v1 fits |
| 22 | MBK Choc v1 keycaps (PBT) | one per switch; 44–50 for the split incl. spares — order rows in `hardware/pcb/BOM_ORDER.md` §D |
| 22 | Kailh Choc v1 hotswap sockets | SMD bottom (pads part of footprint) |
| 1 | nice!nano v2 module | socketed, USB end to board notch |
| 2 | machine-pin 12-position SIP strips, 2.54mm pitch | rows 15.24mm apart. Measure **4.5–5.0mm** from carrier PCB top to the underside of the fully mated module. Qualify this spacing, contact engagement and the largest insulated pack. The Mill-Max 315-43-112-41-003000 socket housing is 1.80mm high. |
| 1 | **Alps EC11E15244G1** rotary encoder with push | Reference part for PCB, firmware and clearance checks. Qualify any alternate on the first article. |
| 1 | Knob matched to the qualified encoder shaft | Verify the bore, skirt clearance at full press, and sweep past the nearest cap. The low render knob was sized for a shorter shaft. |
| 1 if retained | XKB PJ-320A TRRS 3.5mm | Debug option. Leave unpopulated for a wireless-only build. |
| 1 per split if retained | Short, straight-through 4-pole TRRS cable, right-angle at both ends | Qualify the exposed shaft, required insertion depth, both boots and cable bend against the revised assembly. |
| 1 | Kapton (polyimide) tape, ≥10mm wide | cell sandwich: pouch face + nano underside before the cell goes in |
| 1 | JST S2B-PH-K-S + PHR-2 housing + 2× SPH-002T-P0.5S crimps | battery connector set, side-entry |
| 1 | Würth WS-SLTV 450301014042 | SPDT, pin 1 is common, 300mA switching rating. Trim the three soldered leads to a finished projection of at most 3.25mm below the PCB top. |
| 1 | 301230 LiPo cell (see below) | with protection PCM + JST-PH 2.0mm pigtail |

## Case and gaskets (per half)

| Qty | Part | Notes |
|---|---|---|
| 1 | Switch plate, **1.2mm** | Through-cut the `OUTLINE` and `CUTOUT` layers. Use `PORON` as a punch template. Verify switch clip retention on a same-material coupon. |
| 8 of each thickness | PORON 4701-30, 320 kg/m³ sample candidate, 7×4mm pads | Target **3.0mm** bottom and **1.5mm** top. Candidate stock is **3.18 mm** and **1.57 mm** nominal. Check total thickness including adhesive and qualify fit and preload before adopting it. |
| 8 | N52 disc magnet Ø4×2mm, axially magnetized | Tub pockets, Ø4.3×2.2mm, face up flush at the lip plane. |
| 8 | N52 disc magnet Ø4×0.5mm, axially magnetized | Cover pockets, Ø4.3×0.7mm, face down flush at the lip plane. Verify pull force on the assembled first article. |

## Cell selection and qualification

- The kriscables, KEEBD and Typeractive 301230 listings are candidates.
  The nice!nano's nominal 100mA is 0.91C for a 110mAh pack. Obtain the
  exact pack manufacturer, part number and revision, PCM details,
  allowed charging limits and maximum insulated dimensions, including
  the seam and wire exit, before connecting a cell. [nice!nano FAQ](https://nicekeyboards.com/docs/nice-nano/faq/)
- Hard requirements any cell must meet: 301230 size (12mm nominal width between the socket rows), 3.7V, ≥100mAh, protection PCM (reject any
  unprotected pouch on arrival), JST-PH 2.0mm pigtail with red=pack+.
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
- Charge-ON labeling: mark the case at each half "charge only when on"
  (switch upstream of RAW — OFF does nothing); first-article verifies the
  orange LED lights with the switch on and stays dark with it off.

## Fabrication

The [manufacturing guide](../pcb/MANUFACTURING.md) lists the PCB quote
settings, drill sizes, and CAM checks.

## Not parts (fab features)

3× fiducials + 2× 3.2mm NPTH tooling holes per half, placed by the
generator. Gasket mounting uses no PCB holes.

Use the measured maximum insulated pack thickness and the minimum clear
height under the fully seated module to establish the stack budget.
Allow room for the component bodies, solder, pouch seam and wire exit.
