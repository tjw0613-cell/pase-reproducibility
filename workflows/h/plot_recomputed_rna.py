"""Draw a check figure directly from the refitted primary RNA results."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rna_output", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    patients = pd.read_csv(args.rna_output / "association/patient_effects.tsv", sep="\t")
    means = pd.read_csv(args.rna_output / "association/cohort_estimates.tsv", sep="\t")
    patients = patients.loc[patients.analysis.eq("primary")]
    means = means.loc[means.analysis.eq("primary") & means.method.eq("equal_t")].set_index("cohort")
    fig, ax = plt.subplots(figsize=(7.0, 3.1), layout="constrained")
    labels = []
    for y, (cohort, group) in enumerate(patients.groupby("cohort", sort=False)):
        observed = group.loc[group.status.eq("ok")].sort_values("r")
        stat = means.loc[cohort]
        if len(observed) != stat.eligible or len(group) != stat.attempted:
            raise ValueError(f"Refitted patient and summary tables disagree for {cohort}")
        offsets = np.resize([0.0, 0.06, -0.06, 0.11, -0.11], len(observed))
        ax.scatter(observed.r, y + 0.22 + offsets, s=13, color="#657886", alpha=0.70)
        ax.errorbar(stat.estimate, y - 0.16, xerr=[[stat.estimate-stat.low], [stat.high-stat.estimate]],
                    color="#0072B2", marker="o", ms=5, capsize=3)
        labels.append(f"{cohort} ({int(stat.eligible)}/{int(stat.attempted)})")
    ax.axvline(0, ls="--", lw=0.9, color="#465362", zorder=0)
    ax.set_yticks(range(len(labels)), labels)
    ax.set_ylim(len(labels) - 0.55, -0.45)
    ax.set_xlabel("Depth-adjusted within-patient correlation")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    args.out.mkdir(parents=True, exist_ok=False)
    fig.savefig(args.out / "refitted_primary_rna.pdf")
    fig.savefig(args.out / "refitted_primary_rna.png", dpi=300)
    (args.out / "caption.txt").write_text("Primary RNA correlations recomputed from GEO. Grey points show eligible "
        "patients. Blue points show equal-patient means and t intervals. Cohort labels give eligible and attempted counts.\n",
        encoding="utf-8")


if __name__ == "__main__":
    main()
