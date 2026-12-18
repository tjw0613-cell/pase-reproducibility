# Changes

## workflow-v3.0.1 (18 December 2026)

- Explain how to restore the filenames for Data Files 1–28 and prepare the five inputs for the combined run.
- Update the data index for the 30 archives. Analysis code, input checksums and dependencies are unchanged.

## workflow-v3.0.0 (17 December 2026)

- Connect RNA refitting, v3 protocol and result checks, Box 2, a selected formal condition and revision figures to Snakemake.
- Pin the Python environment with hashes and separate public-only commands from targets that use manuscript files.
- Verify all release files, the five required supplements and the public protocol before use.
- Keep the historical v2 and saved-layout entry points.

## 2026.11.10

- Connected all eight current manuscript figures, including the completed
  formal simulation Figures 3/4 and later Supplementary Figure S2.
- Replaced obsolete figure entry points: current Fig 5D uses 500 balanced
  cohorts per scenario; current Fig 6 has patient points, threshold
  sensitivity and paired gating changes, without the old reporting-flow panel.
- Included 33 Origin-exported panels, source tables, panel plans and portable
  vector composition. Figure 1 uses fixed schematic coordinates; S2 is
  replotted from saved summaries. No new statistical analyses were run.
- Added separate software, protocol, results and S1/S2 navigation; preserved
  the distinction between current artwork and the earlier archived layouts.
- Added an optional archive downloader with SHA-256/size checks and no
  automatic bulk download or overwrite of conflicting files.
- Updated relocation and CI checks to require all eight figures, instead of
  accepting Fig 3/4 refusal as success. Original historical records are kept
  under `historical/2026-11-05` and in Git history.

The statistical software used in the study remains PASE 1.1.0. Its separate
1.1.1 documentation patch does not change the estimators, defaults or data.
Published protocol and result archive bytes remain unchanged.
