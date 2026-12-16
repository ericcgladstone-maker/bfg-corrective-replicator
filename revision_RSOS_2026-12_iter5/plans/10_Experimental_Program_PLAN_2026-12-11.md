# BFG I, revision iteration 2: expanded experimental program (written before execution)

Written 2026-12-11, before any iteration-2 simulation except the target characterization in `outputs/target_features.json`, which uses no simulation outcome. Block-specific details that depend on calibration (replication numbers, horizons, the sampled targets) are fixed in dated addenda at the end of this file before the corresponding block is launched. Nothing in a block's specification is changed after its runs start. Deviations are recorded in the analysis record, not here.

## 0. Sources reread and how they were reconciled

Read for this plan: the Writing Canon; project `CLAUDE.md` and `CAUTION.md`; the development log (in particular 2026-07-13 dictionary-alignment ablation and fitness-gated correction, 2026-07-22 Jose's code-fidelity comments, 2026-09-10 onward); `analysis/bfg_stage2.py` (MD5 da0c3832aca5a80524ad09c47f452ac3, unchanged); `analysis/run_stage2.py`; the December 11 revision workspace (`revision_RSOS_2026-12/`, frozen, MD5 manifest in `docs/checkpoint_2026-12-11_manifest.md5`), including its analysis plan, revision record, coauthor memo, BFG II memo, email reconstruction, and the four reviews (R3, the referee report, is the main input here).

Conflicts identified and adjudicated before implementation.

1. **July 13 "analysis phase closed" decision.** The log records "No further simulations unless a check reveals a contradiction." Eric's instruction of 2026-12-11 (iteration 2) explicitly reopens computational work. The later, explicit instruction governs. The July decision is recorded as superseded.
2. **Retention architecture and BFG 2 authorship (Eric, 2026-09-11).** A correction × lineage-protection experiment was placed in BFG 2. Eric's iteration-2 instruction asks for the global-selection contrast without target 16 and matched target-specific conditions. Adjudication: iteration 2 runs only the two retention architectures BFG I already contains (target-specific niches and global truncation to the same retained number), applied to different target sets, because that is what is needed to interpret a result already in BFG I. It does not add new or intermediate population structures (crowding, fitness sharing, demes without a valley remnant, migration), which the BFG II memorandum assigns to the fuller BFG II study. The referee's target-agnostic crowding arm is therefore not run. The authorship question stays with the coauthors (memo item).
3. **BFG II scope.** No interacting agents, distributed or heterogeneous correctors, networks, or evolving correction rules are implemented.
4. **CAUTION.md (case sensitivity).** The Python core has the same latent issue as the HTML simulations (`mutate` treats only `islower()` characters and `-`, `'` as letters, and nothing lowercases inputs). No historical input is changed. Every new input (respelled targets, the unaugmented dictionary) is lowercased at construction, and the iteration-2 worker asserts before each run that every target string consists only of lowercase letters, hyphen, apostrophe and space. `outputs/normalization_check.json` records that all 16 seeds, all 100 targets and every dictionary entry are lowercase (verdict PASS). 193 dictionary entries in both W and U contain accented lowercase letters, which `str.islower()` treats as letters. That was true of every historical run and is left unchanged.
5. **Reference model.** The verified multi-target model (`run_stage2.py` configuration: 5 targets, 10 slots per target, a 200-string valley remnant pruned by fitness, 10 offspring per parent, 500 generations, exact-match attainment, corrector threshold 0.80) is the reference condition. Every iteration-2 variant is a named switch in `code/bfg_iter2.py`, off by default. With all switches at reference values the loop must reproduce `data/stage2_run2_v2` row for row before any block runs (gate V0 below). The implementation lineage is kept distinct in all text: the original Java model (Ferrer), the independent Python reimplementation, the multi-target extension, and the iteration-2 experimental variants.

## 1. What the program is for

The December 11 revision established, in the reference configuration, a correction advantage in exact targets reached within 500 generations (0.90 versus 0.38 pooled), concentrated on target 13 (151 versus 30 first attainments), absent for target 16 (70 versus 72), and not detected under global selection, where every success was target 16. Target 13 is the shortest target in the pool (53 characters, confirmed in `target_features.json`) and contains the one word, honourable, that was added to the dictionary for the close design.

Four competing accounts remain open, and the blocks are organized around them rather than around parameters.

- **A1. Component introduction.** Correction helps because it converts near-miss nonwords into words the lineage did not have (completions), supplying target components faster than mutation.
- **A2. Error suppression.** Correction helps because it restores damaged words (mostly exact reversions), lowering the effective mutation load. On this account the introduction of new words is irrelevant or harmful.
- **A3. Target idiosyncrasy.** The advantage is a property of particular targets (short, few words, well-covered vocabulary, favorable seeds), not of multi-target search, and retention architecture matters only through which target is searched.
- **A4. Fitness alignment.** The advantage depends on the word-overlap half of fitness, which rewards exactly the valid words the corrector produces.

A1 and A2 are not exclusive. The aim is to estimate how much of the advantage each channel carries.

## 2. Common conventions

- **Primary outcome.** Number of targets first attained (exact string match) within 500 generations, per run. Single-target runs: attainment within 500 generations (0 or 1). Where a block extends the horizon, attainment by 500 is still reported, and time to attainment is analyzed with Kaplan–Meier estimates and restricted mean time.
- **Comparability.** Attainment is exact string equality in every condition, including the character-only fitness condition (exact equality is the only way either fitness reaches 1.0, and the code asserts it at every attainment).
- **Seeds.** New, block-specific seeds: `md5(seed_run_id)[:8]` with `seed_run_id = it2|<block>|s<multiplier>|<rep>`. Within a block, all arms of a given replicate share the seed (common random numbers), so arms are paired at the start of each run. Because trajectories diverge once any arm changes a string, pairing is weak. Primary intervals are therefore unpaired (Welch, normal approximation), which is conservative. Historical runs are reported as comparators but never pooled with iteration-2 runs.
- **Reference arms inside every block.** Each block re-runs its own reference correction and no-correction arms under its own seeds, so every contrast is within-block.
- **Uncertainty.** 95% intervals for differences in means (Welch) or proportions (Newcombe–Wilson for single-target proportions). Interaction contrasts (difference of differences) use the summed variances.
- **Fraction of effect retained** for an ablation X: (X − none)/(D − none), with a bootstrap interval (2,000 resamples of runs within arms, fixed seed). Reported only when the D − none interval excludes zero.
- **Stopping rule (precision, not significance).** Each block has a planned n per cell, set from the historical per-run SD (about 0.6 targets at multiplier 1.0) to reach a target interval half-width. After the planned n, a single extension is allowed only if the observed half-width of the block's primary contrast exceeds the target by more than 25 percent because the SD is larger than assumed. The extension size is computed from the observed SD alone, capped at doubling n, and decided by a script that reads only SDs. No other additional runs are made in response to results.
- **Language.** Nondetections are reported with their intervals and not as equivalence. Oracle-assisted conditions (those that consult target identity) are labeled as mechanism experiments, not as correctors.
- **Preservation.** Every run, including null and contrary results, is kept in `data/` with its manifest, and every planned contrast is reported.

## 3. Blocks

### V0. Validation gates (before any block)

1. Reference reproduction: 4 replicates × multipliers 1.0 and 0.5 × correction on and off with the published run identifiers, full rows, compared field by field with `data/stage2_run2_v2` (top-fitness pruning). Pass = zero mismatches.
2. Global-selection reproduction: the same comparison against the December 11 global-selection runs (`revision_RSOS_2026-12/data/a3`) for 4 replicates.
3. Veto implementation: unit tests that (a) with veto off, the word-level corrector consumes the same random numbers and returns the same string as `bfg_stage2.correct`; (b) each veto keeps exactly the nonword it vetoes and changes nothing else; (c) the random-number state after correction is identical with and without a veto.
4. Recognize-only dictionary: a removed word present in a string is left unchanged, and is never produced as a candidate.

### P0. Calibration pilot (not used for inference)

Purpose: run time, single-target attainment rates within 500 and 1,500 generations, and SDs, used only to set horizons and n in the addenda. Eight targets chosen by a fixed draw (`random.Random("it2|P0")`), stratified by length tercile, plus targets 13 and 16, × correction on/off × 6 replicates, multiplier 1.0, 1,500 generations, unaugmented dictionary U (13 respelled as in the December 11 control). Pilot runs use their own seeds and are excluded from every analysis.

### Block A. What correction contributes: restoration versus introduction (accounts A1, A2)

Configuration: reference (S5 = targets 0, 13, 16, 36, 84; full dictionary W; niche retention; standard fitness). Multiplier 1.0 primary, 0.5 secondary.

Arms. Each veto acts after the unchanged corrector has drawn its replacement, so the corrector is exposed to exactly the same offspring and consumes the same random numbers as the reference corrector. Only the realized replacements differ.

| Arm | Replacements allowed | Target-blind? | What the contrast with D estimates |
|---|---|---|---|
| D | all (reference corrector) | yes | |
| R-only (`veto=novel`) | restorations of words in the parent only | yes | the effect of introducing any new word |
| I-only (`veto=restore`) | introductions of words absent from the parent only | yes | the effect of restoration |
| D−T (`veto=target_novel`) | all except introducing active-target words absent from the parent | no, oracle-assisted | the effect of completions specifically |
| D−N (`veto=nontarget_novel`) | all except introducing non-target words absent from the parent | no, oracle-assisted | the effect (likely harmful) of lateral replacements |
| D−rev (`veto=reversion`) | all except corrections that return the offspring exactly to its parent | yes | the effect of exact reversion, the main retention channel |
| none | no correction | | |

R-only and I-only form a 2 × 2 with D and the "neither" cell. The "neither" cell is behaviorally identical to no correction, so the none arm serves as that cell.

Restoration and introduction are defined at the word level against the parent's word set: a replacement word present anywhere in the parent string is a restoration, otherwise an introduction. This matches the net-gain definition used for the December 11 lineage analysis.

n: 120 per arm at multiplier 1.0 (target half-width about 0.15 targets for each arm-versus-D contrast at SD 0.6), and 60 per arm at multiplier 0.5 for D, R-only, D−T, D−rev and none.

Recorded per run: realized restorations, target introductions, non-target introductions, vetoes, and reverted offspring, so exposure equality can be checked directly.

Interpretation criteria (set now).
- A1 is supported as a necessary channel if D−T loses at least half of the D − none difference, with an interval excluding a loss of zero. If D−T retains most of the difference (fraction retained interval above 0.5), completions are not necessary and their share among acquisitions is substitutive.
- A2 is supported as sufficient if R-only retains at least half of the difference. If R-only is at or below none, restoration alone does not help.
- If D−N exceeds D, lateral replacements were costing attainment, and a corrector that never introduces non-target words would do better.
- If D−rev is at or below none, exact reversions carry the advantage. If D−rev ≈ D, they are not needed.
- Per-target attainment (target 13 versus the other four) is reported for every arm, because a channel may matter for one target only.

### Block B. Retention architecture and target identity (account A3)

Configuration: full dictionary W, standard fitness, multiplier 1.0, correction (D) versus none.

Cells.
- Multi-target sets × {niche, global}: S5 (0, 13, 16, 36, 84) and S4 = S5 without target 16 (0, 13, 36, 84).
- Single-target runs for each of 0, 13, 16, 36, 84. With one target, niche and global retention select exactly the same survivors (10 slots plus the next 200 by fitness equals the top 210 by fitness), so a single-target run is architecture-free and measures correction's effect on that target searched alone. This equivalence is checked on 4 runs before the block.

Horizon: 500 generations for multi-target cells. Single-target cells run to the horizon set in the addendum after P0 (stopping at attainment), with attainment by 500 as the primary outcome.

n: 120 per cell.

Recorded per generation: the best fitness among survivors at each target and the number of targets holding at least one survivor, so that concentration of the retained population on one target can be measured directly.

Estimands and criteria.
1. Correction effect on each target searched alone (singles). If target 13 alone shows a large effect and 16 alone none, target identity explains the per-target heterogeneity.
2. Global selection on S4: which target global selection concentrates on, and whether correction raises attainment there. If correction raises global-S4 attainment by an amount similar to its single-target effect on the attractor, the December 11 global null reflects which target global selection searches, and the retention claim must be narrowed to "retention determines which targets are searched". If global-S4 shows no correction effect although the attractor responds to correction when searched alone, the null reflects something about global competition beyond target identity.
3. Niche versus global interaction for S4 and S5, and whether niche S5 per-target effects match the single-target effects (if lineages at each target are effectively protected, per-target effects in niche S5 should be close to the single-target effects, allowing for the smaller retained population per target).
4. Concentration versus loss of competing lineages: under global selection, the share of survivors at the most-occupied target and the number of targets holding any survivor over time, by condition.

### Block C. Generality across target sets (account A3)

C1, single-target responsiveness screen. Primary corrective environment: the unaugmented general dictionary U (110,806 entries of the embedded dictionary that occur in the unmodified Java list). Sampling frame and stratification, set now:
- Stratum C (complete coverage): the 59 targets whose words all occur in U. Sampled by a fixed draw stratified by length tercile (within the 59).
- Stratum M (missing coverage): the 41 targets with one to three words absent from U. A smaller fixed draw. In these targets the corrector treats the missing word as an error, which gives a naturally occurring coverage deficit.
- Always included: targets 0, 13 (respelled), 16, 36, 84 under U.
The number of targets per stratum and n per target are fixed in the addendum after P0. Draws use `random.Random("it2|C1|<stratum>|<tercile>")`.

Responsiveness = difference in attainment proportion by 500 generations (and, with a longer horizon, the difference in restricted mean time to attainment). Pre-specified covariates (from `target_features.json`): characters, words, mean word length, correctability (restoration probability of a single in-word mutation event under U), lateral-replacement probability, best seed fitness, number of words missing from U, and baseline difficulty (no-correction attainment, an outcome-derived covariate reported separately). Analysis: rank correlations and a small weighted regression of responsiveness on covariates, described as exploratory with the number of targets as the effective sample size. The aim is to find which properties go with responsiveness, not to find more targets with positive effects.

C2, new multi-target sets. Close-cluster sets built with the original rule (`select_peaks_close`: an anchor plus its four nearest targets by edit distance), with anchors drawn by a fixed draw from stratum C, and neighbors restricted to stratum C so the dictionary U covers every word. Niche retention, U, multiplier 1.0, correction versus none. Number of sets and n set in the addendum. Prediction tested: the per-target correction effects in a set track the single-target effects of its members (for members also in C1).

### Block D. Fitness alignment (account A4)

Character-only fitness: selection and nearest-target assignment use only normalized character similarity. Attainment remains exact string equality. S5, W, niche, multiplier 1.0 (n 120 per arm) and 0.5 (n 60), correction versus none; plus single-target runs for 13 and 16 (n 120 per arm). The standard-fitness reference arms are Block A's D and none arms at 1.0 (same seeds) and the Block B singles.

Criteria: if the correction effect under character-only fitness is at least half the standard-fitness effect (interval above zero), the advantage does not depend on the word-overlap term. If it is absent, the advantage depends on fitness rewarding lexical form directly, which is then a scope condition stated in the abstract.

### Block E. Dictionary coverage and composition

E1, graded removal of target vocabulary. S5, base W, niche, multiplier 1.0. A fraction q ∈ {0.25, 0.5, 1.0} of the active target words with two or more letters is removed, with a separate random removal set for each run (`random.Random("it2|E1|<q>|<rep>")`), so composition is replicated rather than fixed. Two removal modes: reject (removed words are treated as errors, the December 11 and July ablation construct) and recognize (removed words are left alone when present but are never produced). n 60 per cell, plus D and none from Block A seeds. Interaction slice at multiplier 0.5 for q ∈ {0.5, 1.0} in both modes, n 40.

Criteria: the dose–response of the correction effect in q, separately for the two modes. Recognize-only at q = 1 removes completion and restoration of target words while removing active rejection, so the reject − recognize difference at each q estimates the cost of active rejection. Per run, attainment of each target is related to the fraction of that target's words removed.

E2, composition at fixed coverage. All target words kept. Arms: (i) the 51-word target-only dictionary (re-run with the iteration-2 counters, which the referee asked for, to report its completion and lateral-replacement counts); (ii) W with all non-target words within corrector similarity 0.80 of any active target word removed (no near neighbors to compete with target words in the candidate list); (iii) W with an equal number of randomly chosen non-target words removed that are not near neighbors (size-matched control). n 60 each, S5, niche, multiplier 1.0.

Criteria: (ii) − (iii) estimates the effect of near-neighbor competitors at fixed size. If completion drives the advantage, removing competitors should raise it.

### Block F. Extended horizon

S5, W, niche, multiplier 1.0, correction versus none, 3,000 generations (stop when all five targets are attained), n 60 per arm with new seeds. Reports the number of targets attained over time, whether runs without correction reach target 13 given time, and attainment by 500, 1,500 and 3,000 generations. Single-target long-horizon timing comes from Block B.

### Priority and sequence

V0 → P0 → addendum (n and horizons) → A → B → D → C → E → F. A and B bear on the four editorial concerns most directly. If time is short, F and E2 are dropped first. All blocks are run with the same code version, and any code change after V0 triggers a re-run of V0.

### What enters the manuscript

Only results that change or support a claim the paper makes. Expected candidates are the Block A estimate of what completions and restorations contribute, the Block B resolution of the global-selection confound, the Block C generality result, and a one-sentence result from Block D. The remaining results go to the SI or to the analysis record.

---

## Addendum 1 (2026-12-12, 00:25 EST, after V0 and P0, before any block A to F run)

**V0 result.** All gates passed (`outputs/V0_validation.json`, `outputs/V0_unit_tests.json`, `outputs/V0_fastcorrect_equivalence.json`): 8,000 reference rows and 8,000 global-selection rows reproduced exactly, single-target runs identical under niche and global retention, all veto and dictionary-mode unit tests passed.

**Performance change (no change to the model).** Profiling showed that over 90 percent of run time was the candidate search inside `bfg_stage2.correct_word`. `code/fastcorrect.py` computes the identical candidate list with vectorized arithmetic and memoizes it per dictionary. It uses the module cache and `random.choice` exactly as the original. It was checked against the original candidate lists for 100,000 nonwords under W, U and the target-only dictionary (0 mismatches), and V0 was re-run with it (0 mismatches). `bfg_stage2.py` is unchanged. Setting `BFG_ORIGINAL_CORRECTOR=1` restores the original function. After this, a summary-only output (the best string per target at generation 500 and at the end) was added, and V0 is re-run once more before the blocks start.

**P0 calibration (10 targets, 6 runs per cell, U, multiplier 1.0, 1,500 generations, excluded from inference).** Single targets are usually reached within 500 to 800 generations or not at all. Runs that fail sit at a frozen best fitness, typically one word from the target, for 1,000 generations or more. Pooled over targets: attainment by 500 generations was 32 of 60 runs with correction versus 28 of 60 without, and by 1,000 generations 35 versus 40. Successful correction runs were faster. Correction runs stalled more often. Only 2 of 107 attainments occurred after generation 1,000.

**Decisions taken from the calibration.**
- Single-target horizon is 1,000 generations (B, C1, D singles). Attainment by 500 remains the primary outcome, and attainment by 1,000 is the secondary outcome.
- Run time of stalled single-target runs (about 190 s versus 90 s) sets the single-target n at 80 per arm in B and D, and C1 at 24 per arm per target with 34 targets (all members of the six C2 sets, the five original targets with 13 respelled, target 13 as written, whose word honourable is absent from U, and six stratum-M targets drawn two per length tercile). C2 uses six sets drawn as specified, with 40 runs per arm. The sets, drawn by the fixed rule before any C run, are [16, 31, 42, 61, 64], [11, 16, 37, 75, 89], [18, 60, 61, 77, 86], [7, 18, 36, 37, 87], [11, 45, 46, 70, 80] and [9, 10, 73, 89, 92].
- Execution order: A, B, D, F, E, C2, C1.

**Hypothesis H-trap (stated now, tested on blocks B, C1 and D, which are independent of P0).** Correction has two opposed effects on a single target: it shortens the time to attainment in runs that succeed, and it raises the probability that a run stalls one word short of the target. The proposed process is that once a lineage carries a valid but wrong dictionary word, the nonword intermediates needed to move to the target word are themselves corrected, often back to the wrong word, so the gradient through nonwords that is available without correction is removed. Pre-specified tests:
1. Among single-target runs, the proportion not attaining by 1,000 generations is higher with correction (pooled over targets, Newcombe interval).
2. Among runs that attain, time to attainment is shorter with correction (median and Kaplan–Meier).
3. Among stalled runs, the best string differs from the target in exactly one word more often with correction, that word is a dictionary word more often with correction, and the corrector sends a large share of the single-edit steps toward the target word back to the wrong word (`code/analyze_traps.py`, exact probabilities).
4. If 1 and 2 hold, the multi-target result at 500 generations reflects the balance of the two effects summed over targets, which predicts that the correction advantage shrinks or reverses as the horizon grows (Block F tests this directly).

Pilot observations are not counted as evidence for H-trap.

## Addendum 2 (2026-12-12, 00:35 EST, Block A running, no block result examined)

Measured run time in Block A (about 64 s per 500-generation, five-target run at multiplier 1.0 with 10 parallel workers) puts the full queue near 20 hours. C1, the exploratory single-target screen, is reduced from 24 to 16 runs per arm per target (34 targets, 1,088 runs). The per-target standard error of the attainment difference is then about 0.17, adequate for the planned across-target association analysis, which uses targets as the unit. No other block changes. This decision was taken on run time alone, before any Block A outcome was inspected.
