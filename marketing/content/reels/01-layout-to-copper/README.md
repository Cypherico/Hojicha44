# From key positions to copper

A 22-second Hojicha44 reel for after the PCB carousel. A title card dissolves into the opening collage of the supplied Lily58, Sofle, Corne and Ferris reference photographs. The keys move between shapes from the archived v1, v2, v4 and v7 Hojicha44 layouts. The animation matches by legend, hand and proximity. Added and removed keys animate in place. The schematic and routing stages use KiCad exports of the Hojicha44 left half. Switch columns, other schematic components and groups of PCB footprints arrive in stages. The copper follows plotted traces. Their order reconstructs development for the reel. The final cut moves from the real board and switch geometry to the project's populated-board render.

**Caption**

The Hojicha44 started as a set of key positions. Follow them through the switch matrix, footprint placement and copper routing to the finished left half.

Development sequence reconstructed from the Hojicha44 design files.

Photo subjects and project references [Lily58](https://github.com/kata0510/Lily58), [Sofle](https://josefadamcik.github.io/SofleKeyboard/), [Corne](https://github.com/foostan/crkbd), [Ferris](https://github.com/pierrechevalier83/ferris).

## Music

The reel uses an original solo piano cue with a lightly rolled final chord
and a natural decay. The audio is synthesized from scratch by `score.py` and contains no
third-party recordings or samples. The original soundtrack is provided under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

## Render from the repository root

Requirements are Blender, KiCad CLI, Node, ImageMagick, FFmpeg and Python with Pillow and NumPy. The Blender shot uses the board, switch and placement assets from `marketing/renders/output/assets`. If those assets are missing, build them with the project render asset pipeline described in `marketing/renders/README.md`. The compositor uses macOS New York and Menlo fonts.

```sh
frames=$(mktemp -d)
blender -b --python-exit-code 1 --python marketing/content/reels/01-layout-to-copper/render_board.py -- "$frames"
reel=marketing/content/reels/01-layout-to-copper
python3 "$reel/render.py" --board-frames "$frames" --output "$reel/hojicha44-01-master.mp4"
ffmpeg -i "$reel/hojicha44-01-master.mp4" -vf scale=1080:1920:flags=lanczos,setsar=1 \
  -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a copy -movflags +faststart \
  "$reel/hojicha44-01-reel.mp4"
```
