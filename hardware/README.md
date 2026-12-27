# Hojicha44 hardware

| Directory | Contents |
| --- | --- |
| [Current design](current/) | v0.7.7-fit boards, matching mechanical files, rebuild scripts and verification |
| [Layout](layout/) | Ergogen configuration and the points and outline consumed by the hardware generators |
| [PCB](pcb/) | KiCad projects, board generators, fabrication releases, and manufacturing notes |
| [Plate](plate/) | Polycarbonate plate generator, cut files, and gasket land geometry |
| [Case](case/) | CadQuery enclosure, STEP exports, and print records |
| [Specifications](spec/) | Electronics, key layout, mechanical stack, BOM, and first-article checks |

See the [engineering decision records](decisions/README.md) for rationale and the [changelog](../CHANGELOG.md) for previous revisions.

Start with [the current hardware](current/README.md). The [integrated PCB project](pcb/integrated/README.md) provides the pinned v0.7.6 base.
The [qualification register](spec/qualification.json) covers that design and the
v0.6.8 carrier. The [v0.6.8 rebuild procedure](spec/remediation-v0.6.8.md),
[hardware specification](spec/hardware.md) and [assembly guide](spec/assembly.md)
preserve the historical build reference.
