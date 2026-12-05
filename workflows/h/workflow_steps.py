"""Input staging and calls to the published workflows used by the Snakefile."""

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from zipfile import ZipFile

from scripts.fetch_archive import catalogue, fetch
from workflows.rna.prepare_inputs import extract, verify


ROOT = Path(__file__).resolve().parents[2]
RNA = ROOT / "workflows/rna"
RNA_HASHES = RNA / "analysis/expected_raw_sha256.json"
GEO = {
    "GSE234933": ("GSE234933_MGH_HNSCC_cell_annotation.txt.gz", "GSE234933_MGH_HNSCC_sample_annotation.txt.gz",
                  "GSE234933_MGH_HNSCC_gex_raw_counts.tar.gz"),
    "GSE181919": ("GSE181919_UMI_counts.txt.gz", "GSE181919_Barcode_metadata.txt.gz"),
    "GSE310797": ("GSE310797_RAW.tar",),
}


def run_python(script, *args, cwd=ROOT, env=None, capture=False):
    return subprocess.run([sys.executable, "-B", str(script), *(str(arg) for arg in args)],
                          cwd=cwd, env=env, check=True, text=True, stdout=subprocess.PIPE if capture else None).stdout


@contextmanager
def staged(target):
    target = target.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory(prefix=f".{target.name}-", dir=target.parent) as tmp:
        temporary = Path(tmp) / "artifact"
        temporary.mkdir()
        yield temporary
        temporary.rename(target)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download_geo(cohort, name, destination):
    directory = cohort[:-3] + "nnn"
    url = f"https://ftp.ncbi.nlm.nih.gov/geo/series/{directory}/{cohort}/suppl/{quote(name)}?download=1"
    temporary = destination.with_name(f".{destination.name}.part")
    for attempt in range(3):
        try:
            request = Request(url, headers={"User-Agent": "PASE-reproducibility/1.2", "Accept-Encoding": "identity"})
            with urlopen(request, timeout=90) as response, temporary.open("wb") as stream:
                if response.status != 200 or "text/html" in response.headers.get("Content-Type", ""):
                    raise ValueError(f"Unexpected response for {url}: HTTP {response.status}")
                shutil.copyfileobj(response, stream, length=1024 * 1024)
                expected = response.headers.get("Content-Length")
            if expected is not None and temporary.stat().st_size != int(expected):
                raise OSError(f"Incomplete response from {url}")
            temporary.rename(destination)
            return {"url": url, "bytes": destination.stat().st_size, "sha256": sha256(destination)}
        except (OSError, URLError) as error:
            temporary.unlink(missing_ok=True)
            if attempt == 2:
                raise RuntimeError(f"Download failed for {url}") from error
            time.sleep(2 ** attempt)


