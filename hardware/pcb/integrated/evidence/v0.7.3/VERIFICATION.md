# v0.7.3 verification

Base commit faaba3c4cb8dc6feb4c3b357bd9fa373abc509da, also verified as remote main at audit start. The input tree and output bytes are recorded in ENGINEERING-RECEIPT.json. Build dependencies are recorded per west checkout in Firmware/BUILD-RECEIPT.json. Key dependencies ZMK edf5c0814fd3ea202e43aad2d68fd32e882a518c, Zephyr dacab4875df72109b96cc8977547a0dc04875bcd. Toolchain GNU Arm 13.2.Rel1, west 1.5.0, Python 3.12.13 for ZMK, KiCad 10.0.6. The PCB generator preserves legacy matrix skeleton routes and reuses the reviewed Specctra sessions without re-importing a duplicate set of legacy trunks. There is no endpoint or clearance waiver for duplicated legacy routes.

|Check|Result and evidence|
|---|---|
|Schematic and layout|KiCad ERC, DRC, project library check, connectivity and schematic parity for both hands run by package_prototype.sh. See Verification JSON reports.|
|USB and CAM|Both released pairs verified top-side over the sampled In1 plane, zero vias. Main 90 Ω target requires real coupon. cam.json and both X2 upload ZIPs include drill/slot and C11 checks.|
|Exported placement|55 machine parts, 3 fiducials, 21 hand-placed sockets and 2 through-hole fittings per hand. 132/119 via treatment sites, 48/45 intersect actual paste. CSVs and face preview SVGs in package.|
|Firmware|Eight application and one recovery image with calibrated LFRC. Two separate bench images and failed qualified profile check. Selected settings and the ELF-to-HEX binding verified by receipt tool. No application image enables recharge. No MCU programmed. Remaining build warnings include duplicate inherited unit addresses, obsolete upstream settings and RWX ELF segments. The upstream EC11 const warning persists.|
|Negative controls|Same-name simulator image plus rewritten checksums, then simulated stale built HEX as well. Expected rejections before packaging. Swap old wrong-side socket row into each machine list, then truncate via map to three positions. Both independently rejected. See release-negative.log.|
|Guard|99 bounded low-resistance cases give 36 with no numerical screen violation, 59 qualification holds and 4 limit violations. 99 unchanged vendor cases give 27 numerically clear, 40 qualification holds, 3 limit violations and 29 model failures. The 27 original hot failures remain represented alongside two added-case failures. Nominal fuse gives 36 numerically clear, 60 qualification holds and 3 limit violations. DSUB diagnostic gives 36, 59 and 4. Data, refined replay and circuit trials in this directory. The sweep's bounded model is still an ideal switch.|
|Mechanical|Regenerated both plate reliefs, case interferences for included components and battery sweep. Nominal shell and gauge STL bytes and plate outlines match prior exports. PCB substrate at finished max Z−1.32 to 0 in registered CAD, and original exported dielectric shape provided separately. See mechanical-fit.json and battery-clearance.json. Full populated and mated assembly remains held.|
|Static baseline|npm test passes including unchanged v0.6.8 legacy gates. The integrated outcome rests on the separately executed release checks.|
|Hardware and supplier results|H0 CAD/electrical screening partial. No fabricated sample, H1–H12 execution, firm AVL, CAM confirmation, pack qualification or physical measurements. See CHANGES.md for remaining prerequisites.|

## Reproduction

From the engineering worktree, use Python 3.10+ with CadQuery and Shapely for CAD and export tooling. Set KICAD_CLI to the installed KiCad 10.0.6 command. Use fresh output paths. The cut inputs are the previous shallow cover STEP, matching v0.7.2 PCB baseline and KiCad 10 model library.

```sh
python -B hardware/pcb/integrated/generate.py --output out/regenerated --sessions hardware/pcb/integrated/routing
python -B hardware/plate/integrated_plate.py out/regenerated out/plate-check
python -B hardware/case/battery_clearance.py out/battery-check --boards out/regenerated
python -B hardware/case/integrated_case.py out/regenerated "$SHALLOW_COVERS" "$KICAD_MODELS" out/case-check --battery out/battery-check --plates out/plate-check

bash firmware/build_integrated.sh "$WEST_WORKSPACE" out/firmware-normal
HOJICHA44_INTEGRATED_CONF="$BENCH_CONF" bash firmware/build_integrated.sh "$WEST_WORKSPACE" out/firmware-bench mac_left
HOJICHA44_INTEGRATED_CONF="$QUALIFIED_CONF" bash firmware/build_integrated.sh "$WEST_WORKSPACE" out/firmware-refusal mac_left
# Last command must fail at missing approved pack profile. Omit it from release inputs.

H44_PYTHON=python bash hardware/pcb/integrated/package_prototype.sh out/CAM-review out/firmware-normal
python -B tests/check_integrated_release.py out/firmware-normal out/firmware-bench out/CAM-review
npm test

python -B hardware/pcb/integrated/fault_check.py --accept --extended --fuse-ohms .8 --json out/fault-low.json
python -B hardware/pcb/integrated/fault_check.py --accept --extended --fuse-ohms .8 --vendor-fet-model "$VENDOR_MODEL" --json out/fault-vendor.json
# Both acceptance suites exit nonzero because cases remain held.
python -B hardware/pcb/integrated/refine_reversal.py out/refined-reversal.json
```

Bench and refusal fragments contain CONFIG_HOJICHA44_BENCH_CHARGING=y and CONFIG_HOJICHA44_QUALIFIED_CHARGING=y respectively. Store the former binaries separately. Vendor model hash for this run cd12c3cdded7c9d32670e65cf4c18a55fa39e99db6941fe77dd7e7071a7d700d. Analysis used ngspice 47. The 0.25 mm via map intentionally calls for full treatment and includes IPC land candidates as a conservative screen. Exact mask and paste are checked against actual Gerber flashes. Current allowances do not establish corrected USB launches, protection margins, regulator stability or simultaneous-switch thresholds.
