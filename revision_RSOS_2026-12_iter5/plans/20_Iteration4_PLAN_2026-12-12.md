# Iteration 4 experimental plan (prespecified)

Written 2026-12-12, before any iteration 4 run. A dated addendum records any change. The simulation core (`analysis/bfg_stage2.py`, MD5 da0c3832aca5a80524ad09c47f452ac3) and the iteration 2 loop (`code/bfg_iter2.py`) are used unchanged. The new job definitions are in `code/blocks_it4.py`. The runner `code/run_iter4.py` is `run_iter2.py` with the job module swapped.

The fixed settings are as follows. Each peak has 10 slots, the valley remnant holds 200, valley pruning keeps the fittest, and each parent produces 10 offspring. There are 16 seed sentences. Fitness is the standard fitness. The mutation multiplier is 1.0. Seeds are md5(seed_run_id), shared across the arms of one replicate.

## Experiment H: generality of restoration and introduction complementarity

### Question
Does the positive restoration × introduction interaction found in the reference set (post hoc, 0.38 [0.15, 0.62], split between targets 13 and 16) replicate within and across target sets? Is it a general property of the modeled process, a conditional one, or a peculiarity of the reference set?

### Design
- **Arms.** Four arms, identical to Block A:
  - D, the full dictionary corrector
  - Ronly, restorations only (veto "novel")
  - Ionly, introductions only (veto "restore")
  - none, no correction
- **Sets.** Seven:
  - H0 to H5 are the six close-cluster sets of the iteration 2 generality experiment (`blocks.c2_sets()`): [16, 31, 42, 61, 64], [11, 16, 37, 75, 89], [18, 60, 61, 77, 86], [7, 18, 36, 37, 87], [11, 45, 46, 70, 80], and [9, 10, 73, 89, 92].
  - HR is the reference set [0, 13, 16, 36, 84] with target 13 respelled ("honorable").
- **Dictionary.** Dictionary U (110,806 entries, no target-derived entries) in every set.
- **Runs.** 120 runs per arm per set, multiplier 1.0, 500 generations. That is 7 × 4 × 120 = 3,360 runs.
- **Seeds.** One seed per (set, replicate), shared by the four arms (seed_run_id `it4|H|<set>|<rep>`).

**Why this allocation.** Six sets at 120 runs per arm give within-set intervals for the interaction of about ±0.25, the precision of the reference result. Six sets also allow a cross-set estimate whose uncertainty reflects between-set variation, which one extra set cannot provide.

**Why HR.** HR adds a within-set replication of the reference result with new seeds and without the one target-derived dictionary word. It separates "the reference finding replicates" from "the finding generalizes". HR is not pooled with H0 to H5 for the generalization estimate, because it is the set whose result prompted the question.

### Outcome and estimands
The outcome Y is the number of the set's targets reached by generation 500.

**Primary estimand.** The interaction in set k: I_k = mean over replicates of (Y_D − Y_Ionly − Y_Ronly + Y_none). It is paired by seed, with a normal interval from the paired differences.

**Secondary estimands.**
1. Arm effects relative to none, in each set: D − none, Ronly − none, and Ionly − none.
2. Within-set replication pooling. An inverse-variance fixed-effect mean of I_0 … I_5. This answers whether the sampled sets, taken together, show the interaction.
3. Generalization. Two estimates across H0 to H5:
   - the unweighted mean of I_0 … I_5, with a t interval on 5 df from the six set estimates
   - a DerSimonian–Laird random-effects mean, with its between-set variance τ², Cochran's Q, and a prediction interval

   This treats the six sets as a sample of close-cluster configurations. Sets share members: target 16 is in H0 and H1, 11 in H1 and H4, 89 in H1 and H5, 18 in H2 and H3, 61 in H0 and H2, and 37 in H1 and H3. Set estimates are therefore not independent, and the t interval is approximate. A leave-one-set-out analysis is reported.
