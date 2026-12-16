# Addendum: random-veto calibration (iteration 5)

Written December 13, 2026, after the calibration block CAL finished (420 of 420 runs, 13:18:40) and before any confirmatory RV run. File times: RV_calibration.json 13:18:59, blocks_it5.py with Q 13:19:13. The RV block was launched at 13:19:32. The procedure follows docs/30 without change.

**Inputs.**
- Target rates come from the archived restricted arms (iteration 4 blocks H and HX, configuration HA): accepted replacements per offspring, computed as the sum of counts over the sum of offspring across 120 runs.
- Calibration rates come from the CAL runs: 10 seeds at each of q = 0.2, 0.3, 0.4, 0.5, 0.6, and 0.7 per configuration, under seed identifiers `it5|CAL|<cfg>|rep`, which are disjoint from the confirmatory seeds.
- `calibrate_rv_it5.py` reads only the fields arm, counts, offspring_total, and rv_q. No attainment, peak, or fitness field was read, and none was inspected, before Q was fixed.

**Fit.** For each configuration, an OLS regression of the per-run accepted rate on q (n = 60). The fitted value is solved for the target, clamped to [0.05, 1], and rounded to 0.01.

| Config | Intercept | Slope | Ronly target | q raw | **q (RVR)** | Ionly target | q raw | **q (RVI)** |
|---|---|---|---|---|---|---|---|---|
| H0 | 0.0062 | 0.4358 | 0.1695 | 0.375 | **0.37** | 0.2135 | 0.476 | **0.48** |
| H1 | 0.0066 | 0.3489 | 0.1217 | 0.330 | **0.33** | 0.2014 | 0.558 | **0.56** |
| H2 | -0.0004 | 0.6337 | 0.2644 | 0.418 | **0.42** | 0.2723 | 0.430 | **0.43** |
| H3 | -0.0015 | 0.6013 | 0.2541 | 0.425 | **0.42** | 0.2741 | 0.458 | **0.46** |
| H4 | -0.0057 | 0.3880 | 0.1007 | 0.274 | **0.27** | 0.1950 | 0.517 | **0.52** |
| H5 | 0.0034 | 0.3734 | 0.1209 | 0.315 | **0.31** | 0.2226 | 0.587 | **0.59** |
| HA | 0.0127 | 0.4225 | 0.1643 | 0.359 | **0.36** | 0.2341 | 0.524 | **0.52** |

Intercepts are near zero and slopes are positive in every configuration, so the solved q is close to the archived ratio of restricted to full accepted rates in docs/30. No clamp was triggered.

**Fixed values.** These values were written into `code/blocks_it5.py` as `Q = {"H0": {"RVR": 0.37, "RVI": 0.48}, "H1": {"RVR": 0.33, "RVI": 0.56}, "H2": {"RVR": 0.42, "RVI": 0.43}, "H3": {"RVR": 0.42, "RVI": 0.46}, "H4": {"RVR": 0.27, "RVI": 0.52}, "H5": {"RVR": 0.31, "RVI": 0.59}, "HA": {"RVR": 0.36, "RVI": 0.52}}`. They are not revised after any RV result.
