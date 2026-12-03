# Case and plate specification

The [plate generator](../plate/gen_plate.py) derives the switch plate from the placed PCB. The DXFs are the cut files, the SVGs are previews, and the `lands.json` files locate the gasket tabs. Use the files listed in the [v0.5.4 print manifest](../case/print/v0.5.4/MANIFEST.txt) for the first article.

## Gasket suspension

Each half has eight plate tabs, 10 mm wide by 5 mm deep with 2 mm root fillets. Top and bottom PORON pads support the tabs. The PCB hangs from the switch housings. Keep the controller-side edge clear of tabs so the component openings remain unobstructed.

| Part | Target per half |
|---|---|
| Upper case | Magnetic cover. Pad contact at z = 3.20 mm, cover top at 6.40 mm, thumb lip at 5.20 mm. Underside pockets clear the JST header, TRRS body, and power-switch housing. |
| Upper gaskets | Eight 7 × 4 mm pads, 1.50 mm free height, 1.00 mm seated (33% compression) |
| Plate | 1.20 mm, from z = 1.00 to 2.20 mm. Through-cut plate, with diodes below the PCB. |
| PCB | 1.60 mm carrier, with its top face at z = 0 |
| Lower gaskets | Eight 7 × 4 mm pads, 3.00 mm free height, 2.55 mm seated (15% compression) |
| Lower case | Tab shelf at z = −1.55 mm, floor top at −4.65 mm, slab 1.70 mm thick |

The 4.75 mm shelf-to-lip height leaves 3.55 mm for compressed foam. Include adhesive and backing in the measured pad thickness. Rogers 4701-30 at 320 kg/m³ is a sample candidate in 3.18 and 1.57 mm nominal thicknesses. Measure the supplied material and check seated height and loaded travel before using it. [Rogers data sheet](https://rogerscorp.com/-/media/project/rogerscorp/documents/elastomeric-material-solutions/poron/english/data-sheets/17-316-poron-4701-30-very-soft-global-standards-data-sheet.pdf)

Attach both pad layers to the tabs. The 7 mm axis runs across each tab, and the 4 mm axis runs along it. The pad center is 2.0 mm outward from the tab root. The tip margin is 1.0 mm and the minimum measured corner margin is 0.71 mm.

## Materials and clearances

Use MJF PA12 for the reference case or 100%-infill PETG for a qualified self-print. For PETG, use at least four perimeters, a brim on the tub, and calibrated XY dimensions. Print the tub open-face-up and the cover underside-up. Qualify the fit and retention on the sample.

The floor leaves 3.05 mm below the bare PCB. Modeled clearances are 1.18 mm under the Choc sockets, 1.25 mm under the JST pins, and 1.00 mm under the encoder leads. Trim the soldered Würth switch leads so the lead and solder project at most 3.25 mm below the PCB top. That leaves 1.40 mm at rest and 1.00 mm with 0.40 mm downward travel. Keep optional foam clear of all underside components and the full gasket travel. [Würth drawing](https://www.we-online.com/components/products/datasheet/450301014042.pdf)

Use 1.2 mm polycarbonate as the reference plate. The generator also checks web limits for POM, aluminum, FR4 and carbon fiber. Re-run the plate and case gates for a material change and qualify Choc retention on a supplier coupon. Electrically isolate conductive plates from copper and keep metal and carbon fiber clear of the antenna. Do not laser-cut carbon fiber.

## Plate openings

- **Switches.** Use 22 × 14.0 mm square cutouts per half. The 13.8 mm switch body has nominal 0.10 mm clearance per side and the 15.0 mm clips overlap the edges by 0.50 mm per side. The lower clip band is z = 0.9–1.3 mm and the switch ears sit at z = 2.20 mm. Verify a plate thickness of at most 1.25 mm and confirm that switches seat and retain on the [first-article coupon](first-article.md#1-paper-fit-test-before-ordering-the-batch).
- **Encoder.** The 16.2 × 12.4 mm window clears the modeled 14.95 × 11.70 mm terminal-block envelope at plate height. The plate generator checks at least 0.20 mm clearance per side. Measure the actual terminal blocks and check the knob against the cover at full press and the nearest cap through a full turn.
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
