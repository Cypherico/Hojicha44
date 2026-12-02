# Inside Hojicha44

A vertical exploded view of the left half. The opening title holds for two
seconds in the dark green Design Log layout and fades briefly into its
background. A clean cut starts the
assembly sequence with the bottom case gliding into position. The PCB, plate and cover follow
shallow curves. Pads arrive in pairs. Switches and keycaps enter in
overlapping groups of up to four, easing directly into place. The
completed stack ends with a 19-degree sweep. Matte illustration materials
keep the mapped KiCad routes, silk and pad colours stable through the sweep. A sparse, muted piano cue leaves long rests between chords.

The geometry, component placements and PCB routing come from the existing
studio pipeline in `marketing/renders/scene.py` and its v0.5.4 asset cache. The plate
uses a tinted illustration finish for separation. The offsets and movement
present the design as an exploded view.

## Regenerate

Prepare the studio asset cache as documented in
[`marketing/renders/README.md`](../../../renders/README.md). From the repository root,
use an empty frame directory for a new render. The script rebuilds the
Cycles render scene each frame to keep material assignments consistent as
parts enter. The title compositor uses Pillow, NumPy, FFmpeg, and the macOS
New York and Menlo fonts.

```sh
reel_dir=marketing/content/reels/04-inside-hojicha44
frames=$(mktemp -d)
blender -b --python-exit-code 1 --python "$reel_dir/render.py" -- \
  "$frames" --samples 4
python3 "$reel_dir/title_card.py" "$frames" \
  "$reel_dir/hojicha44-04-reel.mp4"
```

Use `--frames 1 27 54 81 107 137 167 192 249 288 --width 540` in a separate directory for a
quick visual check. Add `--metal` on systems where Blender can see a Metal
render device.
