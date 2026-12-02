# Hojicha44

**A low-profile wireless split built around a gasket-mount 44-key layout.**

While the Corne makes a strong case for a compact, column-staggered split, the Sofle for rotary controls and more keys within reach, the Lily for simplicity, none quite fully combine a balanced layout with encoders, plus a sound/feel-focused gasket mount. For Hojicha44, I wanted to combine the best of each while adding our own mounting: a 44-key layout with four keys along each thumb’s arc, a knob on each half, and a gasket-mounted switch plate designed with acoustics in mind.

This is still a work-in-progress, but the design has been checked thoroughly enough to share. Sound and feel are yet to be fully tuned!

[![Hojicha44 in cream with warm accents, showing the two staggered halves and their rotary knobs](marketing/renders/output/v0.5.4/previews/hero-bright.webp)](marketing/renders/output/v0.5.4/bright/hero.png)

## Gasket mount

Each half suspends a polycarbonate switch plate on PORON pads. While such gasket mounts are common in full enthusiast mechnaical keyboards, they are quite seldom found in split keyboards, something I aimed to change. The pads are intended to limit the vibration that travels from the plate into the shell thereby fostering a deeper, cleaner, more thocky sound signature, while the plate material and gasket preload give us ways to tune how a keystroke feels and sounds, allowing us to create the 'cloud-like' cushion so sought after. A magnetic cover provides access to the stack.

<p>
  <a href="marketing/renders/output/v0.5.4/bright/exploded.png"><img src="marketing/renders/output/v0.5.4/previews/exploded-bright.webp" width="49%" alt="Exploded render showing the switch plate and PCB between the magnetic cover and lower shell"></a>
  <a href="marketing/renders/output/v0.5.4/dark/hero.png"><img src="marketing/renders/output/v0.5.4/previews/hero-dark.webp" width="49%" alt="Dark-finish studio render of both assembled halves"></a>
</p>

## Layout and firmware

Hojicha44 is designed as a columnar layout - largely the most ergonomic for most people - and the four-key thumb curves - ensuring easy reach. T

The base layer keeps QWERTY familiar; the thumb layers then bring numbers, symbols, navigation, and media controls into reach via ZMK layers. Both knobs turn for volume, scroll, or track control by layer, and press to mute. We also have home-row mods (though, with a higher learning curve, these are optional).

Each half runs ZMK on a nice!nano v2, with Choc v1 hotswap sockets and a Bluetooth link between the halves. Wired connection, both between halves and to host, is also supported.

<p>
  <a href="marketing/renders/output/v0.5.4/bright/top.png"><img src="marketing/renders/output/v0.5.4/previews/top-bright.webp" width="49%" alt="Top view of the 44-key layout, showing the column stagger and four keys on each thumb arc"></a>
  <a href="marketing/renders/output/v0.5.4/play/bright/hero.png"><img src="marketing/renders/output/v0.5.4/previews/hero-play.webp" width="49%" alt="Play colorway with colored keycaps highlighting the thumb keys and outer columns"></a>
</p>

[Explore the keymap](software/keymap.md) · [Browse the render gallery](marketing/renders/output/v0.5.4/README.md)

## Parametric design, with agents in the loop

The entire project is designed to be parametric and agent-driven.

The [Ergogen layout](hardware/layout/ergogen/config.yaml) defines the switch positions and board outline; those exports then feed the PCB and plate generators. The [CadQuery case](hardware/case/) uses the plate geometry and shared stack dimensions for the gasket seats, enclosure, and port clearances. The [layout specification](hardware/spec/layout.yaml) also drives all four ZMK keymap variants.

Coding agents helped develop generators, explore design variants, and write checks for assumptions such as mirrored geometry, drill alignment, and component fit. The repository keeps the specifications, generators, and checks alongside the outputs so that any design change can be traced and reviewed, and verified.

## Project files

| Area                        | What’s there                                                                       |
| --------------------------- | ---------------------------------------------------------------------------------- |
| [Hardware](hardware/)       | Ergogen layout, KiCad projects, plate and case CAD, and engineering specifications |
| [Software](software/)       | ZMK shield, firmware configuration, and keymap variants                            |
| [Marketing](marketing/)     | Brand assets, Instagram posts and reels, Blender pipeline, and render galleries    |
| [Project archive](archive/) | Development roadmap, research notes, layout studies, and campaign drafts           |

**v0.5.4 is the engineering sample.** Fabrication references and the physical qualification checklist are available in the [manufacturing notes](hardware/pcb/MANUFACTURING.md) and [first-article checklist](hardware/spec/first-article.md).

## License

Unless a file or directory says otherwise, the original Hojicha44 hardware design files are distributed under the [Prusa Open Community License v1.1 (OCL)](LICENSE), with no add-on conditions. Third-party files and components retain their own licenses.
