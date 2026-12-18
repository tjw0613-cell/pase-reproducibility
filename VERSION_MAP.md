# Versions and evidence

[workflow-v3.0.1](https://github.com/tjw0613-cell/pase-reproducibility/tree/workflow-v3.0.1) identifies this workflow. The Snakefile and the five Python modules under workflows/v3 match the 14 December workflow ZIP. Version 3.0.1 documents how to restore filenames. It retains the workflow code, input hashes and locked environment of version 3.0.0.

The 18 December 2026 revision has seven main figures and 29 supplementary figures. The `figures_v3` target redraws Figure 5E–F and Figure 7. The `tables_v3` target rebuilds Figure S10. The historical `reproduce.py all` command reconstructs the 9 November layouts for Figures 1–6 and S1–S2. Neither command set recreates the full December artwork.

The v3.0 design and code were locked locally and verified by hash before formal draws. Formal execution began before the protocol was publicly archived at [10.5281/zenodo.24979657](https://doi.org/10.5281/zenodo.24979657). The public record contains the protocol. The revision includes 30 numbered data archives. The workflow uses the original filenames for five of them. See the [README](README.md) for the five inputs used by the combined run.

| Supplement | Material and scope |
| --- | --- |
| S1 | Detection-matched gene controls in three cohorts. |
| S2 | Native memento benchmark with unequal cell yields, 500 cohorts in each of three scenarios. |
| S3 | Gene-pair screen, cell states, score sensitivity, gating, patient diagnostics and external blood controls. Read `Reproduce/README.md` for the offline checks, inputs and separate analysis steps. `G_doublets/` reports sensitivity to predicted doublets. |
| S4 | Locally verified v3.0 protocol, execution records and original summary tables. The interval comparison has 86 completed designs and four additional reference estimates that reached the precision cap. The independent validation has 126 designs. |
| S5 | Prespecified reference pairs in an independent lung tumour cohort (GSE127465). |
| S6 | Figure 5E–F sources, random-slope sensitivity and Windows process diagnostics. `Revision_tables/` reconciles benchmark results across S4, S7 and S8, timing tasks and shared blood controls. `Planning/` and `Lineage/` contain post hoc analyses. |
| S7 | Linux scCOSMiX rerun on the same benchmark inputs. Use this run for inference. |
| S8 | Reassessment of the 5,500 saved BOBYQA fits under a rule that retains testable singular fits. The empirical screen in S3 kept the original rule. |
| S9–S11 | Post hoc interval and reference checks, comparisons on identical residuals and the pooled-correlation identity. |
| S12–S14 | Cross-cohort replication, three-method comparisons and two examples with opposing signs. |
| S15–S17 | Interval validation, sparse-count variance checks and matched gene sets. |
| S18–S20 | Random-slope diagnostics, precision planning and measurement profiles. |
| S21–S25 | Matched random cell selection, the tumour template, reference panel, continuous state scores and selection under two adjustments. |
| S26–S28 | Revised figures, checks of selection and precision, and the oral cancer simulation template. |
| Data Files 29 and 30 | Within-patient permutations and the lung tumour simulation template. These two archives run separately and retain their numbered filenames. |

The later supplements have their own verification scripts. See each archive's README for inputs and dependencies.

## Software and earlier releases

| Material | Version / location | Scope |
|---|---|---|
| Historical layouts | Revised manuscript, 9 November 2026; saved figure inputs | Six main figures and two supplementary figures. This repository does not publish the manuscript text. |
| Software in the original results archive | [PASE 1.1.0](https://pypi.org/project/pase-framework/1.1.0/) | This release accompanies the archived analysis scripts and reporting rules. |
| Software for the public API reproduction | [PASE 1.2.0](https://pypi.org/project/pase-framework/1.2.0/) | The default standardises the multi-gene score before applying the cell mask. Set `standardize_before_mask=False` to reproduce the mask-first scoring of PASE 1.1.x. |
| RNA and simulation workflow | [Snakemake guide](workflows/h/README.md) | Verifies the GEO supplements, refits the RNA analyses, runs the public API example and draws a figure from the new fits. The v2 simulation targets rebuild figures and reports from archived draws or generate fresh draws in the original CUDA environment. |
| Original simulation protocol | [10.5281/zenodo.24010816](https://doi.org/10.5281/zenodo.24010816), protocol 2.0.0 | Frozen design and executable protocol, archived before the new formal simulations. |
| Core code and results | [10.5281/zenodo.24015713](https://doi.org/10.5281/zenodo.24015713), deposited 6 November 2026 | Software, 293-condition count experiment, balanced native benchmark with 500 cohorts per scenario, and primary RNA workflows. The archived figure style predates the current artwork. |
| Detection-matched gene controls | Supplementary Data S1, submitted with the paper | Matches 200 reference genes per cohort. The repository provides the saved inputs used to plot Figure S1. |
| Unequal-yield native count benchmark | Supplementary Data S2, submitted with the paper | Adds three scenarios with 500 cohorts each. The repository provides the summary used to plot Figure S2. |
| Earlier analysis archive | [10.5281/zenodo.23032874](https://doi.org/10.5281/zenodo.23032874) | Historical Gaussian and targeted count analyses. |

Protocols and results have separate version DOIs. The original protocol and core results share one version series. Cite the version used.
