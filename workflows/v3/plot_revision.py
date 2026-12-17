"""Regenerate Figure 5E–F and Figure 7 from verified saved analysis tables."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.ticker import NullLocator
import numpy as np
import pandas as pd


REPO = Path(__file__).resolve().parents[2]
COHORTS = ("GSE234933", "GSE181919", "GSE310797")
ORDER = ("Pooled only", "PASE only", "Both", "Neither")
COLORS = ("#B95837", "#28679A", "#93ADA4", "#E4E7E9")
ORANGE, BLUE = COLORS[:2]
INK = "#26292B"
POOL_FIELDS = ("estimate", "low", "high", "pi_low", "pi_high", "tau2", "I2_percent")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_table(path):
    return pd.read_csv(path, sep="\t", encoding="utf-8-sig", float_precision="round_trip")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, problem):
    if not condition:
        raise ValueError(problem)


def benjamini_hochberg(values):
    p = np.asarray(values, dtype=float)
    require(np.isfinite(p).all() and ((0 <= p) & (p <= 1)).all(), "Invalid scan p value")
    order = np.argsort(p, kind="stable")
    scaled = p[order] * len(p) / np.arange(1, len(p) + 1)
    corrected = np.empty_like(scaled)
    corrected[order] = np.minimum(1, np.minimum.accumulate(scaled[::-1])[::-1])
    return corrected


def verify_manifest(root, manifest, members):
    for name in members:
        path = root / name
        expected = manifest[name]
        require(path.stat().st_size == expected["bytes"] and digest(path) == expected["sha256"],
                f"Source manifest mismatch: {name}")


def load_scan(supplements):
    scan = supplements / "S3/C_empirical/scan"
    checkpoint = supplements / "S6/figure_scan"
    paths = [scan / name for name in ("discordance.tsv", "plot_case_selection.tsv",
                                     "discordant_pair_influence.tsv", "leave_one_donor_out.tsv")]
    paths.extend(scan / f"{cohort}_pairs.tsv" for cohort in COHORTS)
    manifest_path = supplements / "S3/SOURCE_SHA256.json"
    verify_manifest(supplements / "S3", read_json(manifest_path),
                    (path.relative_to(supplements / "S3").as_posix() for path in paths))

    previous = read_table(paths[0]).query('comparator == "pooled"').set_index("cohort")
    rows = []
    for cohort, path in zip(COHORTS, paths[4:], strict=True):
        pairs = read_table(path)
        require(len(pairs) == pairs.pair.nunique() == 4560 and pairs.cohort.eq(cohort).all(),
                f"Unexpected pair ledger for {cohort}")
        usable = pairs.pase_status.eq("ok") & pairs.pooled_status.eq("ok")
        require(usable.all(), f"Unexpected non-evaluable pair in {cohort}")
        pooled_q, pase_q = (benjamini_hochberg(pairs[name]) for name in ("pooled_p", "pase_p"))
        np.testing.assert_allclose(pooled_q, pairs.pooled_q, rtol=1e-12, atol=1e-14)
        np.testing.assert_allclose(pase_q, pairs.pase_q, rtol=1e-12, atol=1e-14)
        pooled, pase = pooled_q <= .05, pase_q <= .05
        both = pooled & pase
        counts = [int(v.sum()) for v in (pooled & ~pase, ~pooled & pase, both, ~pooled & ~pase)]
        np.testing.assert_array_equal(counts, previous.loc[cohort, (
            "comparator_only", "pase_only", "both", "neither")].to_numpy())
        same_sign = np.sign(pairs.pooled_estimate) == np.sign(pairs.pase_estimate)
        rows.append({"cohort": cohort, "attempted_pairs": len(pairs), "paired_usable": int(usable.sum()),
                     **dict(zip(ORDER, counts, strict=True)), "both_same_coefficient_sign": int((both & same_sign).sum()),
                     "both_opposite_coefficient_sign": int((both & ~same_sign).sum())})
    result = pd.DataFrame(rows)

    example = read_table(paths[1]).iloc[0]
    influence = read_table(paths[2]).query('discordance == "pooled_only"')
    reduction = influence.gap_before - influence.gap_after_omitting_largest
    winner = influence.loc[reduction.idxmax()]
    require((winner.cohort, winner.pair) == (example.cohort, example.pair) == ("GSE310797", "IFITM2|ISG15"),
            "Archived Figure 5F example does not match the recorded selection rule")
    ledger = read_table(paths[3])
    patients = ledger[(ledger.cohort == example.cohort) & (ledger.pair == example.pair)]
    patients = patients.sort_values("omit_cells").reset_index(drop=True)
    require(patients.omit_donor.nunique() == len(patients) == int(example.n_patients) == 15,
            "Unexpected Figure 5F patient roster")
    require(patients.omit_cells.sum() == int(example.n_cells) == 10415, "Incorrect Figure 5F cell count")
    np.testing.assert_allclose(patients.patient_partial_r.mean(), example.pase_estimate, rtol=1e-12)
    np.testing.assert_allclose(patients.cell_share.sum(), 1, rtol=1e-12)
    np.testing.assert_allclose(patients.pase_weight, 1 / len(patients), rtol=1e-12)
    largest = patients.iloc[-1]
    require(largest.omit_donor == example.largest_donor == "PT16", "Incorrect highest-yield patient")
    np.testing.assert_allclose(abs(largest.deleted_pooled_r - largest.deleted_pase_r),
                               example.gap_after_omitting_largest, rtol=1e-12)
    scan_saved, patients_saved = (checkpoint / name for name in (
        "Figure_5E_scan_source.tsv", "Figure_5F_patient_source.tsv"))
    pd.testing.assert_frame_equal(result, read_table(scan_saved))
    pd.testing.assert_frame_equal(patients, read_table(patients_saved), check_exact=False, rtol=1e-12, atol=1e-14)
    return result, patients, example, largest, [*paths, manifest_path, scan_saved, patients_saved]


def load_forest(supplements, repo):
    members = ("data/biology/cohort_estimates.tsv", "data/biology/pooled.tsv", "workflows/rna/synthesis/pool.py",
               "workflows/rna/analysis/vendor/pase_weighted.py")
    manifest_path = repo / "source_manifest.json"
    manifest = {r["path"]: r for r in read_json(manifest_path)["files"]}
    verify_manifest(repo, manifest, members)
    estimates, pooling, implementation, _ = (repo / name for name in members)
    sys.path.insert(0, str(implementation.parent))
    from pool import synthesise

    archived = read_table(pooling).set_index("method")
    cohort_rows = read_table(estimates).query('analysis == "primary"')
    name = "figures/Table2_dispersion_and_weights.tsv"
    s3 = supplements / "S3"
    verify_manifest(s3, read_json(s3 / "SOURCE_SHA256.json"), [name])
    checkpoint = s3 / name
    check = read_table(checkpoint).set_index("cohort").loc[list(COHORTS)]
    panels = []
    for method in ("equal_t", "reml_hksj"):
        rows = cohort_rows[cohort_rows.method == method].set_index("cohort").loc[list(COHORTS)].reset_index()
        np.testing.assert_array_equal(rows.eligible, check.j)
        fisher = method == "reml_hksj"
        if fisher:
            np.testing.assert_allclose(rows.tau2_z, check.tau2_z, rtol=1e-12, atol=1e-14)
        combined, weights = synthesise(rows.estimate_z if fisher else rows.estimate, rows.se, fisher)
        np.testing.assert_allclose([combined[k] for k in POOL_FIELDS], archived.loc[method, list(POOL_FIELDS)].astype(float),
                                   rtol=1e-7, atol=1e-10, err_msg=f"Archived synthesis mismatch: {method}")
        panels.append((method, rows, combined, weights))
    return panels, [repo / name for name in members] + [manifest_path], checkpoint


def save(fig, out, stem):
    paths = [out / f"{stem}.{ext}" for ext in ("pdf", "svg")]
    fig.savefig(paths[0], metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(paths[1], metadata={"Date": None})
    plt.close(fig)
    return paths


def draw_scan(out, scan, patients, example, largest):
    fig = plt.figure(figsize=(180 / 25.4, 66 / 25.4), facecolor="white")
    grid = fig.add_gridspec(1, 2, width_ratios=(1.34, 1.10), left=.133, right=.986,
                            top=.838, bottom=.313, wspace=.37)
    ax, bx = [fig.add_subplot(grid[0, i]) for i in range(2)]
    for axes, letter, title in ((ax, "E", "Gene-pair calls"), (bx, "F", "IFITM2–ISG15 in GSE310797")):
        axes.text(-.12, 1.11, letter, transform=axes.transAxes, fontsize=10, fontweight="bold")
        axes.set_title(title, loc="left", fontsize=9, fontweight="bold", pad=8)
    values = scan[list(ORDER)].to_numpy() * 100 / scan.paired_usable.to_numpy()[:, None]
    y = np.arange(len(scan))
    left = np.zeros(len(y))
    for i, (name, color) in enumerate(zip(ORDER, COLORS, strict=True)):
        ax.barh(y, values[:, i], left=left, color=color, label=name, height=.54, edgecolor="white", linewidth=.52)
        if i == 0:
            for k, fraction in enumerate(values[:, i]):
                ax.text(fraction / 2, k, f"{fraction:.1f}", ha="center", va="center", color="white", fontweight="bold")
        left += values[:, i]
    ax.set_yticks(y, scan.cohort)
    ax.set_ylim(2.66, -.66)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Gene pairs (%)", labelpad=3)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=4)
    labels = [matplotlib.patches.Patch(facecolor=c, edgecolor="none", label=n) for c, n in zip(COLORS, ORDER)]
    ax.legend(handles=labels, ncol=4, loc="upper center", bbox_to_anchor=(.5, -.34), handlelength=1,
              handleheight=.72, handletextpad=.46, columnspacing=.98, fontsize=6.8)

    other = patients[patients.omit_donor != largest.omit_donor]
    bx.axhline(0, color="#8A9297", ls=(0, (2, 2)), lw=.68, zorder=1)
    bx.axhline(example.pase_estimate, color=BLUE, ls=(0, (4, 2)), lw=.85, zorder=2)
    bx.scatter(other.omit_cells, other.patient_partial_r, s=18, color=BLUE, edgecolor="white", linewidth=.48, zorder=3)
    bx.scatter([largest.omit_cells], [largest.patient_partial_r], marker="D", s=30, color=ORANGE,
               edgecolor="white", linewidth=.58, zorder=4)
    bx.annotate(f"{largest.omit_donor} ({largest.omit_cells:,} cells)", (largest.omit_cells, largest.patient_partial_r),
                xytext=(-6, -2), textcoords="offset points", ha="right", va="center", color=ORANGE, fontsize=7.1)
    bx.text(.02, example.pase_estimate + .025, "Equal-patient mean", transform=bx.get_yaxis_transform(),
            fontsize=6.5, color=BLUE, bbox={"facecolor": "white", "edgecolor": "none", "pad": .55})
    bx.set_xscale("log")
    bx.set_xlim(85, 2500)
    bx.set_ylim(-.19, .495)
    ticks = [100, 250, 500, 1000, 2000]
    bx.xaxis.set_minor_locator(NullLocator())
    bx.set_xticks(ticks, [f"{n:,}" for n in ticks])
    bx.set_yticks([-.1, 0, .1, .2, .3, .4])
    bx.set_xlabel("Cells per patient (log scale)", labelpad=3)
    bx.set_ylabel("Depth-adjusted patient r", labelpad=3)
    return save(fig, out, "Fig5_E_F")


def f3(number):
    return f"{number:.3f}".replace("-", "−")


def interval_label(estimate, lower, upper):
    return f"{f3(estimate)} ({f3(lower)} to {f3(upper)})"


def draw_forest(out, panels):
    fig = plt.figure(figsize=(7.1, 4.15), facecolor="white")
    grid = fig.add_gridspec(2, 2, width_ratios=(2.6, 1.45), hspace=.62, wspace=.07,
                            left=.22, right=.975, bottom=.13, top=.9)
    for i, ((method, rows, combined, weights), color) in enumerate(zip(panels, ("#0072B2", "#D55E00"), strict=True)):
        ax, column = [fig.add_subplot(grid[i, c]) for c in range(2)]
        y = [3.9, 2.98, 2.06]
        ax.set_xlim(-.23, .23)
        ax.set_ylim(-.85, 5.)
        ax.axvline(0, color="#A3ACB5", lw=.8, ls=(0, (3, 3)), zorder=1)
        ax.set_yticks([*y, .9, 0], [*[f"{r.cohort}   {r.eligible}/{r.attempted}" for r in rows.itertuples()],
                                     "Combined", "95% prediction interval"])
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0, pad=6)
        ax.set_title("Equal-patient means" if method == "equal_t" else "Fisher random-effects means",
                     loc="left", fontsize=9, weight="bold", pad=4)
        ticks = (-.20, -.10, 0, .10, .20)
        ax.set_xticks(ticks, [f"{x:.2f}".replace("-", "−") for x in ticks])
        fig.text(.035, ax.get_position().y1 + .015, "AB"[i], fontsize=10,
                 fontweight="bold", color="black", va="bottom")
        if i == 1:
            ax.set_xlabel("Correlation", labelpad=3)
        column.set_xlim(0, 1)
        column.set_ylim(-.85, 5.)
        column.axis("off")
        column.text(0, 4.78, "Estimate (95% CI)", va="center", weight="bold")
        column.text(.99, 4.78, "Weight", ha="right", va="center", weight="bold")
        for level, row, weight in zip(y, rows.itertuples(), weights, strict=True):
            ax.plot([row.low, row.high], [level, level], color=color, lw=1.1, solid_capstyle="round")
            ax.scatter([row.estimate], [level], marker="o" if i == 0 else "s", s=23 + 82 * weight, color=color, zorder=3)
            column.text(0, level, interval_label(row.estimate, row.low, row.high), va="center", fontsize=7.5)
            column.text(.99, level, f"{weight:.1%}", va="center", ha="right", fontsize=7.5)
        ax.axhline(1.47, color="#D8DFE5", lw=.7)
        estimate, lower, upper = (combined[key] for key in ("estimate", "low", "high"))
        ax.add_patch(Polygon([(lower, .9), (estimate, 1.13), (upper, .9), (estimate, .67)],
                             closed=True, facecolor=color, edgecolor=color, zorder=3))
        prediction = [combined["pi_low"], combined["pi_high"]]
        ax.plot(prediction, [0, 0], color=color, lw=1.3, ls=(0, (4, 2)))
        ax.plot(prediction, [0, 0], "|", color=color, markersize=5)
        column.text(0, .9, interval_label(estimate, lower, upper), va="center", fontsize=7.5, weight="bold")
        column.text(0, 0, f"{f3(prediction[0])} to {f3(prediction[1])}", va="center", fontsize=7.5)
    return save(fig, out, "Fig7")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--supplements-root", type=Path, required=True, help="Directory containing verified S3 and S6")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    supplements, out = args.supplements_root.resolve(), args.out
    scan, pts, example, largest, scan_paths = load_scan(supplements)
    panels, forest_paths, checkpoint = load_forest(supplements, REPO)
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": 7.2,
                         "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                         "axes.edgecolor": INK, "axes.spines.right": False, "axes.spines.top": False,
                         "axes.linewidth": .65, "legend.frameon": False, "svg.fonttype": "none", "pdf.fonttype": 42,
                         "svg.hashsalt": "PASE-revision-figures"})
    with plt.rc_context({"xtick.major.size": 3., "ytick.major.size": 3.,
                         "xtick.major.width": .65, "ytick.major.width": .65}):
        outputs = draw_scan(out, scan, pts, example, largest)
    with plt.rc_context({"font.size": 8., "text.color": "black", "axes.labelcolor": "black",
                         "xtick.color": "black", "ytick.color": "black",
                         "axes.edgecolor": "black", "axes.linewidth": .8}):
        outputs += draw_forest(out, panels)
    meta = {
        "scope": "Replots the saved three-cohort gene-pair scan and synthesises the saved RNA cohort estimates.",
        "input_hashes": {**{p.relative_to(supplements).as_posix(): digest(p) for p in [*scan_paths, checkpoint]},
                         **{p.relative_to(REPO).as_posix(): digest(p) for p in [*forest_paths, Path(__file__).resolve()]}},
        "output_hashes": {p.name: digest(p) for p in outputs},
        "matplotlib_version": matplotlib.__version__,
        "figure_5E": {"call_rule": "Within-method and within-cohort Benjamini–Hochberg q ≤ 0.05",
                      "verified_counts": scan.to_dict("records")},
        "figure_5F": {"case": f"{example.cohort}/{example.pair}", "patients": len(pts), "cells": int(pts.omit_cells.sum()),
                      "largest_patient": largest.omit_donor, "largest_patient_cells": int(largest.omit_cells),
                      "equal_mean_r": float(example.pase_estimate), "gap_before": float(example.gap_before),
                      "gap_after": float(example.gap_after_omitting_largest)},
        "figure_7": {method: {"cohorts": rows[["cohort", "eligible", "attempted", "estimate", "low", "high"]].to_dict("records"),
                              "weights": weights.tolist(),
                              **{key: float(combined[key]) for key in POOL_FIELDS}}
                     for method, rows, combined, weights in panels},
    }
    (out / "figure_provenance.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                                                encoding="utf-8")


if __name__ == "__main__":
    main()
