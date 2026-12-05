# Vendored stock footprints

Byte-identical stock footprint definitions from KiCad 10.0.6
`SharedSupport/footprints`. The generators use these copies when KiCad's
installed libraries are unavailable. Rotary_Encoder retains the baseline
circular-hole geometry for historical reference.

Why: `check_board`'s notch-copper gate reconstructs the builder's
placement/pad model, which reads footprint geometry via `fp_source`. CI
has no KiCad install (and the macOS path is machine-specific), so the
stock sources ship in-repo. `fp_source` prefers these copies and falls
back to the local install.

Not referenced by any KiCad project config (`fp-lib-table` untouched) —
KiCad resolves libraries from its own environment during build/DRC, so
these files change nothing about what KiCad sees; they are a
construction-input convenience for the Python pipeline only.
