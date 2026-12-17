"""Verify the tagged source inventory and optional external revision inputs."""
import argparse
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def check(path, expected):
    if not path.is_file():
        raise SystemExit(f"Missing required file: {path}")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise SystemExit(f"SHA-256 mismatch: {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--supplements", type=Path, help="Folder with the five original ZIPs")
    args = parser.parse_args()
    rows = (ROOT / "RELEASE_SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    seen = set()
    for row in rows:
        expected, file = row.split("  ", 1)
        path = (ROOT / file).resolve()
        if path in seen or not path.is_relative_to(ROOT):
            raise SystemExit(f"Invalid release inventory: {file}")
        check(path, expected)
        seen.add(path)
    if not {ROOT / x for x in ("Snakefile", "environment.lock", "workflows/v3/workflow_steps.py")} <= seen:
        raise SystemExit("Incomplete workflow inventory")
    print(f"Verified {len(seen)} release files.")
    if args.supplements:
        sys.path.insert(0, str(ROOT))
        from workflows.v3.workflow_steps import SUPPLEMENTS
        for key in ("S3", "S4", "S6", "S7", "S8"):
            check(args.supplements / f"Supplementary_Data_{key}.zip", SUPPLEMENTS[key])
        print("Verified S3, S4, S6, S7 and S8.")


if __name__ == "__main__":
    main()
