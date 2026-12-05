"""Reproduce the paper's RNA estimates from verified myeloid count caches."""

from __future__ import annotations

import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path

from anndata import AnnData
import numpy as np
import pandas as pd
from scipy import sparse

import pase


ROOT = Path(__file__).resolve().parents[2]
COHORTS = ("GSE234933", "GSE181919", "GSE310797")
PATIENT_TOL = 1e-10
INTERVAL_TOL = 1e-6


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def make_adata(folder, roster, genes):
    manifest = pd.read_csv(folder / "specimens.tsv", sep="\t", dtype={"specimen": str, "donor": str})
    selected = roster[["specimen", "donor"]].merge(manifest, on=["specimen", "donor"], validate="one_to_one")
    if len(selected) != len(roster) or not selected.donor.is_unique:
        raise ValueError(f"The selected specimens in {folder} do not match the paper's patient roster")
    matrices = []
    observations = []
    for specimen, donor, status in selected[["specimen", "donor", "status"]].itertuples(index=False, name=None):
        if status != "ok":
            continue
        sample = folder / specimen
        counts = sparse.load_npz(sample / "counts.npz").tocsr()
        symbols = pd.Index((sample / "genes.txt").read_text(encoding="utf-8").upper().splitlines())
        index = [np.flatnonzero(symbols == gene) for gene in genes]
        if any(len(positions) != 1 for positions in index):
            raise ValueError(f"Required genes are absent or ambiguous in {specimen}")
        library = np.asarray(counts.sum(axis=1, dtype=np.int64)).ravel()
        if np.any(library < 0) or np.any(library >= 2**53):
            raise ValueError(f"Invalid whole-library count in {specimen}")
        retained = library > 0
        depth = library[retained].astype(float)
        raw = counts[retained, :][:, [positions[0] for positions in index]].toarray()
        # Sum the full measured library before selecting the 16 model genes.
        matrices.append(np.log1p(raw * 10000.0 / depth[:, None]))
        observations.append(pd.DataFrame({"donor": donor, "log_depth": np.log1p(depth),
                                          "signature_detected": (raw[:, 1:] > 0).sum(axis=1) >= 2}))
    obs = pd.concat(observations, ignore_index=True)
    obs.index = obs.index.astype(str)
    return AnnData(np.vstack(matrices), obs=obs, var=pd.DataFrame(index=genes)), selected


def compare_patients(fit, expected, selected):
    actual = fit.patients[["patient_id", "n_complete", "design_rank", "r", "eligible", "reason"]].rename(
        columns={"patient_id": "donor", "n_complete": "api_complete_cells", "design_rank": "api_design_rank",
                 "r": "api_r", "eligible": "api_eligible", "reason": "api_reason"})
    compared = expected[["specimen", "donor", "n_complete", "design_rank", "r", "primary_eligible",
                         "primary_exclusion_reason"]].merge(actual, on="donor", how="outer", validate="one_to_one",
                                                           indicator=True)
    if not compared._merge.eq("both").all():
        raise ValueError("Patient roster differs between public API and the paper")
    compared = compared.drop(columns="_merge").merge(selected[["donor", "status"]], on="donor", validate="one_to_one")
    known = compared.n_complete.notna()
    np.testing.assert_array_equal(compared.loc[known, "n_complete"], compared.loc[known, "api_complete_cells"])
    np.testing.assert_array_equal(compared.primary_eligible, compared.api_eligible)
    eligible = compared.api_eligible
    np.testing.assert_array_equal(compared.loc[eligible, "design_rank"], compared.loc[eligible, "api_design_rank"])
    np.testing.assert_allclose(compared.loc[eligible, "api_r"], compared.loc[eligible, "r"], rtol=0, atol=PATIENT_TOL)
    compared["r_difference_eligible_only"] = (compared.api_r - compared.r).where(eligible)
    compared["source_status"] = compared.pop("status")
    return compared


