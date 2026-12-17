"""Rebuild the B2 design-specific planning tables from the formal S4 report."""

from argparse import ArgumentParser
import csv
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from math import sqrt
from pathlib import Path


S4_REPORT = Path("B_intervals/reports/cohort_metrics.csv")
METHODS = ("equal_t", "reml_hksj")
SHAPES = ("skewed", "trimodal", "heavy_t3")
PROFILES = ("equal_shallow", "two_yield_states", "discrete_long_tail")
ATTEMPTED_J = (4, 6, 8, 12, 19, 20, 40)
RULES = ("all_attempts", "floor_6", "v1_1_reported_narrow", "v1_1_reported_wide")
DISPLAY = (("equal_shallow", 8), ("equal_shallow", 12), ("two_yield_states", 6), ("two_yield_states", 12))
PRIMARY_METRICS = ("conditional_coverage", "reportability", "joint_coverage", "report_and_width_le_0_2")
N_COHORTS = 4000
Z95 = 1.959963984540054


def require(condition, message):
    if not condition:
        raise ValueError(message)


def recover_count(rate, denominator, label):
    """Check a stored proportion against its integer count at this denominator."""
    if denominator == 0:
        require(not rate, f"{label}: unexpected rate for zero denominator")
        return 0
    require(bool(rate), f"{label}: rate is missing for a positive denominator")
    proportion = Decimal(rate)
    require(proportion.is_finite() and 0 <= proportion <= 1, f"{label}: invalid rate {rate!r}")
    estimated = proportion * denominator
    rounded = estimated.to_integral_value(rounding=ROUND_HALF_UP)
    require(abs(rounded - estimated) <= Decimal("1e-8"), f"{label}: rate is inconsistent with its denominator")
    return int(rounded)


def metrics(numerator, denominator):
    """One standard binomial MCSE and pointwise 95% Wilson interval per condition."""
    require(0 <= numerator <= denominator, f"Invalid event count {numerator}/{denominator}")
    if denominator == 0:
        return (numerator, denominator, "", "", "", "")
    p = numerator / denominator
    mcse = sqrt(p * (1 - p) / denominator)
    z2 = Z95 * Z95
    scale = 1 + z2 / denominator
    center = (p + z2 / (2 * denominator)) / scale
    halfwidth = Z95 * sqrt(p * (1 - p) / denominator + z2 / (4 * denominator * denominator)) / scale
    return (numerator, denominator, p, mcse, max(0.0, center - halfwidth), min(1.0, center + halfwidth))


def load_cases(source):
    by_case = {}
    design = {}
    with source.open(encoding="utf-8-sig", newline="") as handle:
        records = csv.DictReader(handle)
        fields = {"id", "stage", "method", "rule", "j", "profile", "shape", "signed", "attempts", "intervals",
                  "covered", "zero_excluded", "coverage", "availability", "v1_1_width_warned"}
        require(fields <= set(records.fieldnames or ()), "Missing required columns in the S4 cohort report")
        for row in records:
            method, rule = row["method"], row["rule"]
            if row["stage"] != "b2" or method not in METHODS or rule not in RULES:
                continue
            case = row["id"]
            require(row["signed"] in {"True", "False"}, f"{case}: invalid signed flag")
            meta = (int(row["j"]), row["profile"], row["shape"], row["signed"] == "True")
            require(design.setdefault(case, meta) == meta, f"{case}: inconsistent design metadata")
            require((case, method, rule) not in by_case, f"{case}: duplicate {method}/{rule} row")
            by_case[case, method, rule] = row
    expected = set(product(ATTEMPTED_J, PROFILES, SHAPES, (False, True)))
    require(set(design.values()) == expected and len(design) == len(expected), "B2 condition grid is incomplete or duplicated")
    require(len(by_case) == len(expected) * len(METHODS) * len(RULES), "B2 reports are incomplete")
    return by_case, design


def build_conditions(by_case, design):
    conditions = []
    for case in sorted(design):
        j, profile, shape, signed = design[case]
        for method in METHODS:
            unfiltered, floor, narrow, wide = (by_case[case, method, rule] for rule in RULES)
            label = f"{case}/{method}"
            attempted = int(unfiltered["attempts"])
            eligible_attempts = int(floor["attempts"])
            reported = int(floor["intervals"])
            covered = int(floor["covered"])
            zero_exclusions = int(floor["zero_excluded"])
            narrow_count = int(narrow["intervals"])
            wide_count = int(wide["intervals"])
            narrow_covered = int(narrow["covered"])
            wide_covered = int(wide["covered"])
            require(0 <= covered <= reported <= eligible_attempts <= attempted == N_COHORTS,
                    f"{label}: inconsistent attempted, eligible or reported counts")
            require(0 <= zero_exclusions <= reported, f"{label}: inconsistent zero-exclusion count")
            require(j >= 6 or eligible_attempts == 0, f"{label}: eligible count exceeds attempted patient size")
            require(int(narrow["attempts"]) == narrow_count and int(wide["attempts"]) == wide_count,
                    f"{label}: width rows include intervals unavailable for reporting")
            require(0 <= narrow_covered <= narrow_count and 0 <= wide_covered <= wide_count and
                    narrow_count + wide_count == reported and narrow_covered + wide_covered == covered,
                    f"{label}: width strata fail to partition the reporting and coverage counts")
            require(recover_count(floor["v1_1_width_warned"], reported, label) == wide_count,
                    f"{label}: width count disagrees with the stored v1.1 warning proportion")
            require(recover_count(floor["coverage"], reported, label) == covered,
                    f"{label}: reported coverage disagrees with the stored proportion")
            require(recover_count(floor["availability"], eligible_attempts, label) == reported,
                    f"{label}: numerator disagrees with the stored floor-restricted availability")

            events = {
                "conditional_coverage": (covered, reported),
                "reportability": (reported, attempted),
                "joint_coverage": (covered, attempted),
                "report_and_width_le_0_2": (narrow_count, attempted),
                "report_cover_and_width_le_0_2": (narrow_covered, attempted),
                "coverage_given_width_le_0_2": (narrow_covered, narrow_count),
                "coverage_given_width_gt_0_2": (wide_covered, wide_count),
                "signed_zero_exclusion_all_attempts": (zero_exclusions, attempted) if signed else (0, 0),
                "signed_zero_exclusion_floor_eligible": (zero_exclusions, eligible_attempts) if signed else (0, 0),
            }
            row = {"id": case, "method": method, "attempted_patients": j, "profile": profile, "shape": shape,
                   "signed": signed, "attempted_cohorts": attempted, "floor_eligible_cohorts": eligible_attempts}
            for key, counts in events.items():
                fields = ("events", "denominator", "rate", "mcse", "wilson95_low", "wilson95_high")
                row.update({f"{key}_{name}": value for name, value in zip(fields, metrics(*counts), strict=True)})
            conditions.append(row)
    return conditions


