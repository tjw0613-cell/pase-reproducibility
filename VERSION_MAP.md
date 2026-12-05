# Which version should I use?

| Material | Version / location | Scope |
|---|---|---|
| Manuscript and current figures | Revised manuscript, 9 November 2026; this repository's current figure inputs | Six main figures and two supplementary figures. This repository does not publish the manuscript text. |
| Software in the original results archive | [PASE 1.1.0](https://pypi.org/project/pase-framework/1.1.0/) | This release accompanies the archived analysis scripts and reporting rules. |
| Software for the public API reproduction | [PASE 1.2.0](https://pypi.org/project/pase-framework/1.2.0/) | The default standardises the multi-gene score before applying the cell mask. Set `standardize_before_mask=False` to reproduce the mask-first scoring of PASE 1.1.x. |
| RNA and simulation workflow | [Snakemake guide](workflows/h/README.md) | Verifies the GEO supplements, refits the RNA analyses, runs the public API example and draws a figure from the new fits. The v2 simulation targets rebuild figures and reports from archived draws or generate fresh draws in the original CUDA environment. |
| Formal simulation protocol | [10.5281/zenodo.24010816](https://doi.org/10.5281/zenodo.24010816), protocol 2.0.0 | Frozen design and executable protocol, archived before the new formal simulations. |
| Core code and results | [10.5281/zenodo.24015713](https://doi.org/10.5281/zenodo.24015713), deposited 6 November 2026 | Software, 293-condition count experiment, balanced native benchmark with 500 cohorts per scenario, and primary RNA workflows. The archived figure style predates the current artwork. |
| Detection-matched gene controls | Supplementary Data S1, submitted with the paper | Matches 200 reference genes per cohort. The repository provides the saved inputs used to plot Figure S1. |
| Unequal-yield native count benchmark | Supplementary Data S2, submitted with the paper | Adds three scenarios with 500 cohorts each. The repository provides the summary used to plot Figure S2. |
| Earlier analysis archive | [10.5281/zenodo.23032874](https://doi.org/10.5281/zenodo.23032874) | Historical Gaussian and targeted count analyses. |

The protocol and core results belong to the same Zenodo version series. Cite
the specific version DOI for each record.

The journal submission included the complete S1 and S2 archives. The
[archive guide](ARCHIVES.md) gives their expected filenames and SHA-256
digests.

## Updating documentation

README and link repairs can be published through a repository commit or a
documentation-only software patch. They do not require altering the
published protocol or result files. Any future change to archived analysis
content should receive its own clearly described version.
