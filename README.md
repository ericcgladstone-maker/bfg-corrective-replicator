# BFG corrective-replicator simulation

**Project:** Dictionary correction accelerates multi-target attainment under finite adaptive search in a textual replicator model
**Authors:** Matthew E. Brashears, Eric Gladstone, Jose Ferrer
**Data:** https://doi.org/10.17605/OSF.IO/K2PH7

A simulation study of error correction in evolving replicator populations. A population of textual
replicators (English sentences) mutates and reproduces while evolving toward target sentences that
define the peaks of a fitness landscape. A correction mechanism repairs variants toward a set of allowed
forms (real dictionary words) without any information about the targets. The study asks how such
correction affects adaptation.

The work has two parts:

- **Single-peak (replication).** Reproduces, with the current implementation, the single-peak result
  from the authors' earlier unpublished Java model: correction speeds convergence to a single peak and
  buffers a population against mutational degradation. Interactive HTML/JavaScript builds
  are in `simulation/`; the replication notebooks are in `analysis/`.
- **Multi-peak (new).** Replaces global selection with per-peak retention so a population can occupy
  several peaks at once, then asks whether correction increases how many distinct targets a population
  reaches exactly within a finite search horizon. In the reference target set, correction increased the
  mean number of targets reached within 500 generations from 0.38 to 0.90. In 3,000-generation runs the
  difference peaked at about one target and declined to 0.17, so the advantage is mainly earlier
  attainment, and whether correction changes eventual coverage was not determined. The advantage
  appeared in six further target sets and under character-only fitness. In the reference set, no
  advantage was detected when the corrector could not produce the target words. The multi-peak model is
  `analysis/bfg_stage2.py` with the harnesses and analysis scripts alongside it.

