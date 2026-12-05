# Case and plate specification

The v0.6.5 tub has a keyed inward-exit battery well under the carrier.
The clear pouch envelope is 35 × 23 × 6.10 mm with an 8 mm wire passage.
The well floor sits 10.50 mm below the top of the PCB. The surrounding tub
floor still sets lead clearance. Fit 5.85 mm or taller feet to the outer
floor as a support plane. See the [battery assembly](first-article.md#battery-and-temperature-harness).

The well floor is 1.70 mm thick. With the exterior fixed, a 0.30 mm
deeper internal recess would leave a 1.40 mm nominal floor and increase
the modeled moving-joint clearance from 0.35 to 0.65 mm. For an
unchanged flat span and material, bending stiffness scales with
thickness cubed, so the thinner floor would retain about 56% of the
existing nominal stiffness. This is a screening calculation. Keep the
recorded floor geometry until a revised floor can be verified for
deflection and minimum as-built thickness, or the overhead intrusion
can be moved out of the battery footprint. See the
[246502 and 246497 fit results](battery-fit-246502-246497.md) for wider packs.

The [plate generator](../plate/gen_plate.py) derives the switch plate from the placed PCB. The DXFs are the cut files, the SVGs are previews, and the `lands.json` files locate the gasket tabs. Use fabrication files from the same revision for the first article.

## Gasket suspension

Each half has eight plate tabs, 10 mm wide by 5 mm deep with 2 mm root fillets. Top and bottom PORON pads support the tabs. The PCB hangs from the switch housings. Keep the controller-side edge clear of tabs so the component openings remain unobstructed.

| Part | Target per half |
|---|---|
| Upper case | Magnetic cover. Pad contact at z = 3.20 mm, cover top at 6.40 mm, thumb lip at 5.20 mm. Underside pockets clear the JST header, TRRS body, and power-switch housing. |
| Upper gaskets | Eight 7 × 4 mm pads, 1.50 mm free height, 1.00 mm seated (33% compression) |
| Plate | 1.20 mm, from z = 1.00 to 2.20 mm. Through-cut plate, with diodes below the PCB. |
| PCB | 1.20 mm nominal carrier, 1.32 mm maximum, with its top face at z = 0 |
| Lower gaskets | Eight 7 × 4 mm pads, 3.00 mm free height, 2.55 mm seated (15% compression) |
| Lower case | Tab shelf at z = −1.55 mm, floor top at −4.65 mm, slab 1.70 mm thick |

The 4.75 mm shelf-to-lip height leaves 3.55 mm for compressed foam. Include adhesive and backing in the measured pad thickness. Rogers 4701-30 at 320 kg/m³ is a sample candidate in 3.18 and 1.57 mm nominal thicknesses. Measure the supplied material and check seated height and loaded travel before using it. [Rogers data sheet](https://rogerscorp.com/-/media/project/rogerscorp/documents/elastomeric-material-solutions/poron/english/data-sheets/17-316-poron-4701-30-very-soft-global-standards-data-sheet.pdf)

Attach both pad layers to the tabs. The 7 mm axis runs across each tab, and the 4 mm axis runs along it. The pad center is 2.0 mm outward from the tab root. The tip margin is 1.0 mm and the minimum measured corner margin is 0.71 mm.

## Materials and clearances

Use MJF PA12 for the reference case or 100%-infill PETG for a qualified self-print. For PETG, use at least four perimeters, a brim on the tub, and calibrated XY dimensions. Print the tub open-face-up and the cover underside-up. Qualify the fit and retention on the sample.

The floor leaves 3.45 mm below the nominal carrier and 3.33 mm below the maximum-thickness carrier at rest. Subtract 0.40 mm for downward assembly travel. For the 3.70 mm encoder lead gauge measured from the PCB top, the flat-floor clearance is 0.95 mm at rest and 0.55 mm at maximum travel. Trim the soldered Würth switch leads so the lead and solder project at most 3.25 mm below the PCB top. That leaves 1.40 mm at rest and 1.00 mm with 0.40 mm downward travel. Keep optional foam clear of all underside components and the full gasket travel. [Würth drawing](https://www.we-online.com/components/products/datasheet/450301014042.pdf)

Use 1.2 mm polycarbonate as the reference plate. The generator also checks web limits for POM, aluminum, FR4 and carbon fiber. Re-run the plate and case gates for a material change and qualify Choc retention on a supplier coupon. Electrically isolate conductive plates from copper and keep metal and carbon fiber clear of the antenna. Do not laser-cut carbon fiber.

## Plate openings

- **Switches.** Use 21 × 14.0 mm square cutouts per half. The 13.8 mm switch body has nominal 0.10 mm clearance per side and the 15.0 mm clips overlap the edges by 0.50 mm per side. The lower clip band is z = 0.9–1.3 mm and the switch ears sit at z = 2.20 mm. Verify a plate thickness of at most 1.25 mm and confirm that switches seat and retain on the [first-article coupon](first-article.md#1-paper-fit-test-before-ordering-the-batch).
- **Encoder.** The 16.2 × 14.0 mm window, shifted 0.75 mm toward the signal pin row, clears the Elma E33 mounting clips and bent contacts at plate height. The plate generator checks at least 0.20 mm clearance per side. Measure the actual terminal blocks and check the knob against the cover at full press and the nearest cap through a full turn.
- **Component windows.** Provide clearance for the power-switch strip and the controller, cell, USB, and JST region. If the debug jack is fitted, its opening and channel must clear the plug to the split-gap edge.

## Ports and antenna

The case generator extends each bore until its outer face clears the skin. Keep at least 3 mm between the bore envelope and the tab pockets. The bore probes check that the openings remain clear and the floor remains solid below them.

| Port | Current geometry and fit check |
|---|---|
| USB-C | 14.0 mm lined passage, 1.2 mm lower fillets, sill at z = 1.25 mm. Check the full 12.35 × 6.50 mm plug envelope across the socket stack and gasket travel. |
| TRRS | Ø9.50 mm tub boot envelope and Ø6.0 mm roofed cover bore. Check both plug ends, shaft reach, and the relief in the PCB behind the jack face. |
| Power switch | 5.0 mm actuator slot, with 0.8 mm lower fillets. Verify full switch travel with the cover seated. |

Keep case material at least 3 mm from the antenna keepout and preserve the 5 mm copper keepout. Verify BLE range in the assembled case.

## Magnetic retention

Use eight paired stations per half. Calculate the left stations once and check their reflected right positions against the right case geometry. The model requires at least 1.6 mm magnet-pocket web, 5.15 mm to port and tab-pocket rectangles, 10.1 mm to the antenna center, and 14 mm between stations.

Use Ø4.3 × 2.2 mm tub pockets for Ø4 × 2 mm discs and Ø4.3 × 0.7 mm cover pockets for Ø4 × 0.5 mm discs. Seat both faces flush with 0.2 mm nominal adhesive depth. Dry-check polarity before gluing. Verify pad contact, free key travel, and at least 14.7 N straight pull on each assembled half.

See the [engineering decisions](../decisions/README.md) for the rationale and [case CAD guide](../case/README.md) for the verification commands.

## v0.6.1 tolerance and retention review

With ideal 1.50/3.00 mm pads and no adhesive correction, ±0.40 mm suspension
travel spans 6.7–60% compression on the upper pads and 1.7–28.3% on the
lower pads. The candidate 1.57/3.18 mm stock would start at 36.3% and
19.8% before adhesive. The Rogers catalogue gives force at 25% deflection,
so it cannot establish force or compression set at the upper extreme. Pad
thickness, adhesive on each face, pocket depth and plate thickness enter the
fit calculation. Measure force versus displacement with the actual stack
before accepting this travel range. [Rogers 4701-30](https://www.rogerscorp.com/elastomeric-material-solutions/poron-industrial-polyurethanes/poron-4701-30)

A 14.7 N loaded straight-pull target needs more than 1.84 N per magnet pair
if the eight pairs share the load uniformly. The gasket restoring force adds
to that requirement. The 0.20 mm pocket depth allowance behind each magnet
permits adhesive while targeting flush faces. Measure face recession and
pocket depth, record polarity and use the loaded straight-pull and corner
peel procedure in the first-article checklist. The drawings provide no
measured magnet force against the specified 0.5 mm mating discs.

As a scale check, 35 kPa across eight 7 × 4 mm pads represents 7.84 N
of gasket force. If that force reaches the cover, a 14.7 N loaded pull
requires about 22.5 N from the magnet array, or 2.82 N per pair under
uniform loading. This example uses the manufacturer's 25% reference
stress for one grade and thickness. The actual preload and attraction at
the measured magnet gap still need to be measured together.

For the switch hole coupon, compute the minimum side clearance from
half the difference between the smallest measured opening and the
largest measured housing. A nominal 14.00 mm opening at −0.10 mm
cutting error provides 0.05 mm per side against a nominal 13.80 mm
housing, before housing variation and corner radius. A nominal 1.20 mm
plate has only 0.05 mm above nominal before the 1.25 mm clip limit.
Measure the finished stock rather than assigning this margin to the
supplier without data.
