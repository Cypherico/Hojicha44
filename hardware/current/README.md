# Hojicha44 0.7.7-fit  /  Current hardware design  /  HOLD

27 December 2026 · Based on the direct-input integrated carrier at bf7a0fe43e60c9e5402871077a6ce2a4c155a3aa. This is the development design on main. The last issued engineering archive remains v0.7.6. No fabrication, PCBA, flashing, power or live-cell approval is granted.

## Fit changes

| Interface | Change and digital result |
|---|---|
| USB-C | Both boards have a 13.30 mm throat to mechanical Y 46.40 with R0.45 transitions. Mating face Y 46.675. The 12.35 × 6.50 × 25 mm housing has 0.475 mm nominal side clearance and 0.275 mm axial clearance. A further 0.20 mm around the plug clears PCB and plate. Case check includes 0.40 mm movement per axis plus 0.15 mm allowance. The plug and carrier move together. |
| Gasket shelves | Cut back the PCB ledge and tab walls. Swept 1.32 mm board and plate envelopes clear both solids through ±0.40 mm Z and a 0.57 mm XY radius, which covers ±0.40 on both axes together. Each old tub still intersects its new board by 0.470 mm³ at +Y and −Z. The 1.70 mm floor and 1.65 mm hump are retained. |
| Retention | Both mating parts use new magnet coordinates, 0.22 mm outward with local reinforcement. Eight pairs per half. Full 1.60 mm radial web rings verified in both halves. Use matching tubs and covers. The resulting outer dimensions are about 180.08 × 139.26 mm per half. |
| Foam | Eight 6.50 × 2.60 mm pads per face per hand at root +2.80 outward. Both faces have continuous support over the modeled float. Equal-strain targets at rest are 1.25 → 1.00 mm upper and 3.1875 → 2.55 mm lower including PSA. These are mathematical targets. Foam force, creep, compression at both travel limits, magnet pull and actual stock need loaded coupons. |
| Plate | All 42 switch openings retained. Single outer contour absorbs the former crossing window. Matched encoder/J2 reliefs and 0.45 mm component pockets from the underside of 1.20 mm PC leave a nominal 0.75 mm roof. Local envelopes clear a 1.20 mm fitted-height screen plus 0.15 mm stack allowance. Remainder stays at clip thickness. The right encoder bridge measures 1.67 mm. Inspect the pre-existing narrow side arms under flex. |
| Battery plug | Move left J2 from mechanical Y 7.0 to 7.8 and right to 10.2, plus local routing, revised cover recesses and plate access. The 6.5 × 7 withdrawal probe clears the plate by 0.40 / 0.70 mm and the encoder base by 0.375 / 2.775 mm, left / right. |
| Harness | New radiused 7.30 × 4.30 mm internal routed slots. Move MT_L2 tooling drill to (132, −7) mechanical. A 6 × 3.5 insertion block clears each board and plate. The 2.8 × 1.1 wire space has two R2 changes in elevation. From the end of a centred 48 mm pack to the mating datum, about 69.25 / 62.18 mm before slack. |
| Battery | Both 4.03 mm inert gauges clear at maximum travel by 0.55 mm. The gauge already includes insulation 0.25, installation adhesive 0.20, tolerance 0.25 and provisional growth 0.30. Fresh finished maximum 3.03 mm leaves no margin above the air criterion. Prefer ≤2.80 mm for 0.23 mm more. |

**Use the plate STEP for machining.** The DXF only defines through profiles and a PORON reference layer. A flat DXF cut alone misses underside pockets. The plate STL is a visualization and mesh check. All units are mm in the common mechanical frame (+Y toward USB, PCB top Z = 0). The bare KiCad substrate STEP is an export intermediate. Use the finished-max STEP for fit. Wire-space STEP files are overlapping swept gauges, never print or machine them as parts. The inert gauges use a local origin and are placed by source/verify_fit.py.

**Battery gate remains open.** Read [the protection study](Battery/Protection.md) and [unsigned OEM envelope](Battery/H44-BAT-01.svg). The pack cutoff exists in the model and supplier requirements only. The routed keyboard has the original electrical BOM and board-side protection. The 100 Ω fault persists. A 45 Ω fault with the simulated charger enabled can also evade detection. The additional 40 stress runs reproduce hazards. Passing the regression tests means these hazards were observed. No binding supplier reply, physical test, thermal shutdown or independent qualification exists for this combination. No email was sent.

## Evidence in the full review bundle

* KiCad contains editable boards, matching schematics and local libraries. Bare-PCB and PCBA contain review-only plots, drills, via maps, assembly data and previews. Do not upload them for production. KiCad 10.0.6 project rules are inherited. The JSON reports list ignored categories. Both saved projects returned zero reported ERC and DRC violations, unconnected items and parity errors.
* Verification/board.json records the schematic pin and BOM checks, per-hand direct inputs, CAM inspection, assembly sides and rotations, registered tooling holes and slots. D+ and D− still have no signal vias or centerline outside the In1 ground projection. This is a geometry screen. The impedance coupon, antenna and assembly exceptions still apply.
* Verification contains the solid, mesh, old-geometry controls, foam support, per-component and wire-space results. Stock model checks use the eight travel corners. The full substrate and plate use continuous swept bounds. Battery contains DC corners, ngspice decks, results, runtime sensitivities and an unsent request. SHA256SUMS covers the review bundle.
* The CAD remains provisional. Confirm actual plug shoulders, insertion tilt, anchor edge registration, stamped and soldered heights, QFN standoff, clip seating, milling radius, thin webs, switch lead trim, encoder and magnet pull on inert samples. Test the real JST crimp and bend with the lid open. Route the dummy plug through the slot before mating. Protect against chafe, confirm slack at every corner, measure foam return and prevent pouch pressure. The wire study uses a nominal floor path and bend gauge. It does not model lead flex, strain relief, the mated factory plug or a dynamic service loop. Recheck after any exit or pack size change.

## Rebuild

Run from the repository root. Edit the generators in source/ and keep the pinned v0.7.6 inputs intact. The generated KiCad and mechanical snapshots here are for direct inspection. The complete build writes a separate review directory with fresh CAM, assembly and verification files. Set PYTHON to the CadQuery environment (tested with Python 3.12, CadQuery 2.5.2, Shapely 2.2.0, NumPy, SciPy and trimesh). Use KiCad 10.0.6 with stock models and ngspice 47. The script checks input hashes before creating a fresh directory. Example for this Mac follows.

```sh
export PYTHON="$PWD/hardware/case/.venv/bin/python"
export KICAD_CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
export KICAD10_3DMODEL_DIR=/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels
npm run hardware:build -- "$PWD/out/new-fit-review"
```

After reviewing a successful build, refresh the tracked design with `python3 hardware/current/source/snapshot.py out/new-fit-review`. Run `npm run hardware:check` from the repository root to verify inputs, the snapshot and recorded fault controls. The quick check uses Python 3.12 and the standard library. It does not rerun KiCad or ngspice.

The reproduction target is matching geometry, nets and passing checks. KiCad timestamps, IDs and absolute paths can differ. The original qualification register is unchanged.
