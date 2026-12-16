# Iteration 5 prespecification record

Each stage lists MD5 hashes recorded before the runs of that stage.

## Stage 1: plan, code, and tests, before any iteration 5 run (2026-12-13 12:06:36 EST)

```
757e7b31b90c0736951adc75b5405b5e code/bfg_iter5.py
87d2cee23cafb1884b7b0be2cb648e25 code/run_iter5.py
c034d94fc04af74c9b1bd3bebb381d64 code/blocks_it5.py
be26e89f20f81a0d14a99e3851f42042 code/calibrate_rv_it5.py
211026e965657685917f5e900c36e7b9 code/test_rv_it5.py
00bafa03950102962cdc9a00edd15e4a code/analyze_RV_it5.py
681e55c105620dd9e4a3cc45db6825f6 code/bfg_iter2.py
9ab9f92126cf4552527b705c206763b9 code/blocks_it4.py
e4acc09eacc5a3c830f2a9f7a22f5ad5 code/it2lib.py
da0c3832aca5a80524ad09c47f452ac3 ../analysis/bfg_stage2.py
5627fb41e6a3df169b8814438a5ed6b7 docs/30_Iteration5_PLAN_2026-12-13.md
```

Next: REPRO and RVTEST (comparator validity), then CAL (calibration). The confirmatory block RV cannot run until Q is filled by the calibration addendum.

### Stage 1 results: comparator validity (2026-12-13 12:15)

- REPRO: all 56 re-runs (replicates 0 and 1 of D, Ronly, Ionly, and none in H0 to H5 and HA) reproduced the archived summary rows exactly in every compared field: seed, generations, peaks reached, per-peak first attainment, colonization source, best fitness and strings at 500 and at the end, correction counts, and offspring totals.
- RVTEST: RV with q = 1 reproduced full correction exactly in all 4 runs, counts included. With q = 0.5, the accepted share of proposals was 0.499 to 0.501 in all 4 runs.
- Decision under the plan: the archived D, Ronly, Ionly, and none arms are valid comparators, and only RVR and RVI are run.

The CAL block was started after these results. Calibration reads no attainment field.

## Stage 2 (December 13, 2026, written 13:19 after calibration, RV launched 13:19:32)

- Q was fixed from calibration (docs/32). code/blocks_it5.py now has MD5 0926fed666cb83cfdc74b510353c2c7e. Q is the only change.
- These files are unchanged from Stage 1:

| File | MD5 |
|---|---|
| run_iter5.py | 87d2cee23cafb1884b7b0be2cb648e25 |
| bfg_iter5.py | 757e7b31b90c0736951adc75b5405b5e |
| analyze_RV_it5.py | 00bafa03950102962cdc9a00edd15e4a |
| calibrate_rv_it5.py | be26e89f20f81a0d14a99e3851f42042 |
| bfg_iter2.py | 681e55c105620dd9e4a3cc45db6825f6 |
| core | da0c3832aca5a80524ad09c47f452ac3 |

- RV_calibration.json has MD5 583afe8f2e2447f3d9006122d2f04e7d. docs/32 has MD5 3ce00b86684c11a843e4efeb229b2639. That hash was taken after a timestamp-only correction made after the launch, and the table content is unchanged.
- Dry check of the RV job list: 1,680 unique runs, 120 per configuration × arm. The runs use archived seeds: `it4|H|<cfg>|rep` for H0–H5 and `it4|HX|HA|rep` for HA, with dictionary W and target 13 as written (no respelling).

## Notes added after the RV analysis (December 13, 2026)

- **Calibration blindness, qualified.** The calibration script read no attainment field. The CAL run log prints each run's peaks reached, however, and its last lines, which show peaks for single runs, were displayed while monitoring progress. No attainment summary of the calibration runs was computed or examined before Q was fixed. docs/32 says no attainment "was inspected". That statement is qualified here and is left unedited because its hash is recorded. The ESM calibration text discloses the log.
- **Undisclosed smoke runs.** The RVTEST block in `blocks_it5.py` (Stage 1) included four q = 0.5 smoke runs in addition to the four q = 1 tests. They were defined before any run but are not mentioned in docs/30. They checked only that the accepted share was near 0.5 (0.499 to 0.501), and they did not inform any criterion or value of q.
- **Manifest labels.** The manifest key `run_iter2.py` in `data/*/manifest.json` holds the hash of the runner actually used, `run_iter5.py`. The label was inherited.
- **Rounding in docs/32.** The addendum's three-decimal "q raw" values are printed with Python `:.3f` formatting, which rounds half to even on binary floats. The values of q, rounded to 0.01, are unaffected.
