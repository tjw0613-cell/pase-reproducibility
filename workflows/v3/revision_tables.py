"""Rebuild the revision tables and Figure S10 from authenticated study archives."""
from pathlib import Path
from hashlib import file_digest
import json
import subprocess
import sys

import pandas as pd

from workflow_steps import SUPPLEMENTS


def run(script, *args):
    subprocess.run([sys.executable, "-B", str(script), *map(str, args)], check=True)


def main():
    source, staged, target = map(Path, sys.argv[1:])
    target.mkdir(exist_ok=True, parents=True)
    inputs = {}
    for item in ("S3", "S4", "S6", "S7", "S8"):
        with (source / f"Supplementary_Data_{item}.zip").open("rb") as stream:
            actual = file_digest(stream, "sha256").hexdigest()
        if actual != SUPPLEMENTS[item]:
            raise ValueError(f"Unexpected {item} ZIP. Use the eight companion archives from the same submission.")
        inputs[item] = actual
    run(staged / "S3/Reproduce/verify.py")
    revision = staged / "S6/Revision_tables"
    run(revision / "rebuild_tables.py", "--data", source, "--verify")
    planning = staged / "S6/Planning"
    run(planning / "verify_designs.py", source, target / "Planning")
    checked = {}
    for name in sorted(planning.glob("*.tsv")):
        def read(path):
            return pd.read_csv(path, sep="\t", float_precision="round_trip")
        generated = read(target / "Planning" / name.name)
        pd.testing.assert_frame_equal(read(name), generated, check_exact=False, atol=1e-14, rtol=1e-11)
        checked[name.name] = len(generated)
    if len(checked) != 6:
        raise ValueError("Unexpected planning file inventory")
    run(Path(__file__).with_name("rebuild_S10.py"), "--data", source, "--out", target / "S10")
    (target / "verification.json").write_text(json.dumps({
        "status": "matched",
        "input_sha256": inputs,
        "scope": "Stored S3 checks, S6 aggregate tables, planning from saved state descriptors and Figure S10",
        "planning_data_rows": checked,
        "planning_atol": 1e-14, "planning_rtol": 1e-11,
        "revision_tables": sorted(p.name for p in revision.glob("*.tsv") if p.name != "Timing_inputs.tsv"),
        "figure": "S10/Figure_S10.pdf",
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

