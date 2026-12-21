# Baseline (Fig. S4, section S16) rerun without the premature stopping rule

2026-12-19. This rerun follows Eric's instruction to keep the original seeds and configurations and change only the premature stopping rule.

## What changed

The original baseline (`analysis/run_baseline_fig2.py` → `analysis/bfg_stage2.py:run_one`) stopped a run in two situations:

1. Every one of the 1,000 replicators matched the target exactly. This is kept.
2. `if g >= 3 and len(set(pop)) == 1: break`, which stops a run once the population has collapsed to a single sentence, even when that sentence is not the target. This is **removed**.

The final value of a run stopped early is carried forward to generation 500 in the figure. Under rule 2, 42 of the 160 runs stopped short of the target, as early as generation 112, and their unfinished fitness was carried forward as if final. Under mutation a collapsed population is not absorbing, so this froze runs that could still improve.

`run_baseline_nocollapse.py` is `run_one` with that one line commented out. Everything else is unchanged: seeds from `md5(run_id)`, population 1,000, 10 offspring, 500 generations, the dictionary and targets, and `bfg_stage2.py`, whose md5 the script asserts. Only the 42 affected runs were rerun. The other 118 runs never reached rule 2, so removing it cannot change them.

## Original data preserved

- `data/stage1_baseline/stage1_per_generation.csv` (md5 ba21ae999e492ccffd5098361e841217) and the original figure are untouched.
- The rerun rows are in `data/nocollapse_affected.csv`.
- The corrected dataset is in `data/stage1_per_generation_nocollapse.csv`. It holds the original rows for the 118 unaffected runs and the rerun rows for the 42.

## Validation

`compare_baseline.py`, results in `comparison.json`. All 42 reruns reproduce the original rows exactly, in every column, at every generation up to the original stop (113 to 472 generations per run). The seeds and configuration are therefore reproduced exactly, and the runs diverge only where the removed rule used to stop them.

## Results (20 runs per cell, final mean fitness with 95% CI half-width)

| multiplier | correction: original → corrected | no correction: original → corrected |
|---|---|---|
| 0.25 | 0.936 ± 0.030 → 0.960 ± 0.023 | 0.942 ± 0.028 → 0.948 ± 0.027 |
| 0.5 | 0.973 ± 0.019 → 0.982 ± 0.018 | 0.952 ± 0.029 → 0.960 ± 0.028 |
| 1.0 | 0.958 ± 0.025 → 0.958 ± 0.025 | 0.964 ± 0.022 → 0.969 ± 0.021 |
| 1.5 | 0.937 ± 0.033 → 0.949 ± 0.030 | 0.852 ± 0.019 → 0.852 ± 0.019 |

Of the 42 runs that had stopped short, 9 went on to match the target exactly. Median generation at which a run's mean fitness first reached 0.95, among runs that reached it:

| multiplier | correction | no correction |
|---|---|---|
| 0.25 | 144 | 178 |
| 0.5 | 142 | 167.5 |
| 1.0 | 185 | 250 |
| 1.5 | 223 | not reached by any run |

These medians are essentially unchanged from the original.

Figures:
- `fig_S4_nocollapse.png`: corrected data, unchanged plotting code.
- `fig_S4_original_redrawn.png`: original data, same code, for side-by-side comparison.

## Bearing on the manuscript and supplement

- **Fig. S4 panel A** (multiplier 1.0): visually unchanged. Correction still climbs faster, and the conditions converge after about generation 270.
- **Fig. S4 panel B**: every point rises or stays the same. At 0.25 the order of the two means reverses, with correction now 0.012 higher, well within the CIs. The caption statements still hold: "similar at low and moderate rates", and "correction preserves higher fitness at the highest sampled rate" (0.949 v 0.852).
- **S16 text**: every claim still holds:
  - correction reaches high fitness sooner at every sampled rate
  - the conditions converge to similar final fitness at low and moderate rates
  - without correction, populations stall at the highest rate
- **Introduction** ("correction increased the rate at which a population approached a single target, a finding that the present implementation reproduces"): unaffected.
- **Needed**:
  - Swap in the corrected Fig. S4.
  - Optionally, state the stopping rule in the S4 caption. The supplement does not currently describe it. Proposed: "Runs end when every replicator matches the target, and the final value is carried forward to generation 500."
