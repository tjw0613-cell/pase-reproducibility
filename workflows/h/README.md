# RNA and original simulation workflow

For December revision targets, see the [revision guide](../v3/README.md). The saved-panel targets here use the six main figures and two supplementary figures of 9 November 2026.

Use Snakemake from the repository root. The workflow obtains the published GEO
supplements, checks each expected member by SHA-256, builds full-gene myeloid
counts, refits the patient and cohort associations, and compares the results
with the deposited values. GEO input files remain outside Git.

| Target | Work performed |
| --- | --- |
| `all` | Runs `rna` and `stored_v2` and recomposes the saved manuscript panels. Uses the completed simulation archive. |
| `rna` | Extracts all three RNA cohorts, verifies the frozen workflow and fits the public API example. Draws a check figure directly from the refitted numbers. |
| `api` | Obtains and extracts GEO inputs and fits the primary analysis through `pase.associate()`. For a single cohort, supply `--config 'cohorts=["GSE181919"]'`. |
| `quick` | Runs the archived v2 protocol's small artificial fixture and renders the eight saved figure layouts. Downloads the 17.3 MB count-code archive. |
| `stored_v2` | Checks the published code and results archives, then recomputes thresholds, decisions and the archived figures from the stored study and reference results. Downloads up to 2.96 GB. |
| `regenerate_v2` | Starts or resumes a fresh v2 simulation, verifies the public protocol and checks grid completion, then generates reports. Requires the original CUDA runtime configuration and substantial computing resources. |
| `full_v2` | Runs the RNA analysis, a fresh v2 simulation and reports, and the saved manuscript figure composition. |

The v2 targets use version 2.0.0 of the simulation protocol. The
[v3.0 workflow](../v3/README.md) verifies the revision supplements, redraws
source-backed results and can repeat a complete v3.0 interval-study case.

For the v2 decision audit, Snakemake checks the rule hash recorded in the two
published audit outputs and reconstructs the missing checksum file in a
temporary analysis directory. The archive and its extracted copy are preserved.

## Install with the pinned Docker environment

From the repository root, run the following commands in a POSIX-compatible shell.
The Dockerfile pins the official Linux/amd64 base image by digest and installs
hash-locked packages for Python 3.13.7.

```bash
docker build --platform linux/amd64 -t pase-repro:1.2 .
docker run --rm --platform linux/amd64 -v "$PWD:/pase" pase-repro:1.2 quick --cores 2
docker run --rm --platform linux/amd64 -v "$PWD:/pase" pase-repro:1.2 rna --cores 3
```

The image provides the CPU analysis and reporting environment. The fresh v2
simulation requires a GPU and compatible NVIDIA and NVRTC libraries. Follow the
archived `protocol/engine/ENGINE.md` to configure them, then use
`snakemake regenerate_v2 --cores 1` in that environment.

## Install on Windows

Use Python 3.13.7 and Git. From PowerShell at the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r workflows/h/requirements-windows-py313.txt
.\.venv\Scripts\python.exe -m pip install --require-hashes --no-deps -r workflows/h/pase-1.2.0.txt
.\.venv\Scripts\snakemake.exe rna --cores 3
```

Snakemake writes to `outputs/workflow/`. Use `--config work_dir=outputs/other`
for a fresh output location. Add `-n` to inspect a target's planned rules.
If the GEO inputs are already unpacked, preserve the cohort subdirectories and
use `--config existing_geo=PATH_TO_RAW`. The workflow checks those files in
place and writes all derived outputs under its work directory. The [GEO input
guide](../rna/README.md) lists the required files and their checksums and explains
the missing PT13 row. Archive downloads can be verified and reused from the
work directory's `downloads/` subdirectory or a supplied `--config
archive_downloads=PATH_TO_ARCHIVES` directory.

## Reproduce the main result with the public API

Run the example against an extracted counts cache, including a cache created
by the Snakemake `api` target:

```text
python workflows/h/public_api_example.py --cache outputs/workflow/counts --out outputs/api_example
```

The default attempts all three cohorts. The summary and patient comparison
record the estimates and the differences from the original table. The primary
15-gene score uses all selected myeloid cells. The gated sensitivity
standardizes gene values before removing cells with fewer than two detected
signature genes. The `standardize_before_mask=False` setting reproduces the
mask-first scoring order from earlier software. The main analysis retains the
original cohort inclusion rule.

`rna_figures/refitted_primary_rna.pdf` shows the patient estimates and cohort
means from the newly fitted RNA data. `saved_panels` reproduces the published
figure geometry and figures that use saved plot inputs, including the Origin
panels. The v2 report directory regenerates the archived simulation layouts
from the simulations and their references. See [FIGURES.md](../../FIGURES.md)
for each panel's source.
