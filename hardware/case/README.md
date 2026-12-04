# Hojicha44 case CAD

Each half has a tub and cover derived from the PCB and plate geometry.
`hardware/case/out/` holds the v0.6.1 engineering candidate, with a lined
USB-C channel, a separate power-switch recess and a lowered thumb lip.

## Layout

- `params.py` — every dimension with its spec source. Change here.
- `gen_case.py` — tub generator + self-checks. Outputs to `hardware/case/out/`
  (STEP and checked STL files are tracked. Use
  `CASE_OUT=hardware/case/out-dev` for scratch builds).
- `gen_cover.py` generates the cover using the tub's port, gasket and magnet positions.
- `probe_bores.py` checks the port profiles and the floor beneath them.
  It also checks the full 12.35 × 6.50 mm USB-C overmold and Ø9.50 mm
  TRRS boot envelopes against both case pieces across the modeled
  socket stack and gasket travel. CI runs it on fresh and recorded STEP exports.
- `check_case_exports.py` compares the recorded fabrication solids with a fresh
  build, ignoring STEP header dates.
- `requirements.txt` — pinned CadQuery (`hardware/case/.venv`, Python 3.12).

## Component fit

Run the fit check with the case Python and the KiCad 10 model below.
Set `KICAD10_3DMODEL_DIR` to the installation's 3D model directory,
or pass the full STEP path directly.

```sh
hardware/case/.venv/bin/python hardware/case/check_component_fit.py \
  "$KICAD10_3DMODEL_DIR/Connector_JST.3dshapes/JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal.step" \
  --switch-lead-mm 3.25
```

The checker tests jack handedness, the USB-C and TRRS plug envelopes,
the liner clearance from the suspended plate, the JST service envelope,
power-switch fit and lead clearance, the swept diode-to-tub clearance, and
TRRS boot clearance at the routed PCB edge. Pass `--switch-lead-mm 3.25`
to model the finished assembly. Omit it to
model the nominal stock leads as a negative control. `CASE_OUT` selects
an alternate STEP directory. CI checks both lead lengths against the
orderable STEPs using the SHA-256-verified KiCad 10.0.6 JST model.

## Coordinate frame

- Units mm. Frame = KiCad board frame (same as `lands.json` / plate DXF).
- z = 0 is the PCB top surface. Plate underside +1.00, plate top +2.20
  (1.2mm plate, 1.00mm gap). The v0.6.1 STEP volumes per half are
  approximately **60.5 cm³** for the tub and **26.8 cm³** for the cover.

## Checking a current case build

```sh
export CASE_OUT=out/case-dev
hardware/case/.venv/bin/python hardware/case/gen_case.py
hardware/case/.venv/bin/python hardware/case/gen_cover.py
hardware/case/.venv/bin/python hardware/case/check_case_exports.py "$CASE_OUT"
hardware/case/.venv/bin/python hardware/case/probe_bores.py
hardware/case/.venv/bin/python hardware/case/mirror_gate.py
```

For a v0.6.1 first article, use the matched PCB, plate, and case files
listed in the [print manifest](print/v0.6.1/MANIFEST.txt).
The static job verifies the order files' hashes. The case job compares
a fresh build with the four orderable STEPs and probes both sets. Run `export_case_stls.py --check` to verify the slicer meshes against their STEP inputs.

See the [case specification](../spec/case.md) for dimensions and the
[changelog](../../CHANGELOG.md) for earlier revisions.
