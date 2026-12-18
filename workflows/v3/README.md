# Reproduce the v3.0 revision

Use the same pinned Python 3.13.7 and Snakemake environment described in the
[installation guide](../h/README.md). These targets use the existing Python
dependency locks and public PASE 1.2.0 wheel. Run the commands from the
repository root.

| Target | Scope |
| --- | --- |
| quick_v3 | Verify Supplementary Data S4, unpack the frozen 83-file protocol, and execute the B, C, E and F toy and development fixtures. |
| stored_v3 | Check the archived B and C matrix totals, precision-cap failures and scaling attempts. Build the B2 reporting table from the authenticated saved case summaries. |
| figures_v3 | Redraw Fig. 5E–F and Fig. 7 from their verified source tables. |
| regenerate_v3 | Run one complete frozen B-design condition with 4,000 evaluation cohorts and the original seed streams. Rebuild and compare its cohort-metrics table. |
| revision_v3 | Run the RNA refit and verification, then build the v3 archive checks, small fixtures, B2 reporting table and revision figures. |
| tables_v3 | Check S3, rebuild and verify benchmark, timing and shared blood control tables, regenerate the six post hoc planning and support tables, and draw Figure S10. |

## Supply the inputs

For files named Data_File_N.zip, follow the [filename instructions](../../README.md#4-rebuild-selected-manuscript-results) first.
Place the intact Supplementary Data S3, S4, S6, S7 and S8 ZIPs in inputs/v3/,
or set v3_supplements to their directory. quick_v3, stored_v3 and
regenerate_v3 only require S4. figures_v3 uses S3 and S6. tables_v3 needs S3, S4, S6, S7 and S8. The workflow
checks the SHA-256 of each archive it uses and checks the internal inventory
when supplied. The staged locked bytes are verified by the protocol's own
checker. The historical execution used a local verified archive. The receipts
preserve that provenance and carry an empty public DOI and publication timestamp.

    snakemake --cores 3 quick_v3 stored_v3 figures_v3 --config v3_supplements=/path/to/supplements
    snakemake --cores 1 regenerate_v3 --config v3_supplements=/path/to/supplements
    snakemake --cores 3 revision_v3 --config v3_supplements=/path/to/supplements

The RNA route obtains the original GEO files and verifies their checksums.
If the extracted GEO files are already present, add
existing_geo=/path/to/raw_geo to the same --config argument list.
See the [RNA input guide](../rna/README.md) for required paths and checksums.

## Additional checks

Use `python -m snakemake tables_v3 --cores 2 --config v3_supplements=inputs/v3` from the repository root. The workflow checks ZIP hashes, runs the S3 offline verifier and checks five S6 revision tables byte for byte against their rebuilt versions. It compares the six planning tables with relative tolerance 1e-11 and absolute tolerance 1e-14. Planning uses saved state descriptors. See `outputs/workflow/v3/tables/verification.json` and the `S10` subdirectory. The S6 README describes the separate commands for rebuilding the descriptors and the post hoc lineage controls from source data. Those tasks require raw data or external annotation inputs.

The v3.0 design and code were locked locally and verified by hash before formal draws. Formal execution began before the protocol was publicly archived at [10.5281/zenodo.24979657](https://doi.org/10.5281/zenodo.24979657). The public record contains the protocol. The revision includes 30 numbered data archives. The workflow uses the original filenames for five of them. See the [README](../../README.md) for the five inputs used by the combined run.

## Repeat a formal condition

The default is B2-002, the signed-zero skewed-effect condition with four
attempted patients. Set v3_case=B2-010 to select another completed B1/B2
condition. The default reuses the exact archived reference and draws all
4,000 evaluation cohorts again. Add v3_fresh_reference=true to compute the
selected case's reference with its original precision rule. A signed-null
condition has a known zero reference. An unsigned reference may require a
large independent simulation.

Outputs default to outputs/workflow/v3/. Use work_dir to specify a fresh
location. Formal draws, per-attempt logs, references and rebuilt reports
remain in a dated directory under regenerated/<case>/. The verification
receipt records the recomputation scope, frozen archive identity, replicate
count and agreement with the archived case. The matcher allows a relative
floating-point tolerance of 10⁻⁸ and an absolute tolerance of 10⁻¹⁰.
Categorical fields must match exactly.

## Full-study runs

The archived v3.0 code provides the remaining formal modules and documents
the input and native dependencies. See START_HERE.md and DEPENDENCIES.md
inside the staged Protocol_v3/protocol directory. Supplemental archives
include verified summaries, reports and the frozen code. A full recreation
of the native benchmarks needs pinned external source checkouts and the
tested R and compiled dependencies. The Python environment covers the targets
above. Full matrix and native comparator execution remain separate.
Per-cohort historical ledgers and native logs are recorded separately from
the supplement's summaries.
