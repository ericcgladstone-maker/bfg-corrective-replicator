# BFG revision for Royal Society Open Science: pre-specified analysis plan

Written 2026-12-11 before any new simulation was run or any new outcome was inspected. Existing outputs had already been read (they are reported in the submitted manuscript). Any later change to this plan is recorded in `02_Revision_and_Analysis_Record.md` with its reason and marked as a deviation.

## Controlling baseline

Manuscript `00_baseline/Brashears_Gladstone_Ferrer_npjComplexity_Manuscript.docx` (MD5 `330b8fc50d5fa314396a479f4d4d38fc`), SI PDF (MD5 `33dc5d5fb15268fd8c4daa3686578ac1`), SI source `SI_source_v06j.docx` (MD5 `a7d0526effbe4d5c64e16b7cb38eefb2`). Simulation core `analysis/bfg_stage2.py` (MD5 `da0c3832aca5a80524ad09c47f452ac3`) is not edited. New code lives in `revision_RSOS_2026-12/code/` and imports the unchanged core functions (`mutate`, `correct`, `_score_against`, `build_index`, `make_peaks`).

Common settings unless stated: close cluster (targets 0, 13, 16, 36, 84), 5 peaks, 10 slots per peak, valley capacity 200, fitness pruning of the valley, 10 offspring per parent, 500 generations, exact-match colonization (0.99999), stop when all five peaks are colonized, seeds derived from the run identifier exactly as in `run_stage2.py`. The run is the independent unit. Intervals are 95% normal-approximation intervals over runs unless stated. All new contrasts below are exploratory in the sense of the manuscript (no multiplicity correction, descriptive across sweeps); A1 and A5 are labelled confirmatory for their stated estimands only because the estimand and comparison are fixed here.

## Validation gate (V)

V1. A re-implementation of the run loop with instrumentation (`code/bfg_revision.py`) must reproduce, row for row, the per-generation output (`mean_fitness`, `max_fitness`, `n_full_fit`, `peaks_colonized`, `n_in_slot`, `n_valley`) and the run summary (`final_peaks_colonized`, `per_peak_convergence`, `colonization_source`) of the seed-identical runs in `data/stage2_run2_v2` for every run it re-executes. Instrumentation must not call the global random generator. Any mismatch stops all analysis until explained.

V2. The global-selection, proofreading, and dictionary-composition variants share the same loop; with their options switched off they reduce to V1.

## A1. Event-level mechanism of correction (principal analysis)

Question. When the corrector changes a mutated offspring, what does the change do to that candidate relative to its parent, and does the kind of change predict whether the candidate is retained and whether it lies on lineages that reach targets?

Design. Re-execute the seed-identical correction and no-correction runs of `stage2_run2_v2` at mutation multipliers 0.5, 1.0, and 1.5 (fitness pruning, 20 runs per cell; 120 runs) with instrumentation. Because seeds are identical, outcomes must equal the published runs (V1), so the instrumented data describe exactly the runs in the headline analysis.

Three states per offspring: parent P, mutant M (after mutation, before correction), corrected C. A fixed reference target R is the parent's nearest peak, held constant across the three states so that a change in the nearest peak does not masquerade as a fitness change. Target-word sets: T_P, T_M, T_C = word sets of P, M, C intersected with the words of R.

Per correction event (C differs from M):
- Lost by mutation: L = T_P \ T_M. Restored: L ∩ T_C. Novel: T_C \ (T_P ∪ T_M).
- Fitness to R at each state, split into the character component (length-normalized Levenshtein similarity) and the word-set component; Δcorr = f_R(C) − f_R(M); Δnet = f_R(C) − f_R(P).
- Edit distances d(P,M), d(M,C), d(P,C); exact reversion C = P.
- Redirection: nearest peak of C differs from nearest peak of M.

Mutually exclusive event classes (priority order): (1) exact reversion to the parent; (2) restoration only (restored nonempty, novel empty); (3) novel component only; (4) restoration and novel; (5) no change in target words, character similarity to R increased; (6) no change in target words, character similarity to R decreased; (7) no change in target words, character similarity unchanged. Because every target word is a dictionary word, the corrector cannot remove a target word that is present in M; removal of useful variation therefore appears only as character-level loss (class 6) or as replacement of a nonword that was a partial target word (counted within class 6 and reported separately as "partial-word overwrite": the replaced nonword had smaller edit distance to some word of R than the replacement did).

