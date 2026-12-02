# Hojicha44 reels

## Design and showcase cuts

| Reel | Source |
| --- | --- |
| [The 0.41 mm mistake](02-the-mirror-error/hojicha44-the-mirror-error.mp4) | The PCB outline DXF from the parent of `81c1835` and from the corrected commit. The overlay reflects the right half across the design mirror axis. |
| [Cutting the cover](03-one-opening/hojicha44-one-opening.mp4) | The left plate's 22 switch cutouts, the cover generator's clearance cutters and the actual overhead CAD render. The fused cutters give an 18-key main opening and thumb openings for three keys and one key. |
| [One keypress](05-one-keypress/hojicha44-one-keypress.mp4) | The F key's switch and diode copper from the committed left KiCad board. The overhead module render supplies the nice!nano component detail. The on-screen typing illustrates the generated `mac_left` firmware bindings. |
| [One lamp, one take](06-one-lamp/hojicha44-one-lamp.mp4) | The left-half render cache, a locked camera and one moving rectangular area light with soft world fill. Intermediate frames blend adjacent light samples. |

The first three cuts use a quiet, original programmatic piano cue. The lamp
study is silent. Keycap geometry used in the product shots comes from the
[KLP Lamé project](https://github.com/braindefender/KLP-Lame-Keycaps) under
CC BY-SA 4.0. The [render guide](../../renders/README.md#keycaps) records the pinned revision.

## Rebuild

Run from the repository root with the render assets prepared as described
in [the render guide](../../renders/README.md). The design reels use the
case environment for CAD extraction and Python with Pillow, NumPy, and SciPy,
macOS New York, Menlo and Avenir Next, and FFmpeg for compositing.

```sh
work=$(mktemp -d)
hardware/case/.venv/bin/python marketing/content/reels/design_geometry.py "$work/design.json"
blender -b --python-exit-code 1 --python marketing/content/reels/product_shots.py -- \
  top "$work/top" --samples 12
python3 marketing/content/reels/design_reels.py mirror "$work" "$work/mirror.mp4"
python3 marketing/content/reels/design_reels.py opening "$work" "$work/opening.mp4"
python3 marketing/content/reels/design_reels.py keypress "$work" "$work/keypress.mp4"
blender -b --python-exit-code 1 --python marketing/content/reels/product_shots.py -- \
  lamp "$work/lamp" --samples 5
ffmpeg -framerate 6 -i "$work/lamp/%03d.png" \
  -vf 'minterpolate=fps=24:mi_mode=blend,setsar=1,scale=out_color_matrix=bt709' \
  -frames:v 192 -c:v libx264 -preset fast -crf 17 -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -movflags +faststart "$work/lamp.mp4"
```