def prepare_geo(cohort, target, existing):
    with staged(target) as temporary:
        downloads = []
        if existing:
            source = (Path(existing) / cohort).resolve()
        else:
            source = temporary
            for name in GEO[cohort]:
                file = source / name
                downloads.append(download_geo(cohort, name, file))
                if name.endswith((".tar.gz", ".tar")):
                    extract(cohort, file, source)
                    file.unlink()
        count = verify(cohort, source)
        receipt = {"cohort": cohort, "verified_members": count, "downloads": downloads,
                   "source_directory": str(source) if existing else None,
                   "expected_manifest_sha256": sha256(RNA_HASHES)}
        (temporary / "input_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


def extract_counts(cohort, staged_geo, target):
    receipt = json.loads((staged_geo / "input_receipt.json").read_text(encoding="utf-8"))
    if receipt["cohort"] != cohort or receipt["expected_manifest_sha256"] != sha256(RNA_HASHES):
        raise ValueError("Input receipt does not match the selected cohort and manifest")
    source = receipt["source_directory"] or staged_geo.resolve()
    with staged(target) as temporary:
        run_python(RNA / "analysis/extract.py", cohort, source, temporary)
        for entry in (temporary / cohort).iterdir():
            entry.rename(temporary / entry.name)
        (temporary / cohort).rmdir()


def verify_rna(cache, target):
    lock = RNA / "analysis/analysis_lock.json"
    with staged(target) as output:
        data = output / "association"
        pooled = output / "pooled"
        run_python(RNA / "analysis/analyse.py", "run", "--cache", cache, "--lock", lock, "--out", data)
        run_python(RNA / "analysis/verify.py", "--cache", cache, "--lock", lock, "--results", data,
                   "--out", output / "independent_checks.json")
        run_python(RNA / "analysis/matched_anchors.py", data / "patient_effects.tsv", data / "anchor_matched_estimates.tsv")
        run_python(RNA / "synthesis/pool.py", "--cohorts", data / "cohort_estimates.tsv", "--out", pooled)
        check = run_python(RNA / "compare_results.py", "--analysis", data, "--pooled", pooled, capture=True)
        (output / "figure_data_comparison.log").write_text(check, encoding="utf-8")


def extract_verified_archive(selection, target, downloads):
    specs = catalogue()["archives"]
    for attempt in range(3):
        try:
            installed = fetch(specs[selection], downloads, timeout=90)
            break
        except URLError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    with staged(target) as output, ZipFile(downloads / installed["filename"]) as zipped:
        filenames = set()
        for member in zipped.infolist():
            name = PurePosixPath(member.filename)
            folded = member.filename.casefold()
            if (name.is_absolute() or ".." in name.parts or "\\" in member.filename or ":" in member.filename
                    or stat.S_ISLNK(member.external_attr >> 16) or folded in filenames):
                raise ValueError(f"Unexpected ZIP member: {member.filename}")
            filenames.add(folded)
        zipped.extractall(output)
        (output / ".pase-source.json").write_text(json.dumps(installed, indent=2) + "\n", encoding="utf-8")


def count_code(target, downloads):
    extract_verified_archive("count-code", target, downloads)


def stored_count_results(target, downloads):
    extract_verified_archive("count-results", target, downloads)


def simulation_args(protocol):
    return ("--plan", protocol / "design/design.json", "--grid", protocol / "design/grid.csv")


def simulation_fixture(code, log):
    protocol = (code / "protocol").resolve()
    runner = protocol / "runner/run.py"
    checks = [run_python(runner, "validate", *simulation_args(protocol), cwd=protocol, capture=True),
              run_python(runner, "fixture", cwd=protocol, capture=True)]
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("\n".join(checks), encoding="utf-8")


def audit_decisions(code, protocol, run, output):
    # The archived decision tool requires writing inside its own directory.
    # Copy it into a temporary location so the verified archive stays intact.
    with tempfile.TemporaryDirectory(prefix=".decision-audit-", dir=output.parent) as temp:
        analysis = shutil.copytree(code / "analysis", Path(temp) / "analysis")
        sidecar = analysis / "interpretation_rules.sha256"
        if not sidecar.is_file():
            # The published count-code ZIP omits the sidecar. Its two recorded
            # reports bind the exact rule bytes used for the original decisions.
            records = [json.loads((analysis / "recorded" / name).read_text(encoding="utf-8"))
                       for name in ("audit_manifest.json", "decision.json")]
            expected = records[0]["rules_sha256"]
            if expected != records[1]["rules_sha256"] or sha256(analysis / "interpretation_rules.json") != expected:
                raise ValueError("Archived interpretation rules do not match both published receipts")
            sidecar.write_text(expected + "  interpretation_rules.json\n", encoding="ascii")
        target = analysis / "regenerated"
        run_python(analysis / "audit_simulation_decision.py", "final", "--protocol", protocol,
                   "--run", run, "--out", target, cwd=code)
        target.rename(output)


def report_simulation(code, run, target):
    code = code.resolve()
    protocol = code / "protocol"
    run = run.resolve()
    with staged(target) as output:
        status = run_python(protocol / "runner/run.py", "status", *simulation_args(protocol), "--out", run,
                            cwd=code, capture=True)
        result = json.loads(status)
        if len(result["rows"]) != 293 or any(row["status"] != "complete" for row in result["rows"]):
            raise ValueError("Count simulation lacks the complete published grid")
        (output / "status.json").write_text(status, encoding="utf-8")
        run_python(protocol / "report/threshold_report.py", "--grid", protocol / "design/grid.csv",
                   "--run", run, "--out", output / "thresholds", cwd=code)
        audit_decisions(code, protocol, run, output / "decision")
        run_python(code / "reporting/render_final_figures.py", "--protocol", protocol, "--run", run,
                   "--out", output / "figures", cwd=code)


def simulate_v2(code, run, completion, backend):
    protocol = (code / "protocol").resolve()
    run = run.resolve()
    receipt = run.with_name(f"{run.name}_public_input.json")
    runner = protocol / "runner/run.py"
    run_python(runner, "receipt", "--doi", "10.5281/zenodo.24010816", "--archive-key",
               "PASE_count_simulation_protocol_v2.0.0.zip", "--registration", receipt, cwd=protocol)
    environment = dict(os.environ, PASE_COUNT_BACKEND=backend)
    run_python(runner, "run", *simulation_args(protocol), "--registration", receipt, "--out", run,
               cwd=protocol, env=environment)
    ledger = json.loads((run / "ledger.json").read_text(encoding="utf-8"))
    if not ledger["precision_complete"] or ledger["recorded"] != 293:
        raise ValueError("Count simulation did not complete its frozen grid")
    completion.write_text(json.dumps({"formal_count_directory": str(run), "conditions": ledger["recorded"],
                                      "ledger_sha256": sha256(run / "ledger.json")}, indent=2) + "\n", encoding="utf-8")
