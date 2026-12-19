# Hojicha44 v0.7.6 engineering prototype

Read the qualification register packaged under Verification before ordering, assembling or energizing hardware. This candidate is cleared for technical CAM review. Ordering, power and all battery tests are on hold.

## Bare PCB

Use one fabrication set per half. Plot origin is KiCad absolute coordinates on both boards. The X2 Gerbers include four copper layers, optical fiducials, both mask and silk layers, both stencil layers, and the outline. Use the separate PTH and NPTH drill files. Use the routed slots and outline as supplied. Request JLCPCB 1.20 mm four-layer JLC3313, 1 oz outer, 0.5 oz inner, ENIG and green mask. Require finished thickness ≤1.32 mm. Request the production stack with etched trace width, dielectric thickness, mask and copper tolerances, and an F.Cu/In1 coupon for the 90 Ω USB target. Obtain a CAM confirmation before approving any change to outline, RF keepouts, copper or holes. [Published stackup](https://cart.jlcpcb.com/client/template/placeOrder/impedance.html) · [Fabrication limits](https://jlcpcb.com/features/4-layer-pcb)

## PCBA

The left and right assemblies use the same proposed components and separate placement files. Use the exact MPNs and verify distributor inventory when quoting. There are zero component DNPs for this bench assembly. No pack, cell or printed parts are fitted. FID1–3 are vision targets. TP1–8 and MT1–2 are unpopulated lands or mechanical features. Fit the encoder and slide switch in separate through-hole operations. The 21 hotswap sockets per half are bottom-side manual SMT operations, listed in each manual-sockets.csv and illustrated on the bottom placement review. Keep them out of the machine CSV. Compare an actual socket to both stencil apertures and the indexed bosses before placing it. Obtain assembler sign-off on fixture, support, reflow and first print. Approve a dedicated nozzle center, shape and rotation in the assembler's own CAM before transferring any socket to machine placement. Retain the USB receptacle’s mechanical solder anchors. Inspect those joints, the JST polarity, Q2 and socket land caps, plus the bottom C2, C13 and R12 identity, solder and height before programming.

Use separate laser-cut top and bottom stencils and the F.Paste/B.Paste outputs. Start the assembler review at 0.10–0.125 mm. Inspect QFN stencil release and the four EP apertures. Confirm the plated via fill/cap process at every position listed in Via-Treatment.csv. Approve a marked-up stencil drawing and X-ray first-article EP voiding, bridging and solder loss before releasing the remaining assembly lot. Do not populate IOs or touch the RF copper exclusions in CAM.

## Controlled bench

Use the charging-disabled HEX set. Connect a 2.2 V-referenced SWD probe to TP1 SWDIO, TP2 SWDCLK, TP3 GND, TP4 target reference and TP5 reset. TP4 is a voltage reference. Use SWD connect-under-reset and verify the programmed image byte for byte. Use the SWD settings-reset HEX only for settings recovery and reflash the matching board image afterwards. No USB bootloader is required for the engineering build.

With the battery disconnected, check for a short on VBUS, VSYS and VDD. Start with a protected 5.0 V current-limited USB source and check the 2.2 V rail before loading the application. Use a four-quadrant current-limited battery simulator and a switchable NTC fixture for battery testing. Connect the battery simulator only after establishing USB-only bring-up and continuity. The separate simulator charger images require controlled bench custody. Leave the application images unchanged for all other work. Fault qualification remains blocked. Allocate both FET terminal voltages, BAT_ON and PMIC VBAT to instrumented channels in a reviewed simulator plan with conservative energy limits.

The gauge body represents the 4.03 mm installed envelope including all allowances. Use an inert insulating material. Measure its finished dimensions and orient its short raised probe toward the lead exit. Exercise the full 0.40 mm gasket travel, switch removal and the connector access with the gauge fitted. Record the measured gap, witness marks and lead exit geometry.
