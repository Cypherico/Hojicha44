# Hojicha44 hardware

| Directory | Contents |
| --- | --- |
| [Layout](layout/) | Ergogen configuration and the points and outline consumed by the hardware generators |
| [PCB](pcb/) | KiCad projects, board generators, fabrication releases, and manufacturing notes |
| [Plate](plate/) | Polycarbonate plate generator, cut files, and gasket land geometry |
| [Case](case/) | CadQuery enclosure, STEP exports, and print records |
| [Specifications](spec/) | Electronics, key layout, mechanical stack, BOM, and first-article checks |

See the [engineering decision records](decisions/README.md) for rationale and the [changelog](../CHANGELOG.md) for previous revisions.

For the v0.6.1 engineering candidate, use the [fabrication notes](pcb/MANUFACTURING.md) and [first-article checklist](spec/first-article.md).

## Package the engineering candidate

Use a fresh case build, the verified render cache installed at
`media/renders/output/assets/`, a complete render gallery, and the build
directory produced by the [firmware recipe](../firmware/README.md). Run the
candidate gate from the repository root with the render Python environment.

```sh
hardware/case/.venv/bin/python hardware/release_candidate.py \
  --case-build out/case-dev \
  --firmware out/firmware-candidate/firmware \
  --firmware-build-log out/firmware-candidate-build.log \
  --output ../Hojicha44-v0.6.1-engineering-candidate.zip
```

The ZIP contains the fabrication, firmware and render artifacts and a
unified hash manifest. See the [verification report](spec/verification-v0.6.1.md)
before commissioning the first article.
