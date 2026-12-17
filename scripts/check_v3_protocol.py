"""Run the eight public v3 protocol checks with no manuscript supplements."""
import argparse
from pathlib import Path
import sys
import tempfile
from urllib.request import Request, urlopen
import shutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from workflows.v3 import workflow_steps as steps

DOI = "10.5281/zenodo.24979657"
URL = f"https://zenodo.org/records/24979657/files/{steps.PROTOCOL_NAME}?download=1"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Use a local copy instead of downloading the public ZIP")
    parser.add_argument("--output", type=Path, default=Path("outputs/protocol_v3"))
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error("Choose an unused --output directory to keep earlier checks intact.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "work"
        stage.mkdir()
        archive = stage / steps.PROTOCOL_NAME
        if args.archive:
            shutil.copyfile(args.archive, archive)
        else:
            request = Request(URL, headers={"User-Agent": "PASE-workflow/3.0.0"})
            with urlopen(request, timeout=90) as stream, archive.open("xb") as f:
                shutil.copyfileobj(stream, f)
        if steps.digest(archive) != steps.PROTOCOL_SHA:
            raise ValueError("Wrong protocol SHA-256. No archived code was run.")
        count = steps.extract_archive(archive, stage / "Protocol_v3/protocol", "freeze_manifest.json")
        if count != 83:
            raise ValueError("The frozen v3 inventory should contain 83 verified files.")
        steps.write_json(stage / "protocol_receipt.json", {
            "version": "3.0", "doi": DOI, "archive_sha256": steps.PROTOCOL_SHA,
            "verified_file_count": count, "source": "local copy" if args.archive else URL,
            "verification_mode": "public protocol reproduction",
        })
        try:
            steps.smoke(stage, stage / "checks")
        except Exception:
            for log in sorted((stage / "checks").glob("*.log")):
                print(log.name, log.read_text(encoding="utf-8", errors="replace")[-800:], file=sys.stderr)
            raise
        stage.rename(output)
    print(f"Verified {count} protocol files and ran eight checks. See {output / 'checks/verification.json'}")


if __name__ == "__main__":
    main()
