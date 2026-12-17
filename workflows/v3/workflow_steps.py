"""Verify revision supplements and execute the frozen v3.0 interval workflow."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
from zipfile import ZipFile


SUPPLEMENTS = {
    "S3": "31919e2c7647d7086be9887aebdb2d473d78ce9c3620640f798d35e62884e23b",
    "S4": "94839e4b6a31e455d8af4b48fdbb1c4be3ee7b8d0b17a68b6f7d447071845414",
    "S5": "a64bf5f2c7a0b39166234b616a1c71abcd26dff5c9faba03df4c00f3efcacf46",
    "S6": "55815456905f67da8a77c63f6ec1fb00c1bd776194c696ff623575bb8ac61477",
    "S7": "a85bfeefbdf77f799e73223abf47725a8fb1a308906f1a5c015c676f9dd84855",
    "S8": "1952c534ca67c275c88bac0aa34eee2bff50bc451f3d879a08d14cb2b3c0a7bb"
}
PROTOCOL_NAME = "PASE_protocol_v3.0.zip"
PROTOCOL_SHA = "fd218a584f741b376ef3e1b4e91497de1e3696b640ab96bc5895682f9a12c9bb"
LOCAL_RECEIPT = {
    "version": "3.0", "archive_sha256": PROTOCOL_SHA, "verified_file_count": 83,
    "verification_mode": "local_frozen_archive", "doi": None, "published_record_created": None,
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".json.part")
    temp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(path)


def extract_archive(path, out, inventory_name=None, extra=()):
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError(f"Repeated member in {path}")
        inventory = None
        if inventory_name:
            inventory = json.loads(archive.read(inventory_name))
            if inventory_name == "SOURCE_SHA256.json":
                inventory = {key: row["sha256"] for key, row in inventory.items()}
            if inventory_name == "freeze_manifest.json":
                if inventory["status"] != "frozen" or inventory["version"] != "3.0":
                    raise ValueError("Unexpected simulation protocol")
                inventory = inventory["sha256"]
            if set(names) != set(inventory) | {inventory_name, *extra}:
                raise ValueError(f"Unlisted or missing archive member in {path}")
        for item in archive.infolist():
            name = item.filename
            relative = PurePosixPath(name)
            if item.is_dir() or relative.is_absolute() or ".." in relative.parts or "\\" in name or ":" in name:
                raise ValueError(f"Invalid archive member {name}")
            destination = out.joinpath(*relative.parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(item) as source, destination.open("xb") as target:
                shutil.copyfileobj(source, target)
            if inventory is not None and name in inventory and digest(destination) != inventory[name]:
                raise ValueError(f"Member checksum differs for {name}")
        return len(names) if inventory is None else len(inventory)


def extract_supplement(kind, source, out):
    value = digest(source)
    if value != SUPPLEMENTS[kind]:
        raise ValueError(f"{kind} archive checksum differs: {source}")
    if kind == "S3":
        count = extract_archive(source, out, "SOURCE_SHA256.json")
    else:
        count = extract_archive(source, out, "SHA256SUMS.json", ["README.txt"])
    write_json(out / "archive_verification.json", {"supplement": kind, "sha256": value, "checked_members": count})


def run_logged(script, log, *args):
    env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
           "NUMEXPR_NUM_THREADS": "1", "MPLBACKEND": "Agg", "PYTHONDONTWRITEBYTECODE": "1"}
    with log.open("w", encoding="utf-8") as stream:
        subprocess.run([sys.executable, str(script), *map(str, args)], env=env, check=True,
                       stdout=stream, stderr=subprocess.STDOUT)


def stage_protocol(s4, out):
    bundle = s4 / "Protocol" / PROTOCOL_NAME
    if digest(bundle) != PROTOCOL_SHA:
        raise ValueError("Unexpected v3.0 protocol SHA-256")
    package = out / "Protocol_v3"
    package.mkdir(parents=True)
    shutil.copyfile(bundle, package / PROTOCOL_NAME)
    count = extract_archive(bundle, package / "protocol", "freeze_manifest.json")
    if count != LOCAL_RECEIPT["verified_file_count"]:
        raise ValueError("Unexpected number of frozen sources")
    execution = out / "Execution"
    execution.mkdir()
    launcher = execution / "run_local_v3.py"
    shutil.copyfile(s4 / "Execution" / launcher.name, launcher)
    log = out / "protocol_receipt.json"
    run_logged(launcher, log, "--receipt")
    if read_json(log) != LOCAL_RECEIPT:
        raise ValueError("The frozen launcher changed historical provenance")


def smoke(stage, out):
    code = stage / "Protocol_v3" / "protocol"
    out.mkdir(parents=True, exist_ok=True)
    tasks = [
        ("b_interval", "run_v3.py", ["--smoke"]),
        ("b_fisher", "b5_self_check.py", []),
        ("e_layers", "e1_layers.py", ["--smoke"]),
        ("e_calibration", "E2/runner.py", ["--check-calibration"]),
        ("e_loss", "E2/runner.py", ["--smoke"]),
        ("f_selection", "F/f_formal_self_check.py", []),
        ("c_fixture", "C/c_design.py", ["--scenario", "S01_binary_sharp", "--development", "--out", out / "c_inputs"]),
        ("c_python_methods", "C/c_core.py", [out / "c_inputs", out / "c_fits.tsv"]),
    ]
    for name, script, args in tasks:
        run_logged(code / script, out / f"{name}.log", *args)
    write_json(out / "verification.json", {
        "status": "passed", "scope": "frozen toy and development fixtures", "tasks": [t[0] for t in tasks],
        "archive": read_json(stage / "protocol_receipt.json"), "python": sys.version,
    })


def table_rows(path, delimiter=","):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def stored(s4, stage, out):
    matrix = table_rows(s4 / "B_intervals/reports/cohort_metrics.csv")
    primary = [row for row in matrix if row["rule"] == "all_attempts"]
    stages = {stage: {r["id"] for r in primary if r["stage"] == stage} for stage in ("b1", "b2")}
    expected_b = {"b1": 86, "b2": 126}
    if {key: len(cases) for key, cases in stages.items()} != expected_b:
        raise ValueError("The stored B1 or B2 matrix coverage changed")
    if set(Counter(row["id"] for row in primary).values()) != {16} or any(int(row["attempts"]) != 4000 for row in primary):
        raise ValueError("The stored B matrix denominator changed")
    failure_files = sorted((s4 / "B_intervals/references").glob("*.precision-failed.json"))
    failed = [file.name.split(".")[0] for file in failure_files]
    if failed != ["B1-002", "B1-043", "B1-047", "B1-055"]:
        raise ValueError(f"The stored precision-cap failures changed: {failed}")
    methods = table_rows(s4 / "C_comparison/formal_C_summary.tsv", "\t")
    if (len(methods), sum(int(r["attempted"]) for r in methods)) != (110, 50600):
        raise ValueError("The stored C comparison denominator changed")
    c_scale = read_json(s4 / "C_comparison/scalability_formal/C6_validation.json")
    if (c_scale["completed_repetitions"], c_scale["completed_workloads"]) != (36, 12):
        raise ValueError("The stored C scaling denominator changed")
    write_json(out, {
        "status": "verified_stored_summaries", "archive": read_json(stage / "protocol_receipt.json"),
        "supplement": read_json(s4 / "archive_verification.json"), "B_completed_conditions": expected_b,
        "B_precision_cap_failures": failed, "B_cohorts_at_completed_conditions": len(stages["b1"] | stages["b2"]) * 4000,
        "C_methods_by_scenario_rows": len(methods), "C_method_attempts": 50600,
        "C_workloads": c_scale["completed_workloads"], "C_workload_repetitions": c_scale["completed_repetitions"],
        "analysis_scope": "archive, case IDs and denominators checked from saved tables; no draws",
    })


def compare_case(new, archived, case):
    expected = {(r["method"], r["rule"]): r for r in table_rows(archived) if r["id"] == case}
    actual = {(r["method"], r["rule"]): r for r in table_rows(new)}
    if not expected or set(expected) != set(actual):
        raise ValueError("The regenerated B case method/rule inventory differs")
    fields_checked = 0
    max_delta = 0.0
    for key, recorded in expected.items():
        for field, old in recorded.items():
            new_value = actual[key][field]
            fields_checked += 1
            if new_value == old:
                continue
            try:
                a, b = float(new_value), float(old)
            except ValueError as error:
                raise ValueError(f"{case} {key} {field}: {new_value!r} != {old!r}") from error
            if not math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-10):
                raise ValueError(f"{case} {key} {field}: {a} != {b}")
            max_delta = max(max_delta, abs(a - b))
    return {"case_table_rows": len(expected), "case_table_fields_checked": fields_checked,
            "maximum_absolute_metric_difference": max_delta}


def regenerate(s4, stage, out, case, fresh_reference):
    archived = s4 / "B_intervals"
    cache = archived / "references" / f"{case}.json"
    if not cache.is_file():
        raise ValueError(f"Only completed frozen B cases with archived references can be compared: {case}")
    attempt = out.parent / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    attempt.mkdir(parents=True)
    run_reference = attempt / "reference.json"
    if not fresh_reference:
        shutil.copyfile(cache, run_reference)
    launcher = stage / "Execution" / "run_local_v3.py"
    output = attempt / "cohorts.jsonl.gz"
    run_logged(launcher, attempt / "run.log", "run_v3.py", "--case", case, "--out", output,
               "--reference", run_reference, "--start", 0, "--stop", 4000)
    with gzip.open(output, "rt", encoding="utf-8") as stream:
        manifest = json.loads(next(stream))["manifest"]
        if manifest["archive"] != LOCAL_RECEIPT or manifest["case"]["id"] != case:
            raise ValueError("The replay selected a different archive or case")
        for i in range(4000):
            if json.loads(next(stream))["replicate"] != i:
                raise ValueError("A replayed replicate is missing or out of order")
        if "finished" not in json.loads(next(stream)) or next(stream, None) is not None:
            raise ValueError("Unexpected replay footer")
    reports = attempt / "reports"
    run_logged(launcher, attempt / "report.log", "--direct", "report_v3.py", "--out", reports, output)
    match = compare_case(reports / "cohort_metrics.csv", archived / "reports/cohort_metrics.csv", case)
    write_json(out, {"status": "matched", "scope": "one complete B case", "case": case,
                     "new_evaluation_cohorts": 4000, "reference_recomputed": fresh_reference,
                     "archive": manifest["archive"], "regenerated_shard_sha256": digest(output),
                     "attempt": str(attempt), **match})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    extract = commands.add_parser("extract")
    extract.add_argument("kind", choices=("S3", "S4", "S5", "S6"))
    extract.add_argument("source", type=Path)
    extract.add_argument("out", type=Path)
    stage = commands.add_parser("stage")
    stage.add_argument("s4", type=Path)
    stage.add_argument("out", type=Path)
    quick = commands.add_parser("quick")
    quick.add_argument("stage", type=Path)
    quick.add_argument("out", type=Path)
    for name in ("stored", "regenerate"):
        command = commands.add_parser(name)
        command.add_argument("s4", type=Path)
        command.add_argument("stage", type=Path)
        command.add_argument("out", type=Path)
        if name == "regenerate":
            command.add_argument("--case", default="B2-002")
            command.add_argument("--fresh-reference", action="store_true")
    args = parser.parse_args()
    if args.action == "extract":
        extract_supplement(args.kind, args.source, args.out)
    elif args.action == "stage":
        stage_protocol(args.s4, args.out)
    elif args.action == "quick":
        smoke(args.stage, args.out.resolve())
    elif args.action == "stored":
        stored(args.s4, args.stage, args.out)
    elif args.action == "regenerate":
        regenerate(args.s4, args.stage, args.out, args.case, args.fresh_reference)


if __name__ == "__main__":
    main()
