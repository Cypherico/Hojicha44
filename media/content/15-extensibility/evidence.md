# Source and engineering evidence

## Version and scope

The engineering baseline is the local Hojicha44 checkout, commit `3833252735149e6f5fcac9ee0dbf64a79029f87a`, with v0.5.4 fabrication records. The accessory generator reads the recorded left tub and cover STEPs and writes new solids and posed render meshes to a scratch directory. The local working tree supplied newer branding files, the local hardware licence and its README wording. I checked the public repository page but could not independently confirm that exact commit from the public commit URL. No remote write or publishing was performed. [Hojicha44 repository](https://github.com/cypherico/hojicha44)

Inspected the repository README, case and render instructions, static tests, CI workflow and keymap specification. A search of the project and its parent directories found no applicable `AGENTS.md`. The contribution graphic adapts the contribution-flow diagram in the adjacent website’s `public/index.html`, using its main-line and returning feature-branch structure. The carousel uses Instrument Serif, Instrument Sans and IBM Plex Mono from the supplied in-repository site. The adjacent website checkout at `99a135ffc395cba759b355286b92b9da5ecfd4ca` specifies a Noto Serif/Georgia heading stack. The original logo vectors are from the local Cypherico pack.

## What appears on the slides

| Slide | Source and treatment |
|---|---|
| 01 | Actual v0.5.4 assembled studio render from `media/renders/output/v0.5.4/bright/hero.png`, cropped and lightly warmed. Clay mark from `media/logo/cypherico-symbol.svg`. |
| 02 | `hardware/layout/ergogen/config.yaml` supplies the editable Ergogen layout. The diagram draws real generated points and rotations from `node hardware/layout/generators/dump_points.cjs`. The CAD image uses the recorded left tub STEP. The copper plot comes from `hardware/pcb/kicad/Hojicha44-Left.kicad_pcb` with front copper and board outline. The paired `hardware/pcb/kicad/Hojicha44-{Left,Right}.kicad_pcb` and `.kicad_sch` files are the board and schematic sources. The keymap image uses the conditional-layers block in the generated macOS left-space keymap. |
| 03 | Matched orthographic CAD renders of the original left enclosure, flat and with a continuous 2° underside taper. The source excerpt shows a real addition in `source/generate_accessories.py`. The recorded case comes from `hardware/case/out/`. Its parametric sources are `hardware/case/params.py`, `hardware/case/gen_case.py` and `hardware/case/gen_cover.py`, which derive from the layout rim and plate geometry. |
| 04 | A separate wrist rest with a mating edge derived from the recorded left tub, shown alongside the case. The key diagrams use the physical thumb order from `firmware/keymap.md` and excerpts from `firmware/config/variants/hojicha44_mac_left.keymap` and `hojicha44_mac_right.keymap`. `hardware/spec/layout.yaml` and `firmware/config/gen_keymap.py` are the editable inputs for these generated ZMK variants. |
| 05 | The website-inspired branch is a hypothetical contribution flow. An optional pull request goes back to Hojicha44 for review. Cream lockup from `media/logo/cypherico-logo-reversed.svg`. |

Copper plot command used KiCad’s CLI with `pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet --black-and-white --layers F.Cu,Edge.Cuts` and the left PCB input above. The SVG was rasterised and recoloured for the carousel. The bundled logo PNGs were rasterised from the supplied SVG paths, with the existing palette values substituted for CSS `currentColor` for renderer compatibility.

## Agent-assisted example

Working prompt: “Give the underside a subtle 2° taper. Keep the gasket mounting geometry intact.”

The revised tub uses the recorded floor perimeter as the extrusion boundary and a plane at a 2° angle to the original floor to cut its new underside. The taper is fused into one continuous tub solid. All added volume lies below the original floor. The cover is rotated with the tub. The gasket and connector interfaces retain their geometry in the case frame.

The wrist rest’s mating side is cut using a 2 mm offset of the real tub floor’s outer CAD wire. Its exterior edge follows a spline, with a rounded upper edge on the palm side.

## CAD validation

Ran the commands in the README with CadQuery 2.5.2 and Blender 5.3. [Actual validation output](source/records/accessories.log) · [Render log](source/records/render-cad.log)

- The added taper had zero volumetric overlap with the original tub and cover before fusion. The resulting tub was a single valid solid with the original tub volume plus the exact added material. The original cover volume was preserved. The wrist rest also had zero volumetric overlap with both case parts.
- The wrist rest has a 2.00 mm minimum gap to the tub. The revised tub and wrist rest passed STEP round-trip validity checks. Exported STLs were checked for closure, consistent orientation, and volume agreement against their CAD solids.
- The taper adds 64,934.95 mm³ below the original floor and varies from 0.60 to 6.42 mm in vertical thickness. The revised tub is 122.11 cm³, above the stock tub generator’s 82 cm³ limit. The stock fabrication candidate and its engineering gates remain separate. Right-side geometry, desk stability, connector use at the new angle, physical fit, acoustics and fabrication were outside the trial.

## Export checks

Inspected all five exports at 2160 × 2700 and side by side at 360 × 450. Checked source excerpts, text fit, reading order, colour contrast and logo rendering. The renderer enforces the 144 px export text safe margin. Artwork is supersampled before downsampling to the final export. The 720 px-per-slide contact sheet is a separate preview. Each final is RGB PNG with an embedded sRGB profile. Regenerating from the bundled artwork inputs produced byte-identical slides and contact sheet in the tested environment.

## Licences and attribution

- **Hardware.** At the time of the carousel review, the supplied working-tree `LICENSE` and README covered original hardware design files under the Prusa Open Community License v1.1 with no add-ons. The OCL permits non-commercial modification and sets conditions on redistribution of derivatives and commercial replication. This is why the caption says “editable” and omits the open-hardware tag. The bundled copy records the terms used for that review. See the [current project hardware licence](../../../LICENSE) for the current checkout. The examined print/release/render manifests did not supply separate broad rights for all generated files. [Historical hardware licence](source/records/HARDWARE-LICENSE.txt) · [OSHWA definition](https://oshwa.org/resources/open-source-hardware-definition/)
- **Software and documentation.** The project root licence wording scopes original hardware designs. I found no dedicated grant for the project’s firmware configuration, documentation or generator scripts. The npm manifest declares ISC for that package, which I treated as package metadata rather than a grant over unrelated files. The pinned upstream ZMK project uses MIT. The separate website checkout has an AGPL-3.0 licence. None of these establish blanket rights for the artwork or logo. [Pinned ZMK licence](https://github.com/zmkfirmware/zmk/blob/edf5c0814fd3ea202e43aad2d68fd32e882a518c/LICENSE)
- **KiCad.** `hardware/plate/vendor_footprints/README.md` identifies two stock KiCad vendor footprints as CC BY-SA 4.0, with their original notices. The board plot includes original Hojicha44 routing and library-derived pads. [KiCad library licence](https://www.kicad.org/libraries/license/)
- **Keycap geometry in the hero.** KLP Lamé by braindefender (Nikita Shirokov), CC BY-SA 4.0, pinned by the project render documentation to `8e4b89b484cafe3bcaced6b459a4e29660991a40`. Slide 01 crops and lightly warms the existing render. Credit is also in the caption. [Keycap project](https://github.com/braindefender/KLP-Lame-Keycaps) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
- **Typography and identity.** Instrument Serif, Instrument Sans and IBM Plex Mono are supplied site font assets under SIL OFL 1.1. The included notices accompany the bundled fonts. Cypherico marks come from the supplied local logo pack. [Font licences](source/records/fonts/)
