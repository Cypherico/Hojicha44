# Hojicha44 v0.7.2 verification record

Both integrated halves add C11 from BAT_ON to ground alongside DS2. R1–R3 now use a 0.1%, 25 ppm/K divider with a 64.9 kΩ center resistor. No outline, controller, switch matrix, encoder, USB, RF layout, enclosure or gasket change accompanies this revision. Use the reviewed release register for stage approval.

## Electrical correction

| Evidence | v0.7.1 | v0.7.2 |
| --- | ---: | ---: |
| 0.80 Ω matched 63-case peak MOSFET VDS | 19.03 V | 12.82 V |
| 0.80 Ω expanded sweep peak VDS | — | 14.14 V |
| Minimum UV falling threshold | 2.516 V | 2.601 V |
| Static reserve above LTC4365 minimum | 16 mV | 101 mV |
| Worst UV rising recovery at BAT_ON | 2.913 V | 2.907 V |
| BOM references per half | 77 | 78 |

The 20 V, 1.5 V gate-specified DMN2056U pair is retained. A 30 V IRLML6344 lacks an on-resistance guarantee below 2.5 V gate drive. The 30 V DMN3300U is characterized at 1.5 V, with higher on-resistance, much greater maximum gate leakage and lower pulse current rating. Two worst-case gate leakages would erode the LTC4365 charge-pump budget. Adding the 50 V, 10 nF C0G capacitor near the existing TVS reduced ringing while keeping guaranteed low-voltage conduction. The model peaks at 14.16 V across C11. Its stored energy at the 16 V screen is about 1.36 µJ. The modeled input TVS absorbs up to 3.31 µJ. The FET pair sees up to 7.35 µJ on reversal and 27.24 mJ in the 42 ms guard-output-short simulation with no fuse clearing. The instantaneous 11.72 W peak occurs in a reversal case. The pulse width, actual dissipation and junction rise must be measured. Published MOSFET pulse ratings use specified gate voltage, pulse duration and duty. [ADI guard](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC4365.pdf) · [Diodes DMN2056U](https://www.diodes.com/datasheet/download/DMN2056U.pdf) · [Infineon IRLML6344](https://www.infineon.com/assets/row/public/documents/24/49/infineon-irlml6344-datasheet-en.pdf) · [Diodes DMN3300U](https://www.diodes.com/datasheet/download/DMN3300U.pdf)

The threshold analysis combines ±0.1% initial resistance, ±25 ppm/K over 45 K, ±0.05% solder-heat shift, ±0.1% allocated endurance drift and the guard's published comparator and leakage limits. The KOA RN73H datasheet covers 715 kΩ at the selected tolerance and TCR and specifies 0.1% shift after its 3,000-hour standard-mode endurance test. A separate ±0.5% drift sensitivity still gives 84 mV UV reserve. [KOA RN73H](https://www.koaspeer.com/pdfs/RN73H.pdf)

Dynamic delay at low input remains unqualified. The 2–12 µs behavioral cases screen abrupt steps. The published 2 µs turn-off point is under specified overdrive at 12 V. Validate trip and recovery while loaded and capture the actual gate waveforms and F1 opening across the temperature range. The static OV rising band is 4.291–4.509 V. The default firmware leaves charging disabled.

| ngspice suite at −20, 25 and +60 °C | Converged | Preserved hold |
| --- | --- | --- |
| Bounded MOSFETs, nominal fuse | 90/90 | 54 physical cases |
| Bounded MOSFETs, 0.80 Ω cold fuse | 90/90 | 54 physical cases |
| Unchanged Diodes subcircuit, 0.80 Ω | 63/90 | 27 hot model aborts and 36 physical cases among completed runs |
| DSUB temperature diagnostic, 0.80 Ω | 90/90 | 54 physical cases in diagnostic output |
| Historical unchanged vendor nominal-fuse suite | 44/63 | 19 hot model aborts preserved under v0.7.1 |

The extended cases use source resistance down to 50 mΩ, lead inductance up to 500 nH, C11 ±6% including temperature and estimated 2–15 nH local loop inductance. The diagnostic changes DSUB's nominal model temperature. It diagnoses a temperature extrapolation problem and has no acceptance role. The bounded runs exit with physical holds. The unchanged vendor run also exits for aborted cases. The fuse remains represented by cold resistance. Clearing, switch survivability, pack protection, SOA and clamping require a current-limited first-article fixture. [Unchanged manufacturer model](https://www.diodes.com/spice/download/1795/DMN2056U.spice.txt)

## Independent interface checks

- **Logic rail.** The PMIC uses its 100 kΩ VSET1 strap for 2.2 V, with VSET2 grounded, and the radio's VDD and VDDH tied to the rail. ±5% static tolerance gives 2.09–2.31 V, inside the Raytac operating range. Even allocating the full typical 50 mV ripple as a downward excursion gives 2.04 V for the 2.0 V switch interface. The typical ripple point leaves startup and load-step performance to measurement. Both 68 kΩ encoder pulls draw 32.4 µA each when closed. At a 1 µA input leakage corner the external pull loses 68 mV with margin to a 0.7 × VDD high threshold. Check dry-contact sensitivity and bounce in the actual encoder and switch samples. [Nordic BUCK](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/core_components/buck/doc/frontpage.html) · [Raytac integration drawing](https://www.tme.eu/Document/ca89adf7c649a664a86d3b9f353f04d5/MDBT50Q-1MV2-INS.pdf) · [Kailh socket](https://www.kailhswitch.com/uploads/15927/files/CPG135001S30.pdf?rnd=925)
- **USB, reset and SWD.** The PMIC provides both Type-C Rd functions. DS3 shunts CC1/CC2 ESD to local ground, and the USBLC6 protects D+/D−. The 5.5 V DS3 stand-off is an ESD feature. A host should be a compliant 5 V Type-C source. VBUSOUT goes to the radio's dedicated USB supply input. Default charging resets disabled, and application initialization clears the enable register and reads it back. On USB suspend, firmware keeps VBUS available to VSYS and disables charging. The left central exposes USB HID and both halves can run from USB with no battery. TP1–5 expose SWD, with TP4 as reference only. USB-only power, suspend current and recovery still require first articles. [Nordic VBUS](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/vbusin.html) · [Nordic charger](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/charger.html) · [TI CC clamp](https://www.ti.com/lit/ds/symlink/tpd2e2u06.pdf)
- **Routing and RF.** Both USB pairs stay on F.Cu over uninterrupted In1.Cu ground, with approximately 0.64 mm breakout-inclusive skew. The 0.17 mm long coupled segments yield an unmasked 88.2–88.7 Ω screen. Require the 90 Ω production coupon and masked shop field solve. The Raytac exclusion covers 46.5 mm² through all copper layers, with nearest projected battery and magnet distances 44.47 and 10.27 mm. The 7.45 mm inboard antenna position still needs installed RF appraisal and BLE testing. PMIC switch-node waveforms and emissions remain first-article checks.
- **Isolation.** The positive pack connection opens ahead of C11, the divider and the guard. USB may still power the downstream PMIC, and the two thermistor leads are electrically separate from the cell at the pack. A 1 GΩ switch approximation gives 3.8 nA board-only at the simulated voltage. Off-state leakage, pack self-discharge and exposed-connector contamination require different measurements. Leave live-cell charge disabled pending those checks and the approved pack.
- **Assembly.** Both revision-matched BOMs contain 76 SMT components and two hand-fit parts, plus separate fiducials and bare probe lands. The KiCad DRC reports zero footprint discrepancies. Review the new C11 paste and GND via, PMIC via fill/cap, connector and fine-pitch assembly in the actual exported CAM. The C11 ground via is separate from the three filled/capped QFN vias per half.

## Mechanical evidence

The 1.65 mm hump, 1.70 mm floor, 14.40 mm maximum shell and 0.40 mm maximum gasket travel are unchanged. Both regenerated shell and gauge STL sets matched the v0.7.1 files byte-for-byte. C11 has zero modeled interference with either plate or shell. At full travel the 4.58 mm available height already accounts for the PCB and gasket movement. Subtract 0.25 mm insulation total, 0.20 mm adhesive, 0.25 mm vertical tolerance and 0.30 mm provisional lifetime expansion once. The 0.55 mm design criterion keeps 0.35 mm residual air and a further 0.20 mm design reserve. The reserve preserves a positive separation if the model and first article differ. It has no assumed statistical or supplier basis.

| Finished pack thickness | Air clearance each half |
| --- | --- |
| 3.00 mm | 0.58 mm |
| 3.10 mm | 0.48 mm |
| 3.20 mm | 0.38 mm |
| 3.30 mm | 0.28 mm |
| 3.40 mm | 0.18 mm |

The entire 0.20 mm gain vs the old 3.20 mm case comes from the pack assumption. The maximum allowed envelope is 48.00 × 22.50 × 3.03 mm. The gauge is 4.03 mm thick with the allowances built in. Target at most 2.80 mm finished for procurement margin.

## Reproduction and results

Run the following from repository root. Set `KICAD_CLI` to the KiCad 10.0.6 executable and use the pinned west workspace and compiler described in the firmware README. Supply the unchanged DMN2056U file as `$dmn2056_model`.

```sh
python3 hardware/pcb/integrated/generate.py
python3 hardware/pcb/integrated/guard_limits.py
python3 hardware/pcb/integrated/fault_check.py --extended --accept
python3 hardware/pcb/integrated/fault_check.py --extended --accept --fuse-ohms 0.8
python3 hardware/pcb/integrated/fault_check.py --extended --accept --fuse-ohms 0.8 --vendor-fet-model "$dmn2056_model"
python3 hardware/pcb/integrated/fault_check.py --extended --fuse-ohms 0.8 --vendor-fet-model "$dmn2056_model" --vendor-dsub-diagnostic
hardware/case/.venv/bin/python hardware/case/battery_clearance.py out/pre-fab-final/battery --boards hardware/pcb/integrated/kicad
hardware/case/.venv/bin/python hardware/case/integrated_case.py hardware/pcb/integrated/kicad out/p0-case "$kicad_models" out/pre-fab-final/case --battery out/pre-fab-final/battery --plates hardware/plate/integrated
hardware/case/.venv/bin/python hardware/pcb/integrated/verify_packaging.py hardware/pcb/integrated/kicad out/pre-fab-final/battery/clearance.json
firmware/build_integrated.sh "$west_workspace" out/pre-fab-final/fw-release
HOJICHA44_INTEGRATED_CONF="$PWD/firmware/profiles/simulator.conf" firmware/build_integrated.sh "$west_workspace" out/pre-fab-final/fw-simulator mac_left
npm test
python3 hardware/release_candidate.py --static
hardware/pcb/integrated/package_prototype.sh out/pre-fab-final/Hojicha44-v0.7.2-engineering out/pre-fab-final/fw-release
```

Both KiCad ERC and full-severity DRC reports have zero findings, unrouted connections and schematic parity differences. The independent check reconciles every schematic pad/net and all 15 radio GPIO assignments per half against compiled devicetree. Eight default applications and the settings-reset image built, and two bench-only simulator images built separately. A deliberate qualified-pack compilation attempt failed on the missing approved header. Arm linker output retained the upstream RWX segment warning. KiCad emitted only a host Fontconfig cache notice. The npm suite and historical static release regression passed. The package generator reruns ERC, DRC, schematic parity, USB and CAM checks on the exported release tree. Read the qualified production decisions in the included `qualification.json`.

Removing a QFN via from copied Excellon data or a C11 aperture from copied paste Gerbers caused the CAM validator to fail for each half. Both exported PCB STEP files were present and terminated correctly after KiCad’s macOS metadata notice.
