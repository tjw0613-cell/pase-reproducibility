import json
from pathlib import Path

from workflows.h import workflow_steps as steps


COHORTS = config.get("cohorts", list(steps.GEO))
if not COHORTS or len(set(COHORTS)) != len(COHORTS) or set(COHORTS) - set(steps.GEO):
    raise ValueError("cohorts must be a list of distinct study accessions")
WORK = Path(config.get("work_dir", "outputs/workflow"))
EXISTING = config.get("existing_geo")
DOWNLOADS = Path(config.get("archive_downloads", WORK / "downloads"))
EXPECTED = json.loads(steps.RNA_HASHES.read_text(encoding="utf-8"))
RNA_SOURCE = str(steps.RNA_HASHES.parent)
GEO_RULES = "workflows/h/workflow_steps.py"
GEO_PREPARED = str(WORK / "geo/{cohort}")
CACHE = str(WORK / "counts/{cohort}")
API = str(WORK / "api")
RNA = str(WORK / "rna")
RNA_FIG = str(WORK / "rna_figures")
COUNT_CODE = str(WORK / "count_code")
STORED = str(WORK / "stored_count_inputs")
STORE_REPORT = str(WORK / "stored_count_reports")
FRESH = str(WORK / "fresh_count_v2")
FRESH_DONE = str(WORK / "fresh_count_v2_complete.json")
FRESH_REPORT = str(WORK / "fresh_count_v2_reports")
FIGURES = str(WORK / "saved_panels")


wildcard_constraints:
    cohort="|".join(steps.GEO)


rule all:
    input:
        API,
        RNA_FIG,
        STORE_REPORT,
        FIGURES


rule quick:
    input:
        str(WORK / "simulation_fixture.log"),
        FIGURES


rule rna:
    input:
        API,
        RNA_FIG


rule api:
    input:
        API


rule stored_v2:
    input:
        STORE_REPORT


rule regenerate_v2:
    input:
        FRESH_REPORT


rule full_v2:
    input:
        API,
        RNA_FIG,
        FRESH_REPORT,
        FIGURES


rule prepare_geo:
    input:
        hashes=str(steps.RNA_HASHES),
        code=[GEO_RULES, "workflows/rna/prepare_inputs.py"],
        prepared=lambda w: [str(Path(EXISTING) / w.cohort / name)
                            for name in EXPECTED[w.cohort]] if EXISTING else []
    output:
        directory(GEO_PREPARED)
    params:
        source=EXISTING
    run:
        steps.prepare_geo(wildcards.cohort, Path(output[0]), params.source)


rule extract_counts:
    input:
        geo=GEO_PREPARED,
        code=[GEO_RULES, f"{RNA_SOURCE}/extract.py"]
    output:
        directory(CACHE)
    run:
        steps.extract_counts(wildcards.cohort, Path(input.geo), Path(output[0]))


rule run_public_api:
    input:
        counts=expand(CACHE, cohort=COHORTS),
        code="workflows/h/public_api_example.py",
        expected="current_figures/inputs/Figure2_patient_cells_all_attempted.csv",
        reference_summaries="data/biology/cohort_estimates.tsv",
        signature="workflows/rna/signature/spp1_tam_genes.txt",
        software="workflows/h/pase-1.2.0.txt"
    output:
        directory(API)
    params:
        cohorts=COHORTS
    run:
        steps.run_python(input.code, "--cache", WORK / "counts", "--out", output[0],
                         "--cohorts", *params.cohorts, "--expected", input.expected)


rule verify_rna:
    input:
        counts=expand(CACHE, cohort=list(steps.GEO)),
        frozen=[f"{RNA_SOURCE}/{name}" for name in ("analysis_lock.json", "analyse.py", "verify.py",
                "matched_anchors.py", "vendor/pase_weighted.py", "vendor/external_core.py")],
        code=[GEO_RULES, "workflows/rna/synthesis/pool.py", "workflows/rna/compare_results.py"]
    output:
        directory(RNA)
    run:
        steps.verify_rna(WORK / "counts", Path(output[0]))


rule plot_recomputed_rna:
    input:
        rna=RNA,
        code="workflows/h/plot_recomputed_rna.py"
    output:
        directory(RNA_FIG)
    run:
        steps.run_python(input.code, input.rna, output[0])


rule fetch_count_code:
    input:
        catalogue="archives.json",
        code=[GEO_RULES, "scripts/fetch_archive.py"]
    output:
        directory(COUNT_CODE)
    params:
        downloads=str(DOWNLOADS)
    run:
        steps.count_code(Path(output[0]), Path(params.downloads))


rule simulation_fixture:
    input:
        code=COUNT_CODE
    output:
        str(WORK / "simulation_fixture.log")
    run:
        steps.simulation_fixture(Path(input.code), Path(output[0]))


rule obtain_stored_count_results:
    input:
        catalogue="archives.json",
        code=[GEO_RULES, "scripts/fetch_archive.py"]
    output:
        directory(STORED)
    params:
        downloads=str(DOWNLOADS)
    run:
        steps.stored_count_results(Path(output[0]), Path(params.downloads))


rule report_stored_v2:
    input:
        code=COUNT_CODE,
        stored=STORED
    output:
        directory(STORE_REPORT)
    run:
        steps.report_simulation(Path(input.code), Path(input.stored) / "run", Path(output[0]))


rule simulate_v2:
    input:
        code=COUNT_CODE
    output:
        FRESH_DONE
    params:
        backend=config.get("count_backend", "cuda")
    run:
        steps.simulate_v2(Path(input.code), Path(FRESH), Path(output[0]), params.backend)


rule report_fresh_v2:
    input:
        code=COUNT_CODE,
        completion=FRESH_DONE
    output:
        directory(FRESH_REPORT)
    run:
        steps.report_simulation(Path(input.code), Path(FRESH), Path(output[0]))


rule saved_figures:
    input:
        [str(path) for path in Path("current_figures").rglob("*") if path.is_file()
         and "__pycache__" not in path.parts],
        "reproduce.py"
    output:
        directory(FIGURES)
    run:
        steps.run_python(input[-1], "all", "--output-dir", output[0])
