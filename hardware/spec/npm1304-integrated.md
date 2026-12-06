# Hojicha44 integrated Raytac and nPM1304 schematic

Open the [left](../pcb/schematics/npm1304-integrated/Hojicha44-Left-Integrated.kicad_sch),
[right](../pcb/schematics/npm1304-integrated/Hojicha44-Right-Integrated.kicad_sch)
and [LP272247 adapter](../pcb/schematics/npm1304-integrated/Hojicha44-LP272247-Pack-Harness.kicad_sch)
projects in KiCad. The [generator](../pcb/generators/gen_npm1304_integrated.py) is
the source for these sheets. This is an engineering revision under the existing
[fabrication and live-battery holds](qualification.json).

## Power, USB and pack

- U101 is the chip-antenna Raytac MDBT50Q-1MV2. Pins 28 and 30 take the same 2.2 V
  rail in normal-voltage mode and pin 31 (DCCH) is open. All five ground pads are
  grounded. XL1/XL2 use an Epson FC-135 7 pF crystal and two 10 pF capacitors.
  Budget about 2 pF effective stray capacitance and check oscillator startup
  across voltage and temperature. Follow Raytac's board-edge and antenna
  clearances when laying out both halves. [Raytac approval sheet, §2.5 and §8.3](https://www.tme.eu/Document/ca89adf7c649a664a86d3b9f353f04d5/MDBT50Q-1MV2-INS.pdf)
- U102 is nPM1304-QEAA-R in QFN32 with an exposed AVSS pad. BUCK1 starts at
  2.2 V with 100 kΩ on VSET1. The regulator's ±5% DC range is 2.09–2.31 V
  before ripple, above the nRF52840's 1.75 V POR minimum. PVDD takes VSYS,
  and the 2.2 µH Samsung CIGT201610EH2R2MNE and local 10 µF input/output
  capacitors follow the QFN single-buck reference. Keep PVSS1 and the buck
  capacitor returns local to NT101. BUCK2 is strapped off. VDDIO uses BUCK1.
  Check effective capacitor values under DC bias and layout parasitics.
  [Nordic QFN reference](https://nsscprodmedia.blob.core.windows.net/prod/software-and-other-downloads/reference-layouts/npm1304/npm1304-qeaa-reference-layout-1_0.zip)
  · [Buck regulator specification](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/core_components/buck/doc/frontpage.html)
- Both USB-C ports are 5 V USB 2.0 device ports. CC1/CC2 go directly to the
  PMIC's internal Rd. The mirrored data contacts join, pass low-capacitance ESD
  protection and reach Raytac pins 34/35 through 27 Ω on each line. VBUSOUT
  supplies only Raytac pin 32. C105 is 1 µF per Nordic's PMIC guidance and
  differs from Raytac's 10 µF direct-VBUS example. Nordic specifies 7.5 Ω
  typical for its VBUSOUT switch, and the nRF52840 specifies 6 Ω maximum
  source resistance including cable for a general VBUS supply. The sheets
  follow the specific nPM1304 application connection. USB source margin
  remains open. Verify enumeration through a representative worst cable and
  port, 4.35–5.5 V at U101.32 in operation, USB attach in both orientations,
  hot-plug and suspend. [Nordic PMIC application](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/application/frontpage.html)
  · [VBUSOUT capacitor](https://docs.nordicsemi.com/r/bundle/nwp_050/page/wp/nwp_050/vbusout_capacitor.html)
  · [nRF52840 USB power limits](https://docs.nordicsemi.com/r/bundle/ps_nrf52840/page/power.html)
- Use only the protected LiPol LP272247, 260 mAh. Its two factory leads enter
  J201. Verify the connector and polarity against the ordered pack drawing
  and measure the mating harness before connecting. J202/J102 are keyed JST
  SH 1.0 mm, pins 1–5 respectively PACK+, TEMP_A, PILOT, TEMP_B and PACK−.
  On the adapter R1 taps PACK− after the PCM through 100 kΩ. TH201 must be
  held thermally against the pouch with insulated leads and strain relief.
  Its return stays separate from PACK− to the controller. Murata
  NCP15XH103F03RC is 10 kΩ ±1%, B25/50 3380 K ±1%, matching the PMIC's
  supported curve. [LP272247 sheet](https://www.lipobatteries.net/wp-content/uploads/2022/02/LP272247_3.7V_260mAh.pdf)
  · [Murata thermistor](https://www.murata.com/products/productdata/8828036513822/SPEC-NCP15.pdf)
- The [provisional protection](npm1304-reverse-protection.md) keeps its parts
  and nets. Its output reaches U102.19, with Nordic's specified 2.2 µF at VBAT.
  SW101 is a gold-contact C&K 1201M2S3CBE2. ON closes pins 1–2 to connect
  PILOT and leaves the gate shunt open. OFF opens PILOT and closes pins 5–6
  to clamp Q2/Q3 gate-to-source, isolating the battery electronically. USB
  can still power the half. Opening only PILOT left the load supplied during
  the simulated OFF interval from an already conducting state. Switching
  pack positive and PILOT separately also exposed a simulated
  −0.323 V VBAT transient when PILOT led by 5 ms with reverse battery and USB
  present. The gate shunt avoids that contact sequence and provides prompt
  cutoff. Keep its traces short and local. Physical mounting of SW101 and
  verification of the OFF switch action remain open. [C&K contact assignments](https://www.ckswitches.com/media/1429/1000.pdf)

## Controller interfaces

| Function | nRF52840 pins |
| --- | --- |
| Matrix rows 0–3 | P0.22, P0.24, P1.00, P0.11 |
| Matrix columns 0–5 | P1.04, P1.06, P0.17, P0.20, P1.11, P1.13 |
| Elma E33-VT6C2-M45T A / B / push | P1.15 / P0.02 / P0.13 |
| PMIC TWI SCL / SDA and IRQ | P0.19 / P0.16 and P0.21 (from PMIC GPIO1) |
| Reset | P0.18, with external pull-up and SW102 |
| Service UART TX / RX | P0.06 / P0.08 |
| Native USB | Module 34 D−, 35 D+, 32 USB supply |

Each half retains its 21 Choc switches and COL2ROW scan. BAS70H,115 is
oriented anode toward the switch and cathode toward the row. Its published
25 °C forward drop is at most 410 mV at 1 mA under the datasheet test
conditions. At 2.2 V the nRF low-input limit is 0.66 V nominal. Check scan
margin across temperature, leakage with multiple held keys, and encoder
edges and contact loading with firmware pulls.
[Nexperia diode specification](https://assets.nexperia.com/documents/data-sheet/BAS70H.pdf)
· [Elma E33 datasheet](https://www.farnell.com/datasheets/3680775.pdf)

J103 is a TC2030 SWD interface with target-voltage reference, nRESET,
SWCLK, SWDIO and GND. Configure the nRF reset pin during bring-up and use
a debugger that senses 2.2 V target I/O. SW103 is the separate SHPHLD
wake/reset input. The TRRS retains the left/right TX/RX crossover with
ground on sleeve and ring 2 open. Follow the existing unpowered service
connection sequence. BLE remains the split link, and both controllers have
native USB hardware for left USB HID and right-side programming.

## Firmware handoff and qualification

- PMIC TWI address is 0x6B. Configure GPIO1 as a push-pull interrupt output.
  Keep charging disabled until the host configures
  the 10 kΩ thermistor, automated monitoring, charge settings and faults.
  Start with 4.10 V and 46 mA nominal. Set a guarded initial 5–40 °C charge
  window within the pack's 0–45 °C limit. Verify actual cutoffs and check
  open/short sensor inhibition. The nPM1304's default 60 °C hot threshold
  is unsuitable for this pack. The protection's envelope supports at most
  75 mA nominal charge. Keep within the applicable USB current budget
  including the PHY, system and charger, and configure suspend behavior.
  [Nordic charger](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/charger.html)
  · [Nordic TWI](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/core_components/ctrl_reg/doc/frontpage.html)
- Battery-powered verification must cover cold start, radio load transients
  and USB removal. The protector reached 2.675 V at its output in the
  previous 2.75 V / 100 mA adverse corner, before the PMIC's own voltage drop.
  The default 2.7 V VSYS power-fail threshold can cause a reset near empty.
  Establish the usable cutoff with the pack simulator and the actual board
  before choosing a run-time threshold. Keep the nPM1304 battery VSYS load
  within 100 mA and observe the pack's 2.75 V minimum.
  [Nordic power-fail comparator](https://docs.nordicsemi.com/r/bundle/ps_npm1304/page/chapters/core_components/plw/doc/frontpage.html)
- Bench work still needs switch contact bounce, leakage and battery/USB
  handover checks, NTC mounting validation, charger and RF tests. The
  first-article and live-battery holds continue to apply.

## Reproducible digital checks

```sh
python3 hardware/pcb/generators/gen_npm1304_integrated.py --verify
python3 tests/npm1304_integrated_switch.py
```

The KiCad export matches 279 connected pins and 75 nets on each controller,
and 11 connected pins and five nets on the adapter. All three pass ERC
with zero errors and warnings. The standalone protector's 55 cases passed,
including six with the vendor MOSFET model. The integration fixture uses the
same standalone circuit and the existing behavioral VBAT source/load
model. Eight switch cases exercise both contact orders (±5 ms), normal
discharge, charging with USB prebiased and reverse battery with and without
USB. They check the VBAT envelope, between-edge current and settled
isolation. Forward charge settled at about 46 mA, battery-only OFF draw at
3.25 µA and reverse steady current below 1.6 µA in these nominal models.
