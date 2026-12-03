# Hojicha44 — Open by design

One Instagram carousel for Cypherico. Upload `slide-01.png` through `slide-05.png` in order. Each image is 2160 × 3840 with an embedded sRGB profile. [Contact sheet](contact-sheet.png) · [Post caption](caption.md) · [Engineering evidence](evidence.md)

The repository URL is in the caption. Use that same URL as the Instagram profile link when publishing if you want viewers to have a tappable destination.

## Regenerate the artwork

The artwork build uses the bundled images, fonts, vector originals with raster derivatives, keymap extracts and actual Ergogen design points. It works without a repository checkout or network access once Python dependencies are installed. The tested environment used Python 3.14 and Pillow linked to FreeType with WOFF2 support.

```sh
python3 -m pip install -r source/requirements.txt
python3 source/render_slides.py
```

## Rebuild the CAD evidence

Use the recorded Hojicha44 v0.5.4 left tub and cover STEP files. The checked input came from commit `3833252735149e6f5fcac9ee0dbf64a79029f87a`. Set `CAROUSEL` to this directory, `HOJICHA` to the Hojicha44 checkout and `SCRATCH` to an empty scratch directory.

```sh
"$HOJICHA/case/.venv/bin/python" "$CAROUSEL/source/generate_accessories.py" \
  "$HOJICHA/case/out" "$SCRATCH"
blender -b --python-exit-code 1 --python "$CAROUSEL/source/render_cad.py" -- \
  "$SCRATCH" "$CAROUSEL/source/assets"
python3 "$CAROUSEL/source/render_slides.py"
```

The CAD commands use CadQuery 2.5.2 from `hardware/case/requirements.txt` and Blender 5.3. The generator reads the recorded STEP files and emits scratch STL meshes and STEP files for the revised tub and contoured wrist rest. The Blender script also renders the original left tub for slide 2. [Engineering evidence](evidence.md)
