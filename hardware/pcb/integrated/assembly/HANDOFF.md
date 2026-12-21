# Hojicha44 external engineering handoff

Run from a clean committed checkout with the integrated verification dependencies installed. The export checks the issued archive, source provenance, and gate and blocker alignment, then gives each recipient one ZIP with a revision receipt and file hashes.

~~~sh
python -B hardware/pcb/integrated/export_handoff.py out/external-handoff
~~~

| Recipient | Send | Ask them to return | Decision after receipt |
| --- | --- | --- | --- |
| Independent electrical reviewer | Electrical review ZIP | Signed disposition of the two protection options, all fault groups and uncovered locations. Return source/energy and latency limits, acceptable sensing coverage, per-device SOA margins, and acceptable single-fault behavior. Identify any fixture or supplier evidence needed to close each item. | Owner chooses whether to retain the design for further review or commission a separately versioned revision. Routing and any powered work require separate authorization. |
| Battery supplier | Battery enquiry ZIP | Exact orderable part, signed fresh and aged controlled drawings, PCM/NTC and charger/discharge qualification evidence, quotations, and minimum/maximum-length inert mated harness samples. | Mechanical reviewer checks both loaded bays and both hands against the signed drawing. The owner selects an enclosure when the electrical and mechanical limits agree. |
| Fabricator and assembler | PCB/PCBA technical review ZIP | Marked CAM and machine previews by hand; approved stack, planned impedance coupon, treatment and inspection limits for mapped capped vias, stencil and exact-MPN plan. Return separately itemized bare-board and assembly quotes. | Fabrication, assembly and powered bring-up each require their own released gate. The quotation and previews give input to those decisions. |

Review these responses against the [authoritative qualification register](../../../spec/qualification.json) and the [first-article procedure](FIRST-ARTICLE.md). The engineering archive at the issued source commit is preserved, including the original failed and held runs. The current branch may add review material and improve verification. A successful workflow or a metadata change confers no physical authorization.
