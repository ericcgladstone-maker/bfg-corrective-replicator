# Single-peak baseline, corrected stopping rule (December 2026)

This folder replaces `data/stage1_baseline/` as the source for Fig. S4 and section S16 of the electronic supplementary material. The original folder is kept unchanged as the historical record.

**Relationship to the original.** The original baseline stopped a run when every retained replicator was the same sentence, even if that sentence was not a target. This happened in 42 of the 160 runs. That rule is removed here. The 42 runs were repeated with their original seeds and configuration. The other 118 runs never reached the rule, so their rows are copied unchanged from the original. Each repeated run reproduces its original rows exactly up to the original stop. Nine of the 42 then went on to match a target exactly.

**Files**

- `stage1_per_generation.csv`: same columns as the original. It holds 118 original runs and 42 repeated runs.
- `manifest.json`: design, change, list of repeated runs, and checksums.

The scripts, validation output (`comparison.json`), the rows for the repeated runs alone, and both versions of the figure are in `revision_RSOS_2026-12_iter7/baseline_rerun/`. Removing the rule did not alter the substantive conclusions (see that folder's README).
