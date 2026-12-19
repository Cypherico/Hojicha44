# v0.7.6 independent follow-up

Engineering package 5be35e0, hardware and firmware source unchanged. The independent checker verifies the original archive checksum, its exact Git source inventories, charging-disabled image inventory, both handed CAM packages and the committed mechanical exports. Verification updates are recorded outside the issued archive.

## Protection and procurement

The unmodified [Diodes model](https://www.diodes.com/spice/download/1795/DMN2056U.spice.txt) was downloaded again. After normalizing line endings and trailing spaces, its DMN2056U subcircuit matches the earlier input. The file checksum differs because of the supplier's header and formatting. The replay still converged for 68 of 99 cases. Two cold reverse cases failed at turn-off and 29 hot cases aborted. The model's body diode uses 25 V breakdown, above the [20 V device rating](https://www.diodes.com/datasheet/download/DMN2056U.pdf). The model cannot establish survival beyond the rated device limit. The nominal 1.10 Ω fuse case in the bounded deck had zero screen violations, 36 clear screens and 63 holds. Those holds partition into 42 pack reverse-pulse cases, six contact reconnection cases, three inrush cases and 12 fault cases requiring fuse and guard SOA validation.

An independent closed-fuse sensitivity allows up to 2.03 A and 6.05 W at R12 for a low-resistance fault upstream of R11. A downstream low-resistance fault can put 2.02 W into R11. A 10 Ω fault upstream of R11 can dissipate 1.22 W locally at only 0.349 A. This is below the lowest specified overload opening test at 0.40 A, so the fuse cannot be credited with clearing that case. The published 0.2 s maximum applies at the 300% test point and 25 °C. Use the actual resistor pulse-duration and board thermal conditions instead of extrapolating I²t or a steady-state 1 W rating. Obtain controlled first-article current, VGS/VDS, VBAT and temperature waveforms and agree an independently reviewed disposition for sustained resistive faults before approving battery use. [Littelfuse characteristics](https://www.littelfuse.com/assetdocs/fuse-466-datasheet?assetguid=dbe9bcd7-6072-4adf-bf5b-d33e52a6b90f) · [Vishay pulse curves](https://www.vishay.com/docs/20043/crcwhpe3.pdf)

| Pack | Procurement disposition |
| --- | --- |
| LP252038, 150 mAh | First shallow sourcing enquiry. The 38 × 20 × 2.5 mm catalogue entry gives 0.53 mm between nominal pouch thickness and the 3.03 mm finished ceiling. Require a signed maximum finished drawing with PCM, NTC and exit, and lifetime growth for the exact build. [LiPol catalogue](https://www.lipobatteries.net/ultra-thin-battery-lipo-batteries/) |
| LP272247, 260 mAh | The recorded standard drawing reaches 3.00 mm with 50 mm leads, leaving 0.03 mm before the shallow finished-pack ceiling. A different NTC or harness must be designed and documented by the supplier. [Supplier drawing](https://www.lipobatteries.net/wp-content/uploads/2022/02/LP272247_3.7V_260mAh.pdf) |
| LP302040, 200 mAh | Protected stock listing specifies 3.20 mm, 50 mm leads and no thermistor. This exceeds the shallow ceiling by 0.17 mm and leaves only 0.13 mm below the deeper ceiling. Confirm custom NTC integration, finished dimensions, connector, wire routing and expansion before selecting the deeper shell. [Supplier listing](https://www.lipobattery.us/product/lp302040-3-7v-200mah-0-74wh/) |

The [existing enquiry](../../../../spec/integrated-battery-enquiry.md) specifies the pack drawing, connector, polarity, pulse ratings, charge limits and physical samples. No catalogue part establishes all of those conditions. Retain both inert geometries and all release holds.

```sh
python -B hardware/pcb/integrated/check_released_candidate.py
python -OOB tests/released_candidate_checks.py
python -B hardware/pcb/integrated/fault_check.py --extended --fuse-ohms 1.10 --json bounded-nominal.json
python -B hardware/pcb/integrated/fault_check.py --extended --fuse-ohms .8 --vendor-fet-model DMN2056U.spice.txt --json vendor-replay.json
python -B hardware/pcb/integrated/guard_limits.py
```
