# Single-station magnetic retention coupon

Use these three STEP files to compare the existing magnet pair with a thicker
cover magnet before cutting cases. The coupon reproduces the pocket diameter,
depth and local cover thickness. Its tub block provides a clamp surface.
It represents one station and cannot establish whole-cover peel or stiffness.

## Fabrication and equipment

- Make one tub and one of each cover block in the intended case material and
  process. Each block measures 36 × 16 mm. Generate the files with
  `python3 hardware/case/gen_magnet_coupon.py` in the pinned CAD environment.
- Buy axially magnetized N52 discs of Ø4 × 2 mm, Ø4 × 0.5 mm and Ø4 × 1 mm
  from one supplier. Record the supplier, part identifiers, grade, coating
  and lot. Use the intended enclosure adhesive and cure schedule.
- Use a nonmagnetic clamping fixture, force gauge, depth gauge, feeler gauges
  or insulating shims, and a means to keep pull perpendicular to the faces.
- Measure pocket and magnet dimensions. Set the exposed faces at the coupon
  lip plane and record the actual recess or protrusion after curing. Confirm
  attraction before bonding.

## Measurement and decision

Clamp the tub. Hold the cover in a symmetric yoke gripping both ends without
pressing the mating faces together. Pull along the common magnet axis at one
recorded speed. Record three peak forces at each additional shim gap of
0, 0.10, 0.20 and 0.40 mm. Record the actual total face separation, including
both recesses. Repeat after the service cycle count defined for the first
article or record a different count as preliminary. Inspect for adhesive
failure, disc motion or pocket damage. An off-axis pull at a recorded lever
arm can compare arrangements, with whole-cover corner testing performed
separately.

Screen each design using the lowest measured force at its worst expected gap.
The earlier equal-load screening value of 2.82 N per pair assumes a 14.7 N
loaded pull and 7.84 N restoring force. Recalculate that screening value from
measured gasket loads before choosing an arrangement. Reject the stack if the
worst gap fails the revised screen or the coupon suffers damage. Validate
straight pull, off-centre load, whole-cover peel and service effort on the
assembled case before changing the production geometry.

| Case material and lot | Disc pair and lot | Adhesive and cure | Pocket depth and face setback | Shim gap | Pull axis and speed | Peaks 1/2/3 | Cycles | Damage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | | |
