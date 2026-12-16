"""BFG I, iteration 2: run loop for the expanded experimental program.

Imports the UNCHANGED core of analysis/bfg_stage2.py (mutate, correct_word, _score_against,
levenshtein, build_index, make_peaks). The loop is the Dec 11 revision loop (bfg_revision.run)
without the event instrumentation, plus explicit, named experimental variants. With every
variant at its reference value (selection='niche', corrector='dictionary' or use_ecm False,
veto=None, fitness='standard') the loop reproduces analysis/run_stage2.py row for row
(validated by code/validate_iter2.py against data/stage2_run2_v2).

Experimental variants (all off by default)
  selection : 'niche' (reference, target-specific retention) | 'global' (truncation to the
              same retained population size, as in the Dec 11 contrast).
  veto      : applied word by word AFTER the unchanged corrector has drawn its replacement, so
              the random stream is identical to the reference corrector:
              'novel'          keep the nonword if the replacement is absent from the parent's
                               word set (corrector may only restore parent words; target-blind)
              'restore'        keep the nonword if the replacement is present in the parent's word
                               set (corrector may only introduce new words; target-blind)
              'target_novel'   keep the nonword if the replacement is an active-target word absent
                               from the parent (ORACLE-ASSISTED: uses target identity)
              'nontarget_novel' keep the nonword if the replacement is a non-target word absent from
                               the parent (ORACLE-ASSISTED)
              'reversion'      offspring level: if correction would return the offspring exactly to
                               its parent string, keep the uncorrected mutant instead (target-blind)
  fitness   : 'standard' (50/50 word-set and character similarity, reference) | 'char'
              (character similarity only). Attainment is exact string equality with a target in
              both cases (standard fitness >= 0.99999 holds only for an exact match).
  dictionaries: the caller passes word_set (membership: which words are left alone) and tg_idx
              (candidate generation) separately, so a word can be recognized without being
              generated ('recognize-only' removal).

Counters (deterministic, no random numbers): realized word replacements split into
restorations (replacement in parent's word set) and introductions (absent from parent), the
latter split into active-target and non-target words; vetoed replacements; offspring reverted.
Per-generation rows are thinned (row_every) and carry the best fitness per peak among survivors
and how many peaks hold at least one survivor.
"""
from __future__ import annotations

import math
import os
import random
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(PROJECT, "analysis"))
import bfg_stage2 as s2  # noqa: E402

VETOES = (None, "novel", "restore", "target_novel", "nontarget_novel", "reversion")


def _char_score(s, ts):
    lmax = max(len(s), len(ts))
    return (lmax - s2.levenshtein(s, ts)) / lmax if lmax else 1.0


def make_corrector(veto, word_set, tg_idx, tw_all, cnt):
    """Word-level corrector with an optional veto. With veto None this is bfg_stage2.correct
    (same words, same random draws) plus deterministic counters."""
    def correct_v(m, parent):
        if veto is None or veto == "reversion":
            out = []
            pw = set(parent.split(" "))
            for w in m.split(" "):
                c = s2.correct_word(w, word_set, tg_idx) if w else w
                if c != w:
                    if c in pw:
                        cnt["restore"] += 1
                    elif c in tw_all:
                        cnt["intro_target"] += 1
                    else:
                        cnt["intro_nontarget"] += 1
                out.append(c)
            cs = " ".join(out)
            if veto == "reversion" and cs == parent and m != parent:
                cnt["reverted_offspring_vetoed"] += 1
                return m
            return cs
        pw = set(parent.split(" "))
        out = []
        for w in m.split(" "):
            c = s2.correct_word(w, word_set, tg_idx) if w else w
            if c != w:
                in_par = c in pw
                is_t = c in tw_all
                if veto == "novel":
                    bad = not in_par
                elif veto == "restore":
                    bad = in_par
                elif veto == "target_novel":
                    bad = (not in_par) and is_t
                else:  # nontarget_novel
                    bad = (not in_par) and not is_t
                if bad:
                    cnt["vetoed"] += 1
                    c = w
                else:
                    cnt["restore" if in_par else ("intro_target" if is_t else "intro_nontarget")] += 1
            out.append(c)
        return " ".join(out)
    return correct_v