4. Per-target decomposition. In each set and for each target t, the seed-paired interaction c_t on the attainment indicator, so that I_k = Σ_t c_t. Each target is classed as a gain target if p_D > p_none, as a loss target if p_D < p_none, and as neutral otherwise. The share of I_k carried by gain targets and by loss targets is reported, summed across sets.
   - Complementarity through increased gains means positive c_t on gain targets.
   - Complementarity through reduced losses means positive c_t on loss targets.
5. A ratio-scale check per set: the product of the Ronly and Ionly ratios to none, against D/none.
6. Target-level heterogeneity. The c_t across all target-in-set cells, with the clustering of targets that appear in more than one set noted.

### Interpretation criteria (fixed now)
- **Replicates in set k.** I_k > 0 and its 95% CI excludes 0.
- **The reference finding replicates within the reference set.** I_HR > 0 and its 95% CI excludes 0.
- **General across the sampled close-cluster configurations.** All of the following must hold:
  - the t interval of the unweighted cross-set mean excludes 0
  - at least 5 of 6 set estimates are positive
  - no set has I_k with a CI entirely below 0
- **Conditional.** The fixed-effect pooled interval excludes 0, but the general criterion fails. The sets and targets where the interaction appears are then described, without a mechanism attached after the fact.
- **Not supported beyond the reference set.** The fixed-effect pooled interval includes 0 or lies below it.
- **Independent facilitation.** In set k, Ronly − none or Ionly − none has a 95% CI above 0. The number of such sets is reported.
- The additive interaction is primary. The ratio-scale check is descriptive.

**Multiplicity.** Seven set-level intervals are reported unadjusted. The across-set conclusion rests on the pooled estimates, not on counting significant sets.

### Stopping rule
- The sample size is fixed at 120 per arm per set. There are no interim analyses of outcomes.
- Runs that fail are rerun under the same run_id.
- No runs are added after the results are seen, within iteration 4, except as labeled exploratory analyses in a dated addendum.

## Experiment G: retention architecture and target identity

### Question
Under global selection, does correction still facilitate search when the architecture concentrates search on a correction-responsive target? This is separate from the question of whether target-specific retention lets a population reach more distinct targets. Global selection restricts that number mechanically.

### Competing accounts
- **(L) Lineage preservation is required.** Under global selection, correction should give little or no advantage even when the pursued target responds to correction alone.
- **(T) Target identity.** The correction effect under global selection tracks the responsiveness of the target that global selection pursues. It is positive when that target is a responder and near zero when it is not.

Single-target runs, where the two architectures coincide, already show positive correction effects for responders. Experiment G asks whether the same holds when global selection must choose among several targets.

### Classification of targets (from completed iteration 2 single-target runs, dictionary U, 16 runs per arm)
- **Responders** have a single-target interval above zero: 77, 86, 75, 13 respelled, 11, 36, 46, 45, and 64.
- **Non-responders** have a single-target difference of at most 0.0625. Among them are 89, 9, 61, 10, 31, 84, 0, 7, 92, 16, 37, 60, 73, 80, and 87.
- Every other target is unclassified.

### Sets (fixed now)
- **G1, responders only.** [77, 86, 75, 13r, 11]. These are the five covered targets with the largest single-target responses, with ties broken by the lower interval bound and then the index.
- **G3, responders only, second draw.** [13r, 36, 45, 46, 64]. These are the remaining responders plus 13r. G3 shares only 13r with G1.
- **G2, decoy.** [77, 86, 75, 11, 89]. G2 is G1 with 13r replaced by the easy non-responder 89 (15 of 16 runs reached it alone without correction). Under (T), global selection should pursue 89 and show no correction effect. Under target-specific retention, the responders keep their own slots.

These are dispersed sets, not close clusters, and their landscape geometry differs from the reference set's. They are designed to discriminate (L) from (T), not to estimate effects for close clusters. The close-cluster sets H0 to H5 and the anchored cluster K86 = [16, 45, 73, 86, 89] are included in the pilot only, to describe which targets global selection pursues in close clusters.

