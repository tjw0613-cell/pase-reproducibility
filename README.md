# Reproduce PASE with Snakemake

**Workflow [workflow-v3.0.1](https://github.com/tjw0613-cell/pase-reproducibility/tree/workflow-v3.0.1)** · [PASE 1.2.0](https://pypi.org/project/pase-framework/1.2.0/) · [Simulation protocol 3.0](https://doi.org/10.5281/zenodo.24979657)

Use the **RNA refit** to reproduce the three HNSCC cohorts from GEO. Use the **public protocol check** to run eight small simulation checks. Both routes work without manuscript supplements. To regenerate one full simulation condition and rebuild selected manuscript figures and tables, use the **combined run** with five supplementary ZIP files.

## 1. Get the tagged code and install the locked environment

Run the commands in order from a short, writable path. Use 64-bit CPython 3.13.7. The lock includes Snakemake and the public PASE wheel. All commands below start in the repository root after cloning.

```sh
git clone --branch workflow-v3.0.1 --single-branch https://github.com/tjw0613-cell/pase-reproducibility.git
cd pase-reproducibility
```

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r environment.lock
.\.venv\Scripts\python.exe -m pip check
$env:Path = (Resolve-Path .\.venv\Scripts).Path + ";" + $env:Path
```

**Linux x86-64**

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install --require-hashes -r workflows/h/bootstrap-linux-py313.txt
python -m pip install --require-hashes --no-build-isolation -r environment.lock
python -m pip check
```

Check the installed interpreter and the release files before running analyses. See the [Docker instructions](workflows/h/README.md) for the pinned Linux base image.

```sh
python -c "import sys, importlib.metadata as m; print(sys.executable, sys.version, m.version('pase-framework'), m.version('snakemake'))"
python scripts/verify_release.py
```

## 2. Refit the RNA analysis from GEO to a figure

```sh
python -m snakemake rna --cores 3
```

Snakemake downloads six GEO files (about 1.45 GB) for GSE234933, GSE181919 and GSE310797, verifies the extracted members by SHA-256, constructs myeloid count matrices and fits the depth-adjusted associations. The [public API example](workflows/h/public_api_example.py) checks the patient estimates and cohort summaries. The workflow draws a diagnostic figure from the refit.

| Output under `outputs/workflow/` | What to inspect |
| --- | --- |
| `geo/<accession>/input_receipt.json` | Input checks and, for new downloads, source URLs |
| `counts/<accession>/` | Reconstructed counts |
| `api/` and `rna/` | API checks and refitted associations for 82 patients |
| `rna_figures/refitted_primary_rna.pdf` | Plot drawn directly from the refit |

To reuse verified, **extracted** GEO inputs, append `--config existing_geo=/path/to/geo` to the RNA command. The [input guide](workflows/rna/README.md) describes the accession subdirectories. Keep raw data outside version control.

## 3. Check the public v3.0 protocol

```sh
python scripts/check_v3_protocol.py
```

This downloads the [Zenodo protocol ZIP](https://zenodo.org/records/24979657), verifies the ZIP digest and all 83 frozen files before execution, and writes `outputs/protocol_v3/checks/verification.json`. For an offline copy use `python scripts/check_v3_protocol.py --archive /path/to/PASE_protocol_v3.0.zip --output outputs/second_check`. Each check uses a new directory. These small fixtures exercise the code without repeating the formal experiment.

## 4. Rebuild selected manuscript results

The combined run needs **Data Files 3, 4, 6, 7 and 8**. These are separate from the [public protocol](https://doi.org/10.5281/zenodo.24979657). The workflow reads the original filenames shown below. Keep each ZIP intact.

**Full set of manuscript files.** In the directory containing the 30 data ZIPs, the dated workflow ZIP and the accompanying guide `README_PASE_v3_reproducibility.md`, run the following commands. The conversion script ships with the data. It checks the input files and writes to a new directory.

```sh
python -B restore_original_names.py --check-only
python -B restore_original_names.py PASE_original_names
```

The restored directory contains the workflow snapshot and the original names for Data Files 1–28. Data Files 29 and 30 have separate instructions and keep their published names. Return to the repository root. Copy just the five ZIPs listed below from `PASE_original_names` into `inputs/v3/`. If the directory already contains those verified files, skip the copy.

**Only the five required ZIPs.** If you downloaded just those five files, create `inputs/v3/` and copy each `Data_File_N.zip` there as `Supplementary_Data_SN.zip`, replacing `N` with its number. For example, copy `Data_File_3.zip` as `Supplementary_Data_S3.zip`. The verification command below checks the bytes of all five files.

Both routes use these paths:

```text
inputs/v3/Supplementary_Data_S3.zip
inputs/v3/Supplementary_Data_S4.zip
inputs/v3/Supplementary_Data_S6.zip
inputs/v3/Supplementary_Data_S7.zip
inputs/v3/Supplementary_Data_S8.zip
```

**Combined run.** The first command checks all five inputs. The next command covers GEO download, preprocessing, RNA refitting, simulation checks, regeneration of 4,000 cohorts in one condition, tables and plots. Snakemake reuses completed outputs. For a different supplement directory, replace `inputs/v3` in both commands. For cached GEO inputs, append `existing_geo=/path/to/geo` after the last assignment.

```sh
python scripts/verify_release.py --supplements inputs/v3
python -m snakemake revision_v3 regenerate_v3 tables_v3 --cores 4 --config v3_supplements=inputs/v3 v3_fresh_reference=true
```

**Stored results only.** To skip GEO and the full condition rerun, use this command instead.

```sh
python -m snakemake quick_v3 stored_v3 figures_v3 tables_v3 --cores 4 --config v3_supplements=inputs/v3
```

| Target | Required supplementary data | Output under `outputs/workflow/v3/` |
| --- | --- | --- |
| `quick_v3` | S4 | `quick/verification.json` for the original launcher and fixtures |
| `stored_v3` | S4 | `stored/verification.json` and Box 2 summaries in `b2_planning/` |
| `regenerate_v3` | S4 | `regenerated/B2-002/verification.json` for the default signed-null condition with a known zero reference |
| `figures_v3` | S3, S6 | `figures/Fig5_E_F.pdf` and `figures/Fig7.pdf` from stored sources |
| `tables_v3` | S3, S4, S6, S7, S8 | `tables/verification.json` and `tables/S10/Figure_S10.pdf` |

The combined run checks the stored matrix and regenerates **one** formal condition. The [target guide](workflows/v3/README.md) explains how to select another case. Repeating the full matrix, native R benchmarks and later supplementary analyses requires the separate instructions in the protocol and supplements. The Python lock covers the commands above.

## Versions, data and licences

The Git tag identifies this workflow. PASE 1.2.0 identifies the software package. The [v3.0 protocol](https://doi.org/10.5281/zenodo.24979657) was locked locally before formal draws and deposited publicly after the runs began. [Protocol 2.0.0](https://doi.org/10.5281/zenodo.24010816) and the [original results](https://doi.org/10.5281/zenodo.24015713) have separate version DOIs.

See the [version map](VERSION_MAP.md), [figure guide](FIGURES.md), [archive guide](ARCHIVES.md) and [software repository](https://github.com/tjw0613-cell/pase-software). The historical `python reproduce.py all` command uses saved inputs for the earlier layouts.

Source code is MIT licensed. Original documentation and derived tables are CC BY 4.0. [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md) describe the scope and third-party terms.
