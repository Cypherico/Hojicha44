# Integrated KiCad footprints

Integrated.pretty is the canonical library for this carrier. The generator copies it into each KiCad project. Matrix switch and diode placements come from the preserved v0.6.8 PCB and are compared against this library by DRC. The six named thumb entries preserve their deliberate handed offsets. Local paste, silk, PTH slots and RF experiments do not depend on updates to the system KiCad libraries.

The project snapshots were derived from KiCad 10 stock land patterns or the Hojicha44 project library already present in the repository. Stock-derived library files retain the [KiCad library license and exception](https://www.kicad.org/libraries/license/). The two local mechanical models retain the [original project and third-party terms](../../kicad/Hojicha44.3dshapes/README.md).
