# Hojicha44

https://hojicha44.vercel.app/

**A low-profile wireless split built around a gasket-mounted 44-key layout.**

While the Corne makes a strong case for a compact, column-staggered split, the Sofle for rotary controls and more keys within reach, and the Lily for simplicity, none quite fully combine a balanced layout with encoders, plus a sound/feel-focused gasket mount. For Hojicha44, I wanted to combine the best of each while adding my own mounting: a 44-key layout with four keys along each thumb’s arc, a knob on each half, and a gasket-mounted switch plate designed with acoustics in mind.

This is still a work-in-progress, but the design has been checked thoroughly enough to share. Sound and feel are yet to be fully tuned!

[![Hojicha44 in cream with warm accents, showing the two staggered halves and their rotary knobs](media/renders/output/v0.5.4/previews/hero-bright.webp)](media/renders/output/v0.5.4/bright/hero.png)

## Gasket mount

Each half suspends a polycarbonate switch plate on PORON pads. While such gasket mounts are common in full enthusiast mechanical keyboards, they are quite seldom found in split keyboards, something I aimed to change. The pads are intended to limit the vibration that travels from the plate into the shell thereby fostering a deeper, cleaner sound signature, while the plate material and gasket preload give me ways to tune how a keystroke feels and sounds, allowing me to create the 'cloud-like' cushion so sought after. A magnetic cover provides access to the stack.

<p>
  <a href="media/renders/output/v0.5.4/bright/exploded.png"><img src="media/renders/output/v0.5.4/previews/exploded-bright.webp" width="49%" alt="Exploded render showing the switch plate and PCB between the magnetic cover and lower shell"></a>
  <a href="media/renders/output/v0.5.4/dark/hero.png"><img src="media/renders/output/v0.5.4/previews/hero-dark.webp" width="49%" alt="Dark-finish studio render of both assembled halves"></a>
</p>

[Render gallery](media/renders/output/v0.5.4/README.md)

## Layout and firmware

Hojicha44 is designed as a columnar layout - largely the most ergonomic for most people - and the four-key thumb curves - ensuring easy reach.

The base layer keeps QWERTY familiar; the thumb layers then bring numbers, symbols, navigation, and media controls into reach via ZMK layers. Both knobs turn for volume, scroll, or track control by layer, and press to mute. I also included home-row mods (though, with a higher learning curve, these are optional).

Each half runs ZMK on a nice!nano v2, with Choc v1 hotswap sockets and a Bluetooth link between the halves. Wired connection, both between halves and to host, is also supported.

<p>
  <a href="media/renders/output/v0.5.4/bright/top.png"><img src="media/renders/output/v0.5.4/previews/top-bright.webp" width="49%" alt="Top view of the 44-key layout, showing the column stagger and four keys on each thumb arc"></a>
  <a href="media/content/01-layout/03-keymap.jpg"><img src="media/renders/output/v0.5.4/previews/base-keymap.webp" width="49%" alt="Rendered macOS base keymap with left-thumb Space, showing Hojicha44’s column stagger and thumb arcs"></a>
</p>

[Keymap](firmware/keymap.md)

## Design and development

The entire project is designed to be parametric and agent-driven.

The [Ergogen layout](hardware/layout/ergogen/config.yaml) defines the switch positions and board outline; those exports then feed the PCB and plate generators. The [CadQuery case](hardware/case/) uses the plate geometry and shared stack dimensions for the gasket seats, enclosure, and port clearances. The [layout specification](hardware/spec/layout.yaml) also drives all four ZMK keymap variants.

Coding agents helped develop generators, explore design variants, and write checks for assumptions such as mirrored geometry, drill alignment, and component fit. The repository keeps the specifications, generators, and checks alongside the outputs so that any design change can be traced and reviewed and verified.

## Project files

| Area                                 | What’s there                                                                       |
| ------------------------------------ | ---------------------------------------------------------------------------------- |
| [Hardware](hardware/)                | Ergogen layout, KiCad projects, plate and case CAD, and engineering specifications |
| [Firmware](firmware/)                | ZMK shield, firmware configuration, and keymap variants                            |
| [Media](media/)                      | Brand assets, Instagram posts and reels, Blender pipeline, and render galleries    |
| [Project archive](archive/README.md) | Development roadmap, research notes, and layout studies                            |

**v0.5.4 is the engineering sample.** Fabrication references and the physical qualification checklist are available in the [manufacturing notes](hardware/pcb/MANUFACTURING.md) and [first-article checklist](hardware/spec/first-article.md).

[Engineering decisions](hardware/decisions/README.md) · [Changelog](CHANGELOG.md)

## License

Unless a file or directory says otherwise, the original Hojicha44 hardware design files are distributed under the [CERN Open Hardware Licence Version 2 – Strongly Reciprocal (CERN-OHL-S-2.0)](LICENSE). Third-party files and components retain their own licenses.

Original hardware generation and validation tooling is licensed under the [MIT License](TOOLING-LICENSE). The npm package is private, and its dependencies retain their own licenses.
