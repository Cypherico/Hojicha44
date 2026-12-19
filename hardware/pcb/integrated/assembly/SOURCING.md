# v0.7.6 engineering sourcing

The generated BOM specifies exact part numbers. Verify stock, date code, pricing and lead time at order placement. No alternate footprint or source substitution has been approved.

| Item | Ordering reference |
| --- | --- |
| Raytac MDBT50Q-1MV2 | [DigiKey Marketplace](https://www.digikey.com/en/products/detail/raytac/MDBT50Q-1MV2/13677591) lists the chip-antenna module. For reel orders confirm Raytac packaging code MD-240A3-007R. |
| Nordic nPM1304-QEAA-R | [DigiKey](https://www.digikey.in/en/products/detail/nordic-semiconductor-asa/NPM1304-QEAA-R/27258997) lists the QFN32 cut-tape and reel options. Confirm chip revision and applicable errata before release. |
| TI TPD2E2U06DCKR | [TI](https://www.ti.com/product/TPD2E2U06/part-details/TPD2E2U06DCKR) lists the active three-pin DCK part. The five-pin DRL package is a different land pattern. |
| GCT USB4105-GF-A | [DigiKey](https://www.digikey.com/en/products/detail/gct/USB4105-GF-A/11198441) lists the top-mount receptacle with board anchors. |
| Murata DFE201612E-2R2M=P2 | [JLCPCB](https://jlcpcb.com/partdetail/MurataElectronics-DFE201612E_2R2MP2/C337893) lists the exact inductor. |
| Elma E33-VT6C2-M45T | [RS](https://es.rs-online.com/web/p/codificadores-giratorios-mecanicos/2412358) and [Farnell](https://fr.farnell.com/elma/e33-vt6c2-m45t/codeur-rotatif-mecanique-incremental/dp/3935226) list the exact shaft and push-switch variant. Obtain a lot quote, since this part can dominate the assembly cost. |
| Kailh CPG135001S30 | [Kailh](https://www.kailhswitch.com/uploads/15927/files/CPG135001S30.pdf?rnd=925) publishes the current socket drawing. Confirm lot revision with the assembler. |
| Diodes DMN2056U-7 (Q1/Q2) | [Diodes](https://www.diodes.com/datasheet/download/DMN2056U.pdf) specifies the SOT23 pinout, 20 V rating, 85 mΩ maximum at 1.5 V gate drive and 25 °C leakage conditions. |
| Murata GRM1885C1H103JA01J (C11 and C13) | [Murata part drawing](https://www.mouser.com/datasheet/2/281/1/GRM1885C1H103JA01_01A-1984796.pdf) covers the 0603, C0G, 10 nF ±5%, 50 V capacitor. [Distributor listing](https://www.digikey.com/en/products/detail/murata-electronics/GRM1885C1H103JA01J/4905215). Buy the BOM suffix or request a component review for any substitute. |
| KOA Speer RN73H1JTTD7153B25, RN73H1JTTD6492B25, RN73H1JTTD1003B25 (R1–R3) | Source the 715 kΩ, 64.9 kΩ and 100 kΩ values with ±0.1% initial tolerance and ±25 ppm/K TCR. [KOA datasheet](https://www.koaspeer.com/pdfs/RN73H.pdf) · [715 kΩ](https://www.digikey.com/en/products/detail/koa-speer-electronics-inc/RN73H1JTTD7153B25/10690141) · [64.9 kΩ](https://www.tme.com/us/en-us/details/rn73h1jttd6492b25/smd-resistors/koa/) · [100 kΩ](https://www.digikey.com/en/products/detail/koa-speer-electronics-inc/RN73H1JTTD1003B25/10675246). |
| Vishay CRCW20101R50FKEFHP (R12) | 1.50 Ω ±1%, 2010 high-power pulse series. Confirm lot availability and pulse curve on the production copper. [Vishay](https://www.vishay.com/docs/20043/crcwhpe3.pdf) · [DigiKey](https://www.digikey.com/en/products/detail/vishay-dale/CRCW20101R50FKEFHP/2228225) |
| Protected battery with floating NTC | The supplier enquiry in Verification lists exact drawing limits and documentation. The pack is excluded from the prototype PCBA purchase. |
