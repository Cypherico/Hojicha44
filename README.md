# Hojicha44

https://hojicha44.vercel.app/

**A low-profile wireless split built around a gasket-mounted 42-key layout.**

While the Corne makes a strong case for a compact, column-staggered split, the Sofle for rotary controls and more keys within reach, and the Lily for simplicity, none quite fully combine a balanced layout with encoders, plus a sound/feel-focused gasket mount. For Hojicha44, I wanted to combine the best of each while adding my own mounting: a 42-key layout with three keys along each thumb’s arc, a knob on each half, and a gasket-mounted switch plate designed with acoustics in mind.

This is still a work-in-progress, but the design has been checked thoroughly enough to share. Sound and feel are yet to be fully tuned!

[![Hojicha44 v0.6.2 studio render with three thumb keys and a rotary encoder per half](media/renders/output/v0.6.2/previews/hero-bright.webp)](media/renders/output/v0.6.2/bright/hero.png)

The v0.6.2 engineering candidate uses the stock encoder shaft. The [lower-profile encoder and thumb bevel prototype](media/renders/output/low-profile-prototype/knob-and-thumb-detail.webp) is experimental and still needs a physical fit check.

## Gasket mount

Each half suspends a polycarbonate switch plate on PORON pads. While such gasket mounts are common in full enthusiast mechanical keyboards, they are quite seldom found in split keyboards, something I aimed to change. The pads are intended to limit the vibration that travels from the plate into the shell thereby fostering a deeper, cleaner sound signature, while the plate material and gasket preload give me ways to tune how a keystroke feels and sounds, allowing me to create the 'cloud-like' cushion so sought after. A magnetic cover provides access to the stack.

<p>
  <a href="media/renders/output/v0.6.2/bright/exploded.png"><img src="media/renders/output/v0.6.2/previews/exploded-bright.webp" width="49%" alt="Exploded render showing the switch plate and PCB between the magnetic cover and lower shell"></a>
  <a href="media/renders/output/v0.6.2/dark/hero.png"><img src="media/renders/output/v0.6.2/previews/hero-dark.webp" width="49%" alt="Dark-finish studio render of both assembled halves"></a>
</p>

[v0.6.2 render gallery](media/renders/output/v0.6.2/README.md)

## Layout and firmware

Hojicha44 has a 42-key column-staggered layout with three thumb keys per half. The layer keys sit beneath the innermost finger columns.

The base layer keeps QWERTY familiar; the thumb layers then bring numbers, symbols, navigation, and media controls into reach via ZMK layers. Both knobs turn for volume, scroll, or track control by layer, and press to mute. I also included home-row mods (though, with a higher learning curve, these are optional).

Each half runs ZMK with Choc v1 hotswap sockets and a Bluetooth link between the halves. The central half also supports USB HID. The historical carrier uses a nice!nano v2 with USB bootloader recovery. The integrated carrier uses a soldered nRF52840 radio module and has dedicated SWD pads.

![Top view of the 42-key layout](hardware/layout/generated/v2/keymap.png)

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

**Current hardware · [v0.7.7-fit](hardware/current/README.md)**

[KiCad projects](hardware/current/KiCad/) · [Case and plate CAD](hardware/current/Mechanical/) · [Battery study](hardware/current/Battery/Protection.md) · [Verification](hardware/current/Verification/)

Use this design for development. Run `npm run hardware:check` to verify the snapshot.
The battery cutoff is modeled only. Fabrication, assembly, power and live cells remain on hold.

**Last issued engineering archive · v0.7.6**

Technical CAM review only, subject to the [qualification register](hardware/spec/qualification.json).
The older archive lacks the revised USB notches, harness slots and matched case parts.

[Integrated design sources](hardware/pcb/integrated/README.md) ·
[Remediation and verification](hardware/pcb/integrated/evidence/v0.7.6/CHANGES.md) ·
[Technical CAM package](hardware/pcb/releases/v0.7.6/Hojicha44-v0.7.6-engineering-CAM.zip) ·
[Package checksum](hardware/pcb/releases/v0.7.6/Hojicha44-v0.7.6-engineering-CAM.zip.sha256)

v0.6.8 historical carrier and build reference

[Hardware specification](hardware/spec/hardware.md) ·
[Assembly guide](hardware/spec/assembly.md) ·
[Local CAM and BOM](hardware/pcb/releases/v0.6.8/) ·
[Reference case and knob manifest](hardware/case/print/v0.6.8/MANIFEST.txt) ·
[Firmware guide](firmware/README.md) ·
[Engineering results and open issues](hardware/spec/remediation-v0.6.8.md)

[Engineering decisions](hardware/decisions/README.md) · [Changelog](CHANGELOG.md)

## License

Unless a file or directory says otherwise, the original Hojicha44 hardware design files are distributed under the [CERN Open Hardware Licence Version 2 – Strongly Reciprocal (CERN-OHL-S-2.0)](LICENSE). Third-party files and components retain their own licenses.

Original hardware generation and validation tooling is licensed under the [MIT License](TOOLING-LICENSE). The npm package is private, and its dependencies retain their own licenses.
