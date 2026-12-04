# Hojicha44 renders

Keep selected README images in Git. For future published sets, attach the
full-resolution images as release assets so they stay available without
adding their full size to each clone.

## Current v0.6.0 renders

The [v0.6.0 gallery](output/v0.6.0/README.md) indexes all studio,
environment, play, artisan and PCB views. The presentation PNGs are
3200 × 2000. The six KiCad PNGs are 1960 × 1400 and show the top, underside
and populated isometric view of each board.

The nice!nano USB end follows the socket orientation on both halves.
The exploded view shows the two sets of PORON pads and the through-cut
plate. Optional acoustic foam is a builder choice and has no release drawing.

Rebuild from the repository root. Fetch the pinned keycaps with
`bash media/renders/fetch_keycaps.sh`, or set `H44_KEYCAP_MESHES` to the
`parts/` directory of an asset pack with keycap provenance. The
default local asset cache is `media/renders/output/assets/`.

```sh
hardware/case/.venv/bin/python media/renders/build_assets.py
blender -b --python-exit-code 1 --python media/renders/scene.py -- \
  --colourway bright --setups bright --shots hero,exploded,orbit,top \
  --stack-colors --res 3200x2000 --samples 16
blender -b --python-exit-code 1 --python media/renders/scene.py -- \
  --colourway dark --setups dark --shots hero,orbit,top --res 3200x2000 --samples 16
blender -b --python-exit-code 1 --python media/renders/scene.py -- \
  --colourway play --setups bright --shots hero --res 3200x2000 --samples 24 \
  --out media/renders/output/v0.6.0/play
blender -b --python-exit-code 1 --python media/renders/scene.py -- \
  --colourway artisan --setups bright --shots artisan --res 3200x2000 --samples 24 \
  --out media/renders/output/v0.6.0/artisan
blender -b --python-exit-code 1 --python media/renders/scene_env.py -- \
  --shots mat --res 3200x2000 --samples 32
python3 media/renders/render_pcb.py all
```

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
to commit `8e4b89b484cafe3bcaced6b459a4e29660991a40`. The current set uses
Saddle, Saddle Homing and Thumb variants.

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