def ratio(row, metric):
    return Fraction(row[f"{metric}_events"], row[f"{metric}_denominator"])


def percent(value):
    exactly = Decimal(100 * value.numerator) / Decimal(value.denominator)
    return f"{exactly.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}%"


def summarize(conditions):
    by_design = []
    lookup = {}
    for method, profile, j in product(METHODS, PROFILES, ATTEMPTED_J):
        rows = [r for r in conditions if (r["method"], r["profile"], r["attempted_patients"]) == (method, profile, j)]
        require(len(rows) == 6, f"Incomplete B2 design stratum at {method}/{profile}/{j}")
        summary = {"method": method, "profile": profile, "attempted_patients": j,
                   "conditions": len(rows), "attempted_cohorts_per_condition": N_COHORTS}
        for metric in (*PRIMARY_METRICS, "report_cover_and_width_le_0_2", "signed_zero_exclusion_all_attempts"):
            available = [row for row in rows if row[f"{metric}_denominator"]]
            lo = min(available, key=lambda row: ratio(row, metric), default=None)
            hi = max(available, key=lambda row: ratio(row, metric), default=None)
            for side, extreme in (("min", lo), ("max", hi)):
                summary[f"{metric}_{side}_case"] = extreme["id"] if extreme else ""
                for field in ("events", "denominator", "rate", "mcse", "wilson95_low", "wilson95_high"):
                    summary[f"{metric}_{side}_{field}"] = extreme[f"{metric}_{field}"] if extreme else ""
        lookup[method, profile, j] = summary
        by_design.append(summary)

    display = []
    for profile, j in DISPLAY:
        row = lookup["equal_t", profile, j]
        shown = {field: row[field] for field in ("method", "profile", "attempted_patients", "conditions",
                                                "attempted_cohorts_per_condition")}
        for metric in PRIMARY_METRICS:
            lo, hi = (Fraction(row[f"{metric}_{side}_events"], row[f"{metric}_{side}_denominator"])
                      for side in ("min", "max"))
            shown[f"{metric}_range"] = percent(lo) if lo == hi else f"{percent(lo)}–{percent(hi)}"
        display.append(shown)
    return by_design, display


def save_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: f"{value:.12g}" if isinstance(value, float) else value for key, value in row.items()})


def main():
    parser = ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--source", type=Path, help="B2 cohort_metrics.csv from Supplementary Data S4")
    inputs.add_argument("--s4", type=Path, help=f"Extracted Supplementary Data S4 containing {S4_REPORT}")
    parser.add_argument("--out", type=Path, required=True, help="Directory for TSVs and validation receipt")
    args = parser.parse_args()
    source = args.source if args.source is not None else args.s4 / S4_REPORT
    cases, design = load_cases(source)
    conditions = build_conditions(cases, design)
    summary, display = summarize(conditions)
    args.out.mkdir(parents=True, exist_ok=True)
    save_table(args.out / "B2_planning_by_condition.tsv", conditions)
    save_table(args.out / "B2_planning_by_design.tsv", summary)
    save_table(args.out / "B2_planning_display.tsv", display)
    receipt = {
        "source": S4_REPORT.as_posix(),
        "source_sha256": sha256(source.read_bytes()).hexdigest(),
        "conditions": len(design),
        "methods": list(METHODS),
        "attempted_cohorts_per_condition": N_COHORTS,
        "reporting_floor_contributors": 6,
        "eligible_rule": "floor_6; its attempts column is restricted to cohorts reaching the floor",
        "denominators": "all attempts for probabilities of reporting, reporting with narrow width, and reporting and covering; reported intervals for conditional coverage",
        "width_rule": "v1_1_reported_narrow, computed with original fully finite interval limits before arithmetic support intersection; inclusive full width <= 0.2",
        "width_counts_check": "narrow and wide rows partition exact interval and coverage counts, and agree with the nearest integer reconstructed from floor_6 v1_1_width_warned multiplied by reported intervals",
        "uncertainty": "binomial MCSE and pointwise 95% Wilson intervals per condition and its corresponding denominator",
        "design_summary": "minima and maxima over six fixed B2 cells per profile and attempted patient count, with separate method-specific targets",
        "display_selection": "the four design examples were selected after B2 for illustration",
        "display_rows": len(display),
    }
    (args.out / "B2_planning_verification.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