Estimands, each computed per run and then summarized across runs (mean and 95% interval over runs), by multiplier, and by parent fitness band (<0.80, 0.80–0.90, 0.90–0.95, ≥0.95):
- E1. Share of correction events in each class.
- E2. Mean Δcorr and its distribution (quantiles) by class.
- E3. Retention: share of corrected offspring retained (peak slot or valley) by class, versus a counterfactual retention indicator for the uncorrected mutant M, judged against the realized retention cutoffs of that generation (slot cutoff for M's nearest peak, valley cutoff otherwise). The counterfactual ignores the small change in cutoffs that removing one candidate would cause and is labelled approximate.
- E4. Line of descent. For every colonization, trace the colonizing individual's ancestry to generation 0 through recorded parent links. Compare the class composition of correction events on these lines of descent with the composition among all retained offspring in the same runs and generations (ratio of shares, per run, then averaged).
- E5. For no-correction runs: the same target-word gain and loss accounting for mutation alone (classes defined on M versus P), to compare the largest single-step gains under mutation alone with those under correction (Matt's proposal), and to report Levenshtein distances parent to child.

Interpretation criteria fixed in advance. If restoration classes (1, 2, 4) dominate the correction events on lines of descent relative to their background share, correction acts mainly by protecting acquired structure. If class 3 or 4 is over-represented on lines of descent, correction contributes new target components. If class 6 is common among events but under-represented on lines of descent, correction imposes costs that selection filters. These are descriptive statements about events and lineages. They do not estimate how much of the aggregate attainment difference each class causes.

## A2. Restoration-only corrector (template proofreading) contrast

Question. Can a target-blind corrector that only restores the parent's word reproduce the attainment advantage of dictionary correction? This separates the choice rule (restore the parent's word versus choose among similar valid words) from the eligibility rule.

Design. Proofreading corrector: identical eligibility to the dictionary corrector (a token of length at least 2 absent from the dictionary). The mutant's tokens are aligned to the parent's tokens (difflib opcodes; equal-length replace blocks aligned position by position). An eligible token is replaced by its aligned parent token when that token is a dictionary word whose similarity to the nonword meets the same 0.80 threshold; otherwise it is left unchanged. It uses no random numbers and never introduces a word the parent lacked at that position. Multipliers 0.5 and 1.0, 20 runs each, same seeds as the dictionary-correction arms. Outcome: peaks reached by generation 500; also correction exposure (share of offspring changed).

Interpretation. Proofreading ≥ dictionary correction: restoration alone suffices for the advantage in this architecture. Proofreading between no correction and dictionary correction: restoration contributes and the dictionary's capacity to substitute other valid words contributes further. Proofreading ≤ no correction: restoration without lexical substitution does not help. Stated with intervals, no equivalence claim.

## A3. Correction × retention architecture

Question. Does the correction effect depend on target-specific retention? The editor's concern is that the selection procedure preserves target-associated lineages.

Design. Global truncation selection that keeps the 250 fittest offspring (the same retained population and the same 2,500 offspring per generation as the default target-specific design: 5 × 10 slots + 200 valley), fitness and colonization measured identically (a peak is reached when a retained individual exactly matches it). Correction versus none, multipliers 0.5 and 1.0, 20 runs per cell (80 runs). Compare with the seed-identical target-specific runs of `stage2_run2_v2` (fitness pruning) at the same multipliers.

Estimands. Correction difference within each architecture; the difference of differences (interaction) with an interval combining the four cell standard errors. Interpretation: a positive correction difference under global selection means the effect does not require lineage protection; a smaller or null difference identifies retention as a moderator. Effort is matched; population structure is the manipulated factor.

## A4. Dictionary composition (non-target vocabulary)

Question (Matt, 2026-12-11). With every active target word present, does the size of the non-target vocabulary change the correction advantage? A small dictionary makes the corrector closer to a target-word oracle; Matt's hypothesis is that too few words break chains of intermediate innovations.

Design. Hold the 51 distinct words of the five active targets in the dictionary. Retain a random fraction f of the remaining 110,828 entries, f ∈ {0.30, 0.10, 0.03, 0}. For f > 0, two independent vocabulary draws (draw seed fixed and recorded), 10 runs each, using run seeds equal to the full-dictionary correction runs 0–9 and 10–19 respectively, so each f has 20 runs paired by seed with the full dictionary (f = 1, existing 20 runs, mean 1.20) and with no correction (mean 0.55). f = 0 is the 51-word target-only codebook. Multiplier 1.0. Also record correction exposure and the share of corrections that produce a target word.

Interpretation. A monotone increase in attainment as f falls would show that the advantage strengthens as the codebook concentrates on target words, which bears directly on the editor's concern and must be reported as such. A decrease would support Matt's account that non-target vocabulary supplies intermediate states. Non-monotone or imprecise results are reported as such. Draw-to-draw variation is reported.

## A5. Cumulative attainment over a finite search (existing data only)

Using first-attainment generations already recorded (`per_peak_convergence`), construct N_r(t), the cumulative number of distinct targets reached by run r by generation t, carrying the final count forward after a run stops (runs stop only when all five targets are reached or at the horizon, so carry-forward is exact). Estimands: (i) mean N(t) curves; (ii) area A(T) = (1/T) Σ_{t<T} N(t), the mean number of targets held as attained across the interval, equivalently expected attainment at a uniformly distributed stopping time, for T = 500 on the pooled 320-run headline data and T = 500, 1000, 1500 on the extended-horizon runs; (iii) the correction difference in A(T) with a run-level interval; (iv) restricted mean generations to first attainment of any target, within T, treating runs with no attainment as censored at T (restricted mean survival time from Kaplan–Meier). A(T) at T = 500 is secondary to the primary endpoint N(500), which remains primary. No asymptotic claim is drawn.

## Dictionary provenance check (P)

Rebuild the correction dictionary from the original list shipped with the Java implementation (`en-US.dic`) and determine exactly which entries of the 110,879-word dictionary are absent from that list, and which target words those are. Determine which experiments' active targets contain such words. Correct the manuscript accordingly.

## Stop rules

If V1 fails, stop and diagnose. If a new arm's runtime exceeds four times the measured baseline, reduce replications to 10 and record the deviation. No further experiments beyond A1 to A5 without recording why the present ones were insufficient.

## Addendum A6, written 2026-12-11 at about 16:15 EST, before any A6 run (launched 16:18)

Why the present analyses were insufficient. The provenance check P was first run against `en-US.dic` from the Java archive, which already contains entries written by the Java DictionaryUpdate step. Against the unmodified list `en-US.dic.orig`, 49 of the 633 target words were added (not 27), and one word of the close cluster was added: *honourable* in target 13 ("first i would have you note this is an honourable man"). A per-peak count of the pooled headline runs (existing data, computed before this addendum) shows that target 13 accounts for 151 colonizations with correction versus 30 without, about 72% of the 168-colonization difference, while target 16 shows 70 versus 72. The headline advantage is therefore concentrated on the one target whose spelling required a target-specific dictionary addition. This bears directly on the editorial concern about target vocabulary in the dictionary.

Question. Does the correction advantage, and its concentration on target 13, persist when every active target word comes from the unmodified general list and no target-derived word is in the dictionary?

Design. Respell target 13 with the US form present in the unmodified list ("honorable"), which changes one character of one target. Dictionary: the 110,879-word dictionary minus the 49 added target words and the 5 fragments created by the Java punctuation split (110,825 words). Every word of the five active targets is then an entry of `en-US.dic.orig`. Correction versus no correction at multipliers 0.5 and 1.0, 20 runs per cell (80 runs), run seeds equal to the published run identifiers so runs are paired by seed with the published runs (outcomes are not expected to match, because the target differs). Primary outcome: peaks reached by generation 500. Secondary: per-peak colonization counts.

Interpretation fixed in advance. A correction difference similar to the published one (pooled 0.48 at these multipliers in the regenerated draw) with the target-13 concentration preserved means the advantage does not depend on target-specific dictionary additions. A substantially smaller difference means the published advantage depended in part on a target-specific addition, and the manuscript must say so. Results are reported with intervals and without an equivalence claim.