def compare_summary(fit, expected, cohort, analysis, aggregate):
    ref_method = "equal_t" if aggregate == "equal" else "reml_hksj"
    reference = expected.loc[cohort, analysis, ref_method]
    actual = fit.summary().iloc[0]
    if actual.status != "reported" or actual.n_patients_eligible != reference.eligible:
        raise ValueError(f"Different cohort inference availability or eligibility for {cohort}/{analysis}/{aggregate}")
    wanted = reference[["estimate", "low", "high"]].astype(float).to_numpy()
    estimated = actual[["estimate", "ci_low", "ci_high"]].astype(float).to_numpy()
    tolerance = PATIENT_TOL if aggregate == "equal" else INTERVAL_TOL
    np.testing.assert_allclose(estimated, wanted, rtol=0, atol=tolerance)
    return {"cohort": cohort, "analysis": analysis, "aggregate": aggregate,
            "attempted": int(reference.attempted), "eligible": int(reference.eligible),
            "estimate": estimated[0], "ci_low": estimated[1], "ci_high": estimated[2],
            "paper_estimate": wanted[0], "paper_ci_low": wanted[1], "paper_ci_high": wanted[2],
            "max_abs_difference": float(np.abs(estimated - wanted).max())}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, required=True, help="Count cache created by the verified RNA extractor")
    cli.add_argument("--out", type=Path, required=True, help="Directory for API agreement reports")
    cli.add_argument("--cohorts", nargs="+", choices=COHORTS, default=list(COHORTS))
    cli.add_argument("--expected", type=Path, default=ROOT / "current_figures/inputs/Figure2_patient_cells_all_attempted.csv")
    args = cli.parse_args()
    if len(set(args.cohorts)) != len(args.cohorts):
        cli.error("Each cohort may be requested once")
    package = version("pase-framework")
    if package != "1.2.0":
        raise ValueError(f"Install pase-framework 1.2.0 in a fresh environment. Found {package}.")
    signature_path = ROOT / "workflows/rna/signature/spp1_tam_genes.txt"
    genes = signature_path.read_text(encoding="utf-8").splitlines()
    if len(genes) != 15 or len(set(genes)) != 15 or "LILRB4" in genes:
        raise ValueError("Invalid paper signature")
    roster = pd.read_csv(args.expected)
    cohort_path = ROOT / "data/biology/cohort_estimates.tsv"
    estimates = pd.read_csv(cohort_path, sep="\t").set_index(["cohort", "analysis", "method"])
    if not estimates.index.is_unique:
        raise ValueError("Expected a single archived estimate per cohort, analysis and method")
    patient_tables, cohort_rows, gated_differences = [], [], []
    for cohort in args.cohorts:
        ref = roster.loc[roster.cohort.eq(cohort)]
        adata, selected = make_adata(args.cache / cohort, ref, ["LILRB4", *genes])
        options = dict(anchor="LILRB4", target=genes, patient_key="donor", covariates=["log_depth"],
                       patient_ids=selected.donor.tolist(), min_cells=30)
        primary_equal = pase.associate(adata, aggregate="equal", **options)
        primary_re = pase.associate(adata, aggregate="re_hksj", **options)
        gated_equal = pase.associate(adata, cell_mask="signature_detected", aggregate="equal", **options)
        gated_re = pase.associate(adata, cell_mask="signature_detected", aggregate="re_hksj", **options)
        legacy = pase.associate(adata, cell_mask="signature_detected", aggregate="equal",
                                standardize_before_mask=False, **options)
        patient_tables.append(compare_patients(primary_equal, ref, selected).assign(cohort=cohort))
        for label, aggregate, fit in [("primary", "equal", primary_equal), ("primary", "re_hksj", primary_re),
                                      ("detection_gate", "equal", gated_equal), ("detection_gate", "re_hksj", gated_re)]:
            cohort_rows.append(compare_summary(fit, estimates, cohort, label, aggregate))
        joint = gated_equal.patients.loc[gated_equal.patients.eligible, ["patient_id", "r"]].merge(
            legacy.patients.loc[legacy.patients.eligible, ["patient_id", "r"]], on="patient_id",
            suffixes=("_before_mask", "_after_mask"), validate="one_to_one")
        joint["after_minus_before"] = joint.r_after_mask - joint.r_before_mask
        gated_differences.append(joint.assign(cohort=cohort))

    args.out.mkdir(parents=True, exist_ok=True)
    patients = pd.concat(patient_tables, ignore_index=True)
    cohorts = pd.DataFrame(cohort_rows)
    for filename, frame in (("patient_comparison.tsv", patients), ("cohort_summary.tsv", cohorts),
                            ("gated_agreement.tsv", pd.concat(gated_differences, ignore_index=True))):
        frame.to_csv(args.out / filename, sep="\t", index=False, na_rep="NA", lineterminator="\n")
    report = {
        "status": "verified", "pase_framework": package, "cohorts": args.cohorts,
        "attempted_patients": len(patients), "eligible_primary_patients": int(patients.api_eligible.sum()),
        "cohort_estimates_and_intervals_checked": len(cohort_rows),
        "max_patient_r_absolute_difference": float(patients.r_difference_eligible_only.abs().max()),
        "max_cohort_absolute_difference": float(cohorts.max_abs_difference.max()),
        "absolute_tolerances": {"patient_r_and_equal_summary": PATIENT_TOL, "reml_hksj_summary": INTERVAL_TOL},
        "references_sha256": {"primary_patient_roster": sha256(args.expected),
                              "cohort_estimates": sha256(cohort_path), "signature": sha256(signature_path)},
        "specimen_manifest_sha256": {cohort: sha256(args.cache / cohort / "specimens.tsv") for cohort in args.cohorts},
    }
    (args.out / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
