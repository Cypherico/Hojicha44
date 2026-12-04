# Hojicha44 renders

Keep selected README images in Git. For future published sets, attach the
full-resolution images as release assets so they stay available without
adding their full size to each clone.

## Current v0.6.2 renders

The [v0.6.2 gallery](output/v0.6.2/README.md) indexes all studio,
environment, play, artisan and PCB views. The presentation PNGs are
3200 × 2000. The six KiCad PNGs are 1960 × 1400 and show the top, underside
and populated isometric view of each board.

The nice!nano USB end follows the socket orientation on both halves.
The exploded view shows the two sets of PORON pads and the through-cut
plate. Optional acoustic foam is a builder choice and has no release drawing.

From the repository root, provision Python 3.12 with the pinned
[render dependencies](requirements-molab.txt), KiCad 10.0.6 with its stock
models, and Blender 5.3.0. Build from the checksum-verified keycap STEP
sources. Use an empty directory for the asset pack.

```sh
export H44_RENDER_ASSETS="$(mktemp -d)"
bash media/renders/fetch_keycaps.sh
hardware/case/.venv/bin/python media/renders/build_assets.py
bash media/renders/render_candidate.sh media/renders/output/v0.6.2
python3 media/renders/manifest.py media/renders/output/v0.6.2 --check
blender -b --python-exit-code 1 --python media/renders/check_cap_fit.py
```

Unset `H44_RENDER_ASSETS` to use the installed cache at
`media/renders/output/assets/`. Install only a freshly verified pack
to that path. KiCad STEP export may vary in record ordering or
metadata across runs. The provenance records the exact files used.

## Pipeline notes

- `build_assets.py` derives meshes and placements from the fabrication files.
  It records input hashes in the local asset provenance file.
- `CASE_OUT` selects alternate case STEPs. Build into a scratch directory
  when reviewing candidate changes to the case.
- `H44_RENDER_ASSETS` selects a different local asset directory.
  Use `--framecheck` with the studio script to verify camera framing.
- The [changelog](../../CHANGELOG.md) links the current and historical
  fabrication revisions. Earlier render galleries are kept in `output/`.

## Keycaps

[KLP Lamé](https://github.com/braindefender/KLP-Lame-Keycaps) by Nikita Shirokov
(braindefender), CC BY-SA 4.0. The Choc stem and Choc size sources are pinned
to commit `8e4b89b484cafe3bcaced6b459a4e29660991a40`. The reference uses Choc-size Normal Tilted on all 42 keys. Rotated thumbs follow the plate openings. MBK PBT caps are a compatible candidate subject to a separate fit check. Only the artisan presentation replaces one cap.

The render uses the full stock EC11E15244G1 shaft and a Ø16.8 × 9.2 mm candidate knob. Its skirt sits at 17.34 mm above the PCB, with 7.2 mm shaft engagement. The desk mat scene depicts BLE operation. [Alps encoder drawing](https://tech.alpsalpine.com/e/products/detail/EC11E15244G1/)

## Hosted notebook prerequisites

Provision Blender, KiCad with stock 3D models, and Python 3.12 with the
versions in [requirements-molab.txt](requirements-molab.txt) in a trusted
runtime before launching `molab_hires_render.py`. Use verified vendor
packages or an approved image. The notebook runs the render scripts from
its configured repository checkout, so use a repository and ref you trust.

- `H44_BLENDER` and `H44_KICAD_CLI` select the executables when they
  are outside PATH.
- `KICAD10_3DMODEL_DIR` points to the installed models.
- `H44_RENDER_PYTHON` points to the provisioned environment's Python.
- `H44_SILK_FONT` optionally points to an installed font.
