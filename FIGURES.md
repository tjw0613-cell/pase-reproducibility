# Figure sources

The 17 December 2026 revision has seven main figures and 29 supplementary figures. The `figures_v3` target redraws Figure 5E–F and Figure 7. The `tables_v3` target rebuilds Figure S10. The historical `reproduce.py all` command reconstructs the 9 November layouts for Figures 1–6 and S1–S2. Neither command set recreates the full December artwork.

## December submission

* `figures_v3` verifies the S3 and S6 archives. Figure 5E–F uses the paired screen, the largest-patient omission and source values. Figure 7 combines stored estimates and checks the synthesis. The PDF, SVG and source records are in `outputs/workflow/v3/figures/`.
* `tables_v3` uses the Figure S10 script from the editable submission sources, with explicit input and output paths. Panel A counts opposite signs among pairs called by both procedures. Panel B compares the effect of omitting the highest-yield patient among discordant calls. PDF, SVG, PNG and the source table are in `outputs/workflow/v3/tables/S10/`.
* `revision_v3` also generates a check plot from refitted RNA data. The manuscript figures use their specified saved sources. Fonts and file metadata can vary across systems.

| Supplement | Material and scope |
| --- | --- |
| S1 | Detection-matched gene controls in three cohorts. |
| S2 | Native memento benchmark with unequal cell yields, 500 cohorts in each of three scenarios. |
| S3 | Gene-pair screen, cell states, score sensitivity, gating, patient diagnostics and external blood controls. Read `Reproduce/README.md` for the offline checks, inputs and separate analysis steps. `G_doublets/` reports sensitivity to predicted doublets. |
| S4 | Locally verified v3.0 protocol, execution records and original summary tables. The interval comparison has 86 completed designs and four additional reference estimates that reached the precision cap. The independent validation has 126 designs. |
| S5 | Prespecified reference pairs in an independent lung tumour cohort (GSE127465). |
| S6 | Figure 5E–F sources, random-slope sensitivity and Windows process diagnostics. `Revision_tables/` reconciles benchmark results across S4, S7 and S8, timing tasks and shared blood controls. `Planning/` and `Lineage/` contain post hoc analyses. |
| S7 | Linux scCOSMiX rerun on the same benchmark inputs. Use this run for inference. |
| S8 | Reassessment of the 5,500 saved BOBYQA fits under a rule that retains testable singular fits. The empirical screen in S3 kept the original rule. |

## Historical November layouts

The figure inputs correspond to the revised manuscript of **9 November 2026**.
`current_figures/FIGURE_MANIFEST.json` lists dimensions and construction modes;
the input manifest verifies the actual panel, table and drawing files.
`current_figures/SOURCE_ORIGINS.json` records their source locations. Those
historical location labels are not runtime dependencies.

| Target | November content | Construction |
|---|---|---|
| `fig1` | Patient-level workflow; equal, random-effects and individual shrinkage summaries | Schematic artwork; positions are illustrative, not fitted biological data. |
| `fig2` | Gaussian null rejection, patient duplication, individual patient cell counts | Compose saved Origin panels. Eight patients and 2,000 cohorts per Gaussian allocation; RNA counts include unavailable records explicitly. |
| `fig3` | Count-data coverage and signed-control rejection across patient counts and heterogeneity | Compose saved Origin heatmaps from the completed formal experiment; six interval methods, distinct arithmetic and Fisher targets. |
| `fig4` | Cell-yield coupling, bias/error/width, and gated-minus-ungated changes | Compose the nine saved Origin panels. No removed availability-only row is reintroduced. |
| `fig5` | Gaussian rejection, 999 within-patient shuffles, runtime, balanced native count benchmark | Compose saved Origin panels. The native benchmark uses **500 cohorts per scenario**, not the historical 100-attempt pilot. Memento shuffles were not run. |
| `fig6` | Individual patient correlations and cohort summaries; 10/30/50-cell sensitivity; paired gating shifts | Compose saved Origin panels. There is no old reporting-flow panel D. |
| `figs1` | Detection-matched gene comparisons and LILRB4's position | Compose saved Origin panels from the later A1 analysis. |
| `figs2` | Unequal-yield native memento comparison | Plot saved summary values from the later 1,500-cohort extension. |

November captions are in [captions](captions/). The individual source tables,
panel plans and numerical values are provided in
[current_figures](current_figures/). Counts, covariance adjustments, targets
and limits should be read with those captions; the figure commands do not
re-estimate them.