### Pilot P4 (excluded from all confirmatory estimates)
- **Sets and runs.** G1, G2, G3, H0 to H5, and K86, under global selection, D and none, 20 runs each, 1,000 generations. Seeds are in a separate namespace (`it4|P4|…`).
- **Pursued target.** In a run, this is the target with the highest best fitness at the final generation (from best_by_peak_final), or the first target attained if any was attained. This avoids defining pursuit only by success.
- **Uses of the pilot.**
  1. **Confirm concentration.** If fewer than 60% of pilot global runs, pooled over arms, pursue a responder in G1, or a responder in G3, or 89 in G2, the affected set is reported as not meeting its design premise. It is then replaced as recorded in an addendum, before the confirmatory runs.
  2. **Fix the confirmatory horizon.** If at least 30% of G1 global runs with correction reach a target by generation 500, the primary horizon is 500 generations. Otherwise it is 1,000. The confirmatory runs use max_gens 1,000 in either case, so both horizons are reported.
  3. **Describe pursuit in close-cluster sets.** If any of H0 to H5 or K86 has at least 60% of pilot global runs pursuing a responder, that set is added to the confirmatory design as G4. If none does, this is reported.

### Confirmatory design
- **Cells.** Correction (D, none) × retention (niche, global) in each confirmatory set.
- **Runs.** 120 runs per cell, multiplier 1.0, 1,000 generations, dictionary U.
- **Matching across the four cells.** The target set, initialization (the shared seed per replicate), and retained population size are the same in all four cells. The niche architecture has 5 × 10 slots plus a 200-member valley. Global selection keeps the 250 fittest. Offspring per parent are also equal.
- **Size.** Three or four sets × 4 cells × 120 runs, that is 1,440 or 1,920 runs.

### Outcomes
1. Distinct targets reached by the primary horizon (and by the other horizon).
2. Any target reached by the horizon, and the restricted mean time to first attainment within the horizon, with a bootstrap interval from 4,000 resamples.
3. Target-specific attainment, the proportion of runs reaching each target.
4. The identity and concentration of the pursued target, given as the distribution over targets and the share taken by the modal target.
5. The interaction of correction × architecture on outcomes 1 and 2:
   (D − none under global) − (D − none under niche).

**Primary contrast for the central question.** In G1 and G3, the correction effect under global selection on outcome 2, any target reached by the primary horizon.
- (T) predicts a positive effect.
- (L) predicts an effect near zero, whereas niche retention shows a positive one.

G2 is the matched control. (T) predicts no correction effect under global selection in G2, because search concentrates on 89, alongside a positive effect under niche retention.

**Interpretation criteria (fixed now).**
- **"Correction facilitates search under global selection when search concentrates on a responder."** The global correction effect on outcome 2 has a 95% CI above 0 in G1, and in G3 its point estimate is positive.
- **"The correction effect under global selection tracks target identity."** The above holds, and the G2 global correction effect is smaller than G1's. The difference of the two effects is estimated directly, with its interval.
- **"Consistent with (L)."** The global correction effect in G1 and G3 has intervals that include 0 and exclude the size of the niche effect in the same set.
- **"Undetermined."** Anything else. The reason is stated, for example floor effects or concentration failure.

### Post-treatment selection
Which target a run pursues is determined after treatment. Primary outcomes are therefore unconditional on target identity. Pursuit and target-specific attainment are reported descriptively for both arms, and no causal contrast conditions on the pursued target. The design premise, concentration on responders, is established in pilot runs that are not used for estimation, and it is checked in both arms.

### What G does not address
G does not test intermediate retention architectures, inherited correctors, or interacting populations. Those are reserved for BFG II.

## Execution order
1. Write `code/blocks_it4.py` and `code/run_iter4.py`.
2. Rerun four validation runs of Block A (two at D, two at none), and check that they reproduce the stored iteration 2 summaries exactly.
3. Run H and P4 concurrently.
4. Analyze P4, record the decisions in an addendum, then run G.
5. Analyze H and G with scripts written before the results are examined. Write the scripts as soon as each block's output format is known, and run them once.
