# Iteration 5 plan: random-veto control for correction exposure

Written December 13, 2026, before any iteration 5 run. Code hashes are recorded in `docs/31_Prespecification_Record_iter5.md` before each stage. This is the last experiment of the revision. Questions it raises go to `docs/35_Open_Questions.md` and are not pursued here.

## 1. Question

The restricted correctors of the H and HX experiments veto a class of proposed replacements: parent words (introductions only) or non-parent words (restorations only). A vetoed class lowers the amount of correction as well as changing its kind. In the archived runs, restorations only made 0.27 to 0.42 times as many accepted replacements per offspring as full correction in the same configuration, and introductions only 0.43 to 0.58 times. A difference between a restricted arm and full correction or no correction therefore confounds composition with frequency.

The primary question is whether either restricted corrector differs in peaks reached by generation 500 from random thinning of the full corrector at approximately the same replacement frequency.

## 2. Design

**Operator.** Random veto (RV). The unchanged dictionary corrector proposes a replacement for each non-dictionary word exactly as in every other arm. Each proposed replacement is kept with probability q and otherwise vetoed. The decision is drawn from a separate random stream, `random.Random(md5("veto|" + seed_run_id)[:8])`. The main stream is therefore consumed exactly as by the full corrector on the same input, which preserves the seed-sharing property of the restricted arms. The veto ignores whether the replacement is a restoration or an introduction, so in expectation it keeps the class composition of the proposals that the trajectory generates. Code is in `code/bfg_iter5.py`, and the simulation core and `bfg_iter2.py` are unchanged.

**Arms.**
- RVR: q matched to the replacement frequency of restorations only.
- RVI: q matched to the replacement frequency of introductions only.

Two arms are used because the restricted arms differ materially in frequency.

**Configurations.** The six close-cluster sets H0 to H5 (general word list U) and the original reference configuration HA (default dictionary W, target 13 as written). Each has 120 seeds, the archived seed identifiers `it4|H|<set>|<rep>` and `it4|HX|HA|<rep>`.

**Comparators.** The archived arms D, Ronly, Ionly, and none from H and HX, on the same seeds. They are valid comparators only if both tests below pass before any confirmatory run:
- (a) REPRO: re-running replicates 0 and 1 of every archived arm in every configuration (56 runs) reproduces the stored summary rows exactly, including counts, per-peak attainment, best strings, and offspring totals.
- (b) RVTEST: RV with q = 1 reproduces full correction exactly on the same seeds.

If either test fails, all six arms are rerun under new seed identifiers, and the archived arms are not used.

**Size.** 7 configurations × 2 arms × 120 seeds = 1,680 runs, 500 generations, multiplier 1.0, fitness-based valley pruning, target-specific retention. There are no interim analyses of attainment and no extension. A run is repeated from its seed only after a technical failure.

## 3. Calibration (before the confirmatory runs)

**Target exposure.** For each configuration and each restricted arm, the target is the archived accepted replacements per offspring, as a ratio of sums over the 120 archived runs. This uses the `counts` and `offspring_total` fields only.

**Calibration runs.** Block CAL runs q ∈ {0.2, 0.3, 0.4, 0.5, 0.6, 0.7}, 10 seeds per configuration (`it5|CAL|<config>|<rep>`, 420 runs). These seeds are used in no estimate.

**Fitting q.** `code/calibrate_rv_it5.py` reads only the CAL counts and offspring totals, never attainment. Per configuration, it fits the per-run rate (accepted replacements per offspring) on q by least squares. It then solves for the q that gives the target rate, clamps the result to [0.05, 1], and rounds to 0.01.

**Addendum.** An addendum records the resulting Q in `blocks_it5.py` with new hashes before any RV run.

Exposure can be matched in expectation only. Realized exposure depends on the trajectory, which the arm itself changes, and random thinning does not reproduce the restricted arm's pattern of opportunities.

## 4. Outcomes recorded

Every run records:
- the per-peak first-attainment generation
- peaks reached by generations 500 (primary) and 250
- accepted replacements by class
- vetoed proposals by class (RV arms; for restricted arms only the total, because their vetoed class is fixed)
- offspring totals
- thinned per-generation trajectories: mean fitness, best fitness per peak, and peaks occupied

## 5. Primary contrasts and criteria

**Contrasts.** Paired by seed within configuration on peaks reached by generation 500:
- ΔR = Ronly − RVR
- ΔI = Ionly − RVI

**Pooling.** Across H0 to H5, the fixed-effect inverse-variance mean with a 95% normal interval is primary. The unweighted mean of the six set estimates with a t interval on 5 degrees of freedom is required for replication. HA is a separate replicate in the original configuration.

For each of ΔR and ΔI:
- **Composition effect detected:** the fixed-effect interval and the unweighted interval both exclude zero on the same side. It is described as holding in the original configuration only if the HA interval also excludes zero on that side.
- **Equivalent to random thinning within ±0.10 peaks:** the fixed-effect 95% interval lies within (−0.10, 0.10). The margin is about one third of the full-correction advantage in the six sets (0.32).
- **Otherwise undetermined.** The interval is reported, and no equivalence is claimed.

**Exposure qualification.** If the pooled realized accepted replacements per offspring of an RV arm differs from its restricted comparator by more than 20 percent (ratio outside 0.8 to 1.25), the contrast is labeled not exposure-matched. q is not re-tuned, and no further runs are made. No estimate is conditioned on, or adjusted for, realized exposure.

## 6. Secondary analyses (prespecified)

- S1. RVR − none and RVI − none: whether randomly thinned correction raises attainment.
- S2. D − RVR and D − RVI: the effect of the additional correction at approximately constant expected composition.
- S3. ΔR − ΔI, a difference in differences.
- S4. Exposure: realized accepted replacements per offspring, the restoration share of proposals and of accepted replacements, and the RV/restricted rate ratios, by configuration. These are descriptive.
- S5. First attainment of each target by generation 500, by arm. Descriptive.
- S6. Mean fitness at generations 100, 250, and 500, by arm. Descriptive.

All are reported with paired 95% intervals where they are contrasts, and labeled secondary.

## 7. Interpretation limits fixed in advance

- A composition effect means that, at approximately equal expected replacement frequency, vetoing by class changed attainment relative to vetoing at random. It does not measure what restorations or introductions contribute to the full corrector's effect, because the full corrector's effect is not additive over classes and the trajectories differ by arm.
- RV keeps the composition of proposals that its own trajectory generates. Those proposals differ from the restricted arm's proposals.
- A nondetected difference is reported as undetermined unless the equivalence criterion is met.

## 8. Analysis code

`code/analyze_RV_it5.py` is written and hashed before any RV run. It reads the archived H and HX arms and the RV block.