def run(cfg, peaks, seeds, word_set, tg_idx, run_id="r", selection="niche", veto=None,
        fitness="standard", row_every=1, target_words=None):
    assert veto in VETOES, veto
    assert selection in ("niche", "global") and fitness in ("standard", "char")
    s2._correction_cache.clear()
    random.seed(cfg.seed)
    K = len(peaks)
    colon_fit = cfg.colon_fit()
    tw_all = set(target_words) if target_words is not None else set().union(*(t for _, t in peaks))
    comp_cache = {}

    if fitness == "standard":
        def components(s):
            if s not in comp_cache:
                comp_cache[s] = [s2._score_against(s, ts, tset) for ts, tset in peaks]
            return comp_cache[s]
    else:
        def components(s):
            if s not in comp_cache:
                comp_cache[s] = [_char_score(s, ts) for ts, _ in peaks]
            return comp_cache[s]

    def assign(s):
        comps = components(s)
        best_i = max(range(K), key=lambda i: comps[i])
        return best_i, comps[best_i]

    cnt = defaultdict(int)
    correct_v = make_corrector(veto, word_set, tg_idx, tw_all, cnt)

    population = [{"s": s, "src": "valley"} for s in seeds]
    rows = []
    colonized, colonization_source = {}, {}
    last_new_colonization = 0
    n_offspring = 0
    best_by_peak_500 = None
    best_str_500 = None

    for g in range(cfg.max_generations):
        offspring = []
        for p in population:
            ps = p["s"]
            for _ in range(cfg.children_per_parent):
                cs = s2.mutate(ps, cfg.mutation_scalar)
                n_offspring += 1
                if cfg.use_ecm:
                    cs = correct_v(cs, ps)
                offspring.append({"s": cs, "src": p.get("loc", "valley")})

        for o in offspring:
            o["peak"], o["fit"] = assign(o["s"])

        if selection == "niche":
            by_peak = defaultdict(list)
            for o in offspring:
                by_peak[o["peak"]].append(o)
            in_slot, leftover = [], []
            for pk, members in by_peak.items():
                members.sort(key=lambda o: o["fit"], reverse=True)
                keep = members[:cfg.slots_per_peak]
                for o in keep:
                    o["loc"] = pk
                in_slot.extend(keep)
                leftover.extend(members[cfg.slots_per_peak:])
            if cfg.valley_capacity > 0 and leftover:
                if cfg.valley_reaper == "random":
                    random.shuffle(leftover)
                    valley = leftover[:cfg.valley_capacity]
                else:
                    leftover.sort(key=lambda o: o["fit"], reverse=True)
                    valley = leftover[:cfg.valley_capacity]
                for o in valley:
                    o["loc"] = "valley"
            else:
                valley = []
            survivors = in_slot + valley
        else:
            n_keep = K * cfg.slots_per_peak + cfg.valley_capacity
            in_slot = sorted(offspring, key=lambda o: o["fit"], reverse=True)[:n_keep]
            for o in in_slot:
                o["loc"] = o["peak"]
            valley = []
            survivors = in_slot

        new_this_gen = False
        for o in in_slot:
            pk = o["peak"]
            if pk not in colonized and o["fit"] >= colon_fit:
                # attainment is exact string equality in every fitness mode
                assert o["s"] == peaks[pk][0], (o["s"], peaks[pk][0], o["fit"])
                colonized[pk] = g
                src = o["src"]
                colonization_source[pk] = "valley" if src == "valley" else (
                    "in_situ" if src == pk else f"peak:{src}")
                new_this_gen = True
        if new_this_gen:
            last_new_colonization = g

        fits = [o["fit"] for o in survivors]
        peaks_colonized = len(colonized)
        best = [0.0] * K
        best_s = [""] * K
        for o in survivors:
            if o["fit"] > best[o["peak"]]:
                best[o["peak"]] = o["fit"]
                best_s[o["peak"]] = o["s"]
        if g == 499:
            best_by_peak_500 = [round(b, 5) for b in best]
            best_str_500 = list(best_s)
        stopping = (peaks_colonized >= math.ceil(cfg.blanket_fraction * K) and cfg.stop_on_blanket)
        if row_every == 1 or g % row_every == 0 or stopping or g == cfg.max_generations - 1:
            occ = defaultdict(int)
            for o in survivors:
                occ[o["peak"]] += 1
            rows.append({
                "run_id": run_id, "generation": g,
                "mutation_scalar": cfg.mutation_scalar, "use_ecm": 1 if cfg.use_ecm else 0,
                "mean_fitness": round(sum(fits) / len(fits), 5) if fits else 0.0,
                "max_fitness": round(max(fits), 5) if fits else 0.0,
                "n_full_fit": sum(1 for f in fits if f >= cfg.exit_fitness),
                "peaks_colonized": peaks_colonized,
                "n_in_slot": len(in_slot), "n_valley": len(valley),
                "best_by_peak": "|".join(f"{b:.4f}" for b in best),
                "peaks_occupied": len(occ),
                "max_peak_share": round(max(occ.values()) / len(survivors), 4) if survivors else 0.0,
            })

        if peaks_colonized >= math.ceil(cfg.blanket_fraction * K):
            if cfg.stop_on_blanket:
                break
        if cfg.no_progress_patience and (g - last_new_colonization) >= cfg.no_progress_patience \
                and peaks_colonized > 0:
            break
        population = survivors
        if not population:
            break

    return {"run_id": run_id, "rows": rows, "summary": {
        "peaks": K, "final_peaks_colonized": len(colonized),
        "per_peak_convergence": dict(colonized), "colonization_source": dict(colonization_source),
        "generations_run": g + 1, "offspring_total": n_offspring,
        "best_by_peak_final": [round(b, 5) for b in best],
        "best_by_peak_500": best_by_peak_500,
        "best_str_final": best_s, "best_str_500": best_str_500,
        "counts": dict(cnt)}}