The experiments added for the Royal Society Open Science revision (December 2026) are described in
[Revision experiments](#revision-experiments-december-2026) below.

---

## What to use

| Task | File |
|------|------|
| Interactive single-peak simulation | `simulation/bfg_v6_50-50_ecm80.html` (open in a browser) |
| Multi-peak model | `analysis/bfg_stage2.py` |
| Run multi-peak experiments | `analysis/run_stage2.py` (and the `run_*.sh` drivers) |
| Regenerate the figures | `analysis/make_pub_figures.py`, `analysis/make_schematic.py` |
| Audit the reported numbers | `analysis/audit_recompute.py` |
| Robustness analyses (extended horizon, replicated landscapes, colonization criterion, correction threshold) | `analysis/analyze_robustness.py` |
| Codebook (dictionary) ablation | `analysis/analyze_dict_ablation.py` |
| Fitness-gated correction | `analysis/analyze_gate.py` |
| Single-peak baseline figure | `analysis/make_fig2_baseline.py` |
| Single-peak baseline, corrected stopping rule (Fig. S4) | `revision_RSOS_2026-12_iter7/baseline_rerun/` |
| Mutation-pool sensitivity check | `analysis/pool_sensitivity.py` (data in `data/pool_sensitivity/`) |
| Session history and decisions | `docs/BFG_Dev_Log.md` |
| Audit report | `docs/BFG_Audit_Jul9.md` |

## Repository structure

```
analysis/     model (bfg_stage2.py), harnesses (run_*.py, run_*.sh), analysis and figure scripts,
              replication notebooks (BFG_Simulation_v6.ipynb)
simulation/   interactive HTML/JavaScript builds of the single-peak model
data/         per-experiment manifests + per-run summary CSVs (full per-generation data on OSF)
figures/      publication figures (figures/pub/*.png) and original figure panels (SVG)
docs/         development log, audit report, replication notes (Markdown)
```

## Reproducing the results

Every run set carries a `manifest.json` recording the full configuration, the seed list, the peak
identities, and an MD5 hash of the model code, so any run reproduces exactly from the code and its
manifest. A seed-matched check confirmed the model is identical across code versions (see
`docs/BFG_Audit_Jul9.md`). Headline multi-peak estimates pool two independent draws produced under the
current code and are reported with standard errors.

### Data

To keep the repository lean, `data/` here contains the **manifests and per-run summary CSVs** for each
experiment, which reproduce the run-level results (targets reached, colonization, final fitness) given the
code. The full **per-generation** output, needed for the time-course analyses (for example the extended
horizon and best-fitness trajectories), is deposited on the Open Science Framework at
https://doi.org/10.17605/OSF.IO/K2PH7 in two archives:

- `bfg_full_data.zip` (July 2026): the core multi-peak runs, distance ladder, niche capacity, disruption,
  and the exploratory Stage 3/4 runs. Contains `DATA_DICTIONARY.md`.
- `bfg_additional_data_2026-10.zip` (October 2026): the single-peak baseline (`stage1_baseline`),
  extended horizon (`asymptotic`), replicated landscapes (`multiland`), codebook ablation
  (`dict_ablation`, `dict_ablation_relaxed`), fitness-gated correction (`gate_*`, `nogate_check2`),
  relaxed colonization (`colon_*`), and correction threshold (`simthresh_*`). Contains a README mapping
  each folder to its figure and script, and MD5 checksums.

Unzip both into the repository root so that the per-generation files sit alongside the summaries in
`data/<experiment>/`.

**Corrected single-peak baseline (December 2026).** The original baseline stopped a run whenever every
retained replicator was the same sentence, even if that sentence was not a target (42 of 160 runs). That
rule was removed and the 42 runs were repeated with their original seeds. Each reproduced its original
trajectory exactly up to the earlier stop. The corrected data, which the supplement's Fig. S4 now uses,
are in `data/stage1_baseline_nocollapse/` (per-generation file included). The original
`data/stage1_baseline/` is kept unchanged. Scripts, validation output and both figure versions are in
`revision_RSOS_2026-12_iter7/baseline_rerun/`.

---

## Model

The simulation follows a five-component loop each generation:

1. **Replicator** — each survivor produces N offspring (exact copies before mutation).
2. **Mutator** — applies stochastic character-level variation to each offspring.
3. **Corrector** — optionally repairs non-words via dictionary lookup (correction condition only).
4. **Evaluator** — scores each offspring against all fitness targets.
5. **Selector** — retains offspring for the next generation (see Selection below).

### Canonical parameters

| Parameter | Value |
|-----------|-------|
| Fitness weighting | 50/50 word / character |
| Correction similarity threshold | 0.80 |
| Mutation rate multipliers | 0.25, 0.5, 1.0, 1.5 |
| Children per parent | 10 |
| Max generations | 500 (1,500 for the extended-horizon analysis; longer windows for the disruption experiment) |
| Exit (exact-match) fitness | 0.99999 |
| Seeds | 16 |
| Targets | 100 sentences |
| Dictionary | 110,879 words (all target words already present; none added) |

### Mutation

Five operators, each scaled by the mutation rate multiplier:

| Operator | Base probability |
|---|---|
| Character substitution | 0.02 |
| Character deletion | 0.004 |
| Character insertion | 0.004 |
| Space deletion | 0.02 |
| Space insertion | 0.004 |

Applied per character position in a fixed order. Valid characters: a-z, hyphen, apostrophe.

### Error correction

Applied word by word after mutation. A word found in the dictionary is retained. A word not found is
replaced by a randomly selected candidate meeting a minimum combined trigram and Levenshtein similarity
threshold of 0.80, or left unchanged if no candidate qualifies. Correction has no knowledge of the
fitness targets. Implemented with a custom trigram index and Levenshtein distance.

### Fitness

Each replicator is scored against all targets and keeps its highest score. For a replicator S and target T:

- **Character similarity:** `(len_max - levenshtein(S, T)) / len_max`
- **Word similarity:** `words_shared / words_max` (set-based, unique words only)
- **Combined:** `(word + character) / 2` (equal weighting)

In the multi-peak model, a replicator's fitness is its similarity to its single nearest peak.

### Selection

- **Single-peak (baseline):** global top-N truncation. All offspring are ranked by fitness and the top N
  are retained. Because retention rewards only the fittest across all targets, the population collapses
  onto the easiest peak.
- **Multi-peak (new):** each offspring is assigned to its nearest peak. Each peak has a fixed number of
  genotype slots filled by the fittest replicators nearest it; the remainder wait in a capacity-capped
  valley remnant that is pruned by fitness or at random. A peak is colonized when one of its slot
  occupants reaches an exact match. This lets a population hold several peaks at once.

---

## Deviations from the original Java simulation

The original Java implementation is preserved here in `original_java/`, and is maintained at its
canonical repository, https://github.com/lardener/BFG, whose commit history documents how the model
developed. The table below lists where this implementation deviates from it.

| # | Item | Java | This implementation | Reason |
|---|------|------|---------------------|--------|
| 1 | Word scoring | Count-based (multiset) | Set-based | Paper methods text specifies a set of words |
| 2 | Convergence criterion | Fitness equality | String equality | Matches the Java BFG.java source and is more meaningful |
| 3 | Max generations | 1000 (dev config) | 500 | Manuscript specification |
| 4 | Exit fitness threshold | 0.99 | 0.99999 | Matches the Java source, more precise |
| 5 | Levenshtein library | Apache Lucene | rapidfuzz / pure Python | Verified identical results |
| 6 | Word correction | Apache Lucene FuzzyQuery | Custom trigram index | Equivalent algorithm, independently verified |
| 7 | Language | Java | JavaScript and Python | Portability |
| 8 | Mutation character pool | 54 characters (A–Z, a–z, `-`, `'`), so each letter is ~2× as likely as either punctuation mark | 28 characters (a–z, `-`, `'`), drawn uniformly | Text is lowercased for scoring and correction, so case is immaterial; only the relative rate of punctuation substitution/insertion differs, not fitness or correction outcomes |
| 9 | Dictionary target words | Scrubbed target words added to the dictionary at load time | Target words absent from the general list were added when the 110,879-word dictionary was built (see Dictionary) | Same effect as the Java load-time addition for the target words; a control without any target-derived entries is in the revision experiments |

## Dictionary

110,879 words. The dictionary was built from the unmodified general English word list distributed with
the original Java implementation (`en-US.dic.orig`), restricted to alphabetic entries of at most 20
characters and excluding single letters other than a, i, and o. Added to it were 49 target words absent
from the list, 5 fragments of target words left by an earlier punctuation-splitting step, and 19 common
contractions written without apostrophes. Of the 633 distinct words in the 100 target sentences, 584 are
entries of the general list. An earlier version of this README stated that no words were added. That
statement was incorrect. In the reference target set one added word occurs (honourable, in target 13),
and the revision experiments include a control with that word respelled and every target-derived entry
removed. In the interactive builds it is stored as a gzip-compressed, base64-encoded string with a
trigram index built at load time.

## Revision experiments (December 2026)

The experiments added for the revision use the unchanged simulation core (`analysis/bfg_stage2.py`, MD5
`da0c3832aca5a80524ad09c47f452ac3`), loaded through variant wrappers that add restricted correctors,
alternative dictionaries, alternative fitness, and the random veto. Each run set has a `manifest.json`
with the configuration, seeds, and MD5 hashes of the code that produced it.

| Folder | Contents |
|---|---|
| `revision_RSOS_2026-12/` | Instrumented runs of the original configuration (correction events and lineages), with code and outputs |
| `revision_RSOS_2026-12_iter5/code/` | All revision code: run harnesses (`run_iter2.py`, `run_iter4.py`, `run_iter5.py`), variant wrappers (`bfg_iter2.py`, `bfg_iter5.py`), block definitions, validation tests, analysis and figure scripts |
| `revision_RSOS_2026-12_iter5/data/` | Per-run summaries, per-generation records, and manifests for every revision experiment (see table below) |
| `revision_RSOS_2026-12_iter5/outputs/` | Analysis results (JSON) behind the reported estimates |
| `revision_RSOS_2026-12_iter5/plans/` | Dated plans, prespecification records, and addenda for all revision experiments, deposited verbatim: `01_…` (instrumented analyses, ESM S17), `10_…` (restricted correctors, coverage, fitness, target sets, timing, retention, ESM S18), `20_…` to `24_…` (replication and retention, ESM S20), `30_…` to `32_…` (random veto, ESM S21) |
| `revision_RSOS_2026-12_iter5/figures/` | Figures produced by the revision scripts |

| Data folder | Experiment | Analysis script |
|---|---|---|
| `V0*` | Validation that the revision harness reproduces the original runs exactly | `validate_iter2.py`, `test_fastcorrect.py` |
| `P0` | Calibration pilot for single-target horizons (design decisions only, not used for estimates) | |
| `A` | Restricted correctors in the reference set | `analyze_A.py`, `analyze_interaction_it3.py` |
| `B` | Retention architecture (target-specific versus global selection) | `analyze_B.py` |
| `C1`, `C2` | Single-target responsiveness and further target sets | `analyze_C.py` |
| `D` | Character-only fitness | `analyze_DEF.py` |
| `E` | Dictionary coverage | `analyze_DEF.py`, `e2_neighbors.py` |
| `F` | 3,000-generation timing | `analyze_DEF.py`, `analyze_timing_it3.py` |
| `H`, `HX`, `VAL4` | Restoration × introduction replication on six new target sets and the reference set | `analyze_H_it4.py`, `analyze_H_secondary_it4.py`, `analyze_HX_it4.py` |
| `P4`, `G` | Retention pilot (design only) and correction × retention experiment in five-target sets | `analyze_G_it4.py` |
| `REPRO`, `RVTEST`, `CAL`, `RV` | Random-veto control: reproduction check, equivalence test, rate calibration, and comparison | `test_rv_it5.py`, `calibrate_rv_it5.py`, `analyze_RV_it5.py` |

The harness reads the general word list from the original Java distribution. To rerun experiments, place
the repository archive of https://github.com/lardener/BFG as `archive/original_java/BFG-master.zip` in
the repository root (the code reads `BFG-master/BFG/en-US.dic.orig` from it). Analyses of the deposited
data do not need it.

## Citation and license

Citation metadata is in `CITATION.cff` (GitHub's "Cite this repository"). Code and data are released
under CC0 1.0 (see `LICENSE`). The data deposit is https://doi.org/10.17605/OSF.IO/K2PH7.

---

*Export refreshed October 5, 2026.*
