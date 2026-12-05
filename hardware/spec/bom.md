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
| 1 | **Elma E33-VT610-M01T** rotary encoder with push | Reference part for PCB, firmware and clearance checks. Qualify any alternate on the first article. |
| 1 | Knob matched to the qualified encoder shaft | Verify the bore, skirt clearance at full press, and sweep past the nearest cap. The v0.6.1 reference is Ø16.8 × 9.2 mm, with a Ø6.15 × 7.6 mm blind bore, radial M3 set screw and 7.2 mm engagement on the stock shaft. Align the set screw with the flat and qualify fit before buying a batch. |
| 1 if retained | XKB PJ-320A TRRS 3.5mm | Debug option. Leave unpopulated for a wireless-only build. |
| 1 per split if retained | Short, straight-through 4-pole TRRS cable, right-angle at both ends | Qualify the exposed shaft, required insertion depth, both boots and cable bend against the revised assembly. |
| 1 | Kapton (polyimide) tape, ≥10mm wide | cell sandwich: pouch face + nano underside before the cell goes in |
| 1 | JST S3B-PH-K-S + PHR-3 housing + 3× SPH-002T-P0.5S crimps | battery connector set, side-entry |
| 1 | Würth WS-SLTV 450301014042 | SPDT, pin 1 is common, 300mA switching rating. Trim the three soldered leads to a finished projection of at most 3.25mm below the PCB top. |
| 1 | Jauch LP502030JH+PCM+2 WIRES 50MM (2464844) | Crimp the PH connector and follow the pack assembly drawing. |

## v0.6.4 electrical hand assembly (per half)

| Qty | MPN | Placement or use |
| --- | --- | --- |
| 3 | RC0603FR-0710KL | R1–R3, encoder sensing |
| 1 | RC0603FR-074K7L | R6 |
| 1 | MFR-25FBF52-1K | Insulated battery harness sense-wire limiter |
| 1 | 0467.250NRHF | F1, pack fuse |
| 2 | DMP1045U-7 | Q1, Q2 |
| 2 each | DMN2004K-7, RC0603FR-0710KL | Q3, Q4 and R4, R5 |
| 1 | C1608X7R1H223K080AA | C1 |
| 1 each | BQ24079RGTR, RC0402FR-077K68L | Controller module U2 and R11 rework |
| 1 each | TMP390A2DRLR, DMN2004K-7, GRM188R71C104KA01D | Pouch sensor harness |
| 1 each | RC0603FR-071K87L, RC0603FR-0718K7L, RC0603FR-0710KL, RC0603FR-07100KL | Pouch sensor programming and bias |

Assembly and electrical limits are in the
[v0.6.4 remediation record](remediation-v0.6.4.md). The standard SMT
service subset still covers only the underside matrix diodes.

## Case and gaskets (per half)

| Qty | Part | Notes |
|---|---|---|
| 1 | Switch plate, **1.2mm** | Through-cut the `OUTLINE` and `CUTOUT` layers. Use `PORON` as a punch template. Verify switch clip retention on a same-material coupon. |
| 8 of each thickness | PORON 4701-30, 320 kg/m³ sample candidate, 7×4mm pads | Target **3.0mm** bottom and **1.5mm** top. Candidate stock is **3.18 mm** and **1.57 mm** nominal. Check total thickness including adhesive and qualify fit and preload before adopting it. |
| 8 | N52 disc magnet Ø4×2mm, axially magnetized | Tub pockets, Ø4.3×2.2mm, face up flush at the lip plane. |
| 8 | N52 disc magnet Ø4×0.5mm, axially magnetized | Cover pockets, Ø4.3×0.7mm, face down flush at the lip plane. Verify pull force on the assembled first article. |

## Cell selection and qualification

See the [v0.6.4 remediation record](remediation-v0.6.4.md) for pack
sourcing, assembly, charger rework and unresolved qualification gates.
