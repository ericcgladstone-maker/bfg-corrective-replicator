"""BFG revision (RSOS, 2026-12): instrumented multi-peak run loop.

Imports the UNCHANGED core of analysis/bfg_stage2.py (mutate, correct, _score_against,
build_index, make_peaks, levenshtein) and re-implements run_stage2's loop so that it

  * reproduces run_stage2 exactly when every new option is off (validated against
    data/stage2_run2_v2 row for row; see validate.py), and
  * adds, without touching the global random generator:
      - event-level instrumentation of correction (parent P, mutant M, corrected C),
      - survivor genealogy for line-of-descent analysis,
      - selection = 'niche' (published target-specific retention) | 'global'
        (truncation to the same retained population size),
      - corrector = 'dictionary' (published) | 'none' | 'proofread' (target-blind
        restoration of the aligned parent word, same eligibility and threshold).

Instrumentation never calls random.*; it only reads strings and computes deterministic
scores, so the random stream consumed by mutation, correction and valley pruning is
identical to run_stage2's.
"""

from __future__ import annotations

import difflib
import hashlib
import math
import os
import random
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
PROJECT = os.path.dirname(REV)
sys.path.insert(0, os.path.join(PROJECT, "analysis"))
import bfg_stage2 as s2  # noqa: E402  (unchanged canonical core)

levenshtein = s2.levenshtein
BANDS = [(0.0, 0.80), (0.80, 0.90), (0.90, 0.95), (0.95, 1.01)]
CLASS_NAMES = {
    1: "exact_reversion", 2: "restoration", 3: "novel_component", 4: "restoration_and_novel",
    5: "char_gain_no_word_change", 6: "char_loss_no_word_change", 7: "no_fitness_change",
    0: "uncorrected_clean",       # mutant had no eligible nonword
    -1: "uncorrected_no_candidate",  # eligible nonword(s) but corrector made no change
    -2: "no_correction_condition",
}
MUT_CLASS = {0: "none", 1: "gain_only", 2: "loss_only", 3: "gain_and_loss"}


def band_of(f):
    for i, (lo, hi) in enumerate(BANDS):
        if lo <= f < hi:
            return i
    return len(BANDS) - 1


def split_score(s, ts, tset):
    """(char component, word component, combined) of the verified 50/50 score vs one target."""
    lmax = max(len(s), len(ts))
    lsc = (lmax - levenshtein(s, ts)) / lmax if lmax else 1.0
    sw = set(s.split())
    sh = sum(1 for w in sw if w in tset)
    wmax = max(len(sw), len(tset))
    wsc = sh / wmax if wmax else 1.0
    return lsc, wsc, (wsc + lsc) / 2


def has_eligible_nonword(s, word_set):
    return any(w and len(w) >= 2 and w not in word_set for w in s.split(" "))


# ---------------------------------------------------------------------------------
# target-blind proofreading corrector (restoration only, no random numbers)
# ---------------------------------------------------------------------------------

def proofread(m, p, word_set, threshold=None):
    thr = s2.SIMILARITY_THRESHOLD if threshold is None else threshold
    mt = m.split(" ")
    pt = p.split(" ")
    out = list(mt)
    sm = difflib.SequenceMatcher(None, pt, mt, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "replace" or (i2 - i1) != (j2 - j1):
            continue
        for k in range(j2 - j1):
            w = mt[j1 + k]
            if not w or len(w) < 2 or w in word_set:
                continue
            pw = pt[i1 + k]
            if pw not in word_set:
                continue
            lmax = max(len(w), len(pw))
            if (lmax - levenshtein(w, pw)) / lmax >= thr:
                out[j1 + k] = pw
    return " ".join(out)


# ---------------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------------

def run(cfg, peaks, seeds, word_set, tg_idx, run_id="r", selection="niche",
        corrector="dictionary", instrument=False, sample_every=200, keep_top=25):
    """cfg is a bfg_stage2.Stage2Config. corrector is used only when cfg.use_ecm is True."""
    s2._correction_cache.clear()  # deterministic cache; cleared so dictionaries never mix
    random.seed(cfg.seed)
    K = len(peaks)
    colon_fit = cfg.colon_fit()
    comp_cache = {}

    def components(s):
        if s not in comp_cache:
            comp_cache[s] = [s2._score_against(s, ts, tset) for ts, tset in peaks]
        return comp_cache[s]

    def assign(s):
        comps = components(s)
        best_i = max(range(K), key=lambda i: comps[i])
        return best_i, comps[best_i]

    next_id = [0]

    def new_id():
        next_id[0] += 1
        return next_id[0]

    population = [{"s": s, "src": "valley", "id": new_id(), "pid": 0} for s in seeds]
    # genealogy of survivors: id -> record
    geno = {}
    for p in population:
        pk, f = assign(p["s"])
        geno[p["id"]] = {"id": p["id"], "pid": 0, "g": -1, "cls": None, "mcls": None, "s": p["s"],
                         "m": None, "peak": pk, "fit": f, "ref": pk, "dcorr": 0.0, "dmut": 0.0}

    rows = []
    colonized, colonization_source, colonizer_id = {}, {}, {}
    last_new_colonization = 0
    n_offspring = n_corrected = n_changed = n_eligible = 0
    agg = defaultdict(lambda: [0, 0.0, 0.0, 0, 0, 0, 0, 0, 0.0, 0.0, 0.0, 0, 0])
    # agg[(cls, band)] = [n, sum_dcorr, sum_dcorr2, kept, cf_kept_M, redirect, revert,
    #                     partial_overwrite, sum_dPM, sum_dMC, sum_dPC, n_restored_any, n_novel_any]
    hist = defaultdict(lambda: defaultdict(int))  # (cls) -> dcorr bin -> count
    mut_agg = defaultdict(lambda: [0, 0.0, 0])  # (mcls, band) -> [n, sum_dmut, kept]
    samples, top_corr, top_mut = [], [], []
    n_steps_per_gen = []

    for g in range(cfg.max_generations):
        offspring = []
        for p in population:
            ps = p["s"]
            for _ in range(cfg.children_per_parent):
                cs = mutate_cs = s2.mutate(ps, cfg.mutation_scalar)
                n_offspring += 1
                if cfg.use_ecm:
                    if corrector == "dictionary":
                        cs = s2.correct(cs, word_set, tg_idx)
                    elif corrector == "proofread":
                        cs = proofread(cs, ps, word_set)
                    else:
                        raise ValueError(corrector)
                    n_corrected += 1
                o = {"s": cs, "src": p.get("loc", "valley"), "pid": p["id"], "m": mutate_cs,
                     "pstr": ps}
                offspring.append(o)

        for o in offspring:
            o["peak"], o["fit"] = assign(o["s"])

        # ---------------- selection ----------------
        slot_cut, valley_cut, global_cut = {}, None, None
        if selection == "niche":
            by_peak = defaultdict(list)
            for o in offspring:
                by_peak[o["peak"]].append(o)
            in_slot, leftover = [], []
            for pk, members in by_peak.items():
                members.sort(key=lambda o: o["fit"], reverse=True)
                keep = members[:cfg.slots_per_peak]
                slot_cut[pk] = keep[-1]["fit"] if len(members) >= cfg.slots_per_peak else -1.0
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
                    valley_cut = valley[-1]["fit"] if len(leftover) >= cfg.valley_capacity else -1.0
                for o in valley:
                    o["loc"] = "valley"
            else:
                valley = []
            survivors = in_slot + valley
        elif selection == "global":
            n_keep = K * cfg.slots_per_peak + cfg.valley_capacity
            offspring_sorted = sorted(offspring, key=lambda o: o["fit"], reverse=True)
            in_slot = offspring_sorted[:n_keep]
            global_cut = in_slot[-1]["fit"] if len(offspring_sorted) >= n_keep else -1.0
            for o in in_slot:
                o["loc"] = o["peak"]
            valley = []
            survivors = in_slot
        else:
            raise ValueError(selection)

        # ---------------- colonization ----------------
        new_this_gen = False
        for o in in_slot:
            pk = o["peak"]
            if pk not in colonized and o["fit"] >= colon_fit:
                colonized[pk] = g
                src = o["src"]
                colonization_source[pk] = "valley" if src == "valley" else (
                    "in_situ" if src == pk else f"peak:{src}")
                o["colonizer"] = pk
                new_this_gen = True
        if new_this_gen:
            last_new_colonization = g

        fits = [o["fit"] for o in survivors]
        peaks_colonized = len(colonized)
        rows.append({
            "run_id": run_id, "generation": g,
            "mutation_scalar": cfg.mutation_scalar, "use_ecm": 1 if cfg.use_ecm else 0,
            "mean_fitness": round(sum(fits) / len(fits), 5) if fits else 0.0,
            "max_fitness": round(max(fits), 5) if fits else 0.0,
            "n_full_fit": sum(1 for f in fits if f >= cfg.exit_fitness),
            "peaks_colonized": peaks_colonized,
            "n_in_slot": len(in_slot), "n_valley": len(valley),
        })

        # ---------------- instrumentation (no random numbers) ----------------
        if instrument:
            kept_ids = set(id(o) for o in survivors)
            for idx, o in enumerate(offspring):
                kept = id(o) in kept_ids
                par = geno.get(o["pid"])
                ref = par["peak"] if par else assign(o["pstr"])[0]
                Rs, Rw = peaks[ref]
                P, M, C = o["pstr"], o["m"], o["s"]
                pband = band_of(par["fit"] if par else assign(P)[1])
                cls = -2
                dcorr = 0.0
                rec_extra = None
                # mutation accounting vs fixed reference (all conditions)
                if M != P:
                    TP = set(P.split()) & Rw
                    TM = set(M.split()) & Rw
                    gain, loss = bool(TM - TP), bool(TP - TM)
                    mcls = (1 if gain and not loss else 2 if loss and not gain else 3 if gain else 0)
                    fP = split_score(P, Rs, Rw)[2]
                    fM = split_score(M, Rs, Rw)[2]
                    dmut = fM - fP
                else:
                    mcls, dmut = 0, 0.0
                    fP = fM = None
                if cfg.use_ecm:
                    elig = has_eligible_nonword(M, word_set)
                    n_eligible += elig
                    if C == M:
                        cls = 0 if not elig else -1
                    else:
                        n_changed += 1
                        if fP is None:
                            fP = split_score(P, Rs, Rw)[2]
                        lM, wM, fM2 = split_score(M, Rs, Rw)
                        lC, wC, fC = split_score(C, Rs, Rw)
                        TP = set(P.split()) & Rw
                        TM = set(M.split()) & Rw
                        TC = set(C.split()) & Rw
                        restored = (TP - TM) & TC
                        novel = TC - TP - TM
                        if C == P:
                            cls = 1
                        elif restored and not novel:
                            cls = 2
                        elif novel and not restored:
                            cls = 3
                        elif novel and restored:
                            cls = 4
                        elif lC > lM:
                            cls = 5
                        elif lC < lM:
                            cls = 6
                        else:
                            cls = 7
                        dcorr = fC - fM2
                        dnet = fC - fP
                        # partial-word overwrite: a replaced nonword was closer to some word of R
                        # than its replacement
                        pov = 0
                        mt, ct = M.split(" "), C.split(" ")
                        if len(mt) == len(ct):
                            for a, b in zip(mt, ct):
                                if a != b and Rw:
                                    da = min(levenshtein(a, w) for w in Rw)
                                    db = min(levenshtein(b, w) for w in Rw)
                                    if da < db:
                                        pov = 1
                                        break
                        dPM, dMC, dPC = levenshtein(P, M), levenshtein(M, C), levenshtein(P, C)
                        pkM, fitM = assign(M)
                        redirect = int(pkM != o["peak"])
                        # approximate counterfactual retention of the uncorrected mutant
                        if selection == "global":
                            cfk = int(fitM >= global_cut)
                        else:
                            sc_ = slot_cut.get(pkM, -1.0)
                            if fitM >= sc_:
                                cfk = 1
                            elif cfg.valley_capacity <= 0:
                                cfk = 0
                            elif cfg.valley_reaper == "random":
                                cfk = 0  # probability handled in analysis (capacity / leftover)
                            else:
                                cfk = int(valley_cut is None or fitM >= valley_cut)
                        a = agg[(cls, pband)]
                        a[0] += 1; a[1] += dcorr; a[2] += dcorr * dcorr; a[3] += int(kept)
                        a[4] += cfk; a[5] += redirect; a[6] += int(C == P); a[7] += pov
                        a[8] += dPM; a[9] += dMC; a[10] += dPC; a[11] += int(bool(restored)); a[12] += int(bool(novel))
                        hist[cls][int(math.floor(dcorr / 0.01))] += 1
                        hk = int(hashlib.md5(f"{run_id}|{g}|{idx}".encode()).hexdigest()[:8], 16)
                        rec_extra = {"lM": lM, "wM": wM, "lC": lC, "wC": wC, "dnet": dnet,
                                     "dPM": dPM, "dMC": dMC, "dPC": dPC, "redirect": redirect,
                                     "restored": sorted(restored), "novel": sorted(novel),
                                     "pov": pov, "cfk": cfk}
                        if hk % sample_every == 0:
                            samples.append({"run_id": run_id, "g": g, "cls": cls, "band": pband,
                                            "ref": ref, "P": P, "M": M, "C": C, "dcorr": dcorr,
                                            "kept": int(kept), **rec_extra})
                ma = mut_agg[(mcls, pband)]
                ma[0] += 1; ma[1] += dmut; ma[2] += int(kept)
                if kept:
                    rec = {"id": new_id(), "pid": o["pid"], "g": g, "cls": cls, "mcls": mcls,
                           "s": C, "m": (M if M != C else None), "peak": o["peak"], "fit": o["fit"],
                           "ref": ref, "dcorr": dcorr, "dmut": dmut, "loc": o["loc"]}
                    if rec_extra:
                        rec.update(rec_extra)
                    o["id"] = rec["id"]
                    geno[rec["id"]] = rec
                    if cfg.use_ecm and cls > 0:
                        top_corr.append((dcorr, rec["id"]))
                    if M != P:
                        top_mut.append((dmut, rec["id"]))
                    if "colonizer" in o:
                        colonizer_id[o["colonizer"]] = rec["id"]
            if len(top_corr) > 4 * keep_top:
                top_corr = sorted(top_corr, reverse=True)[:keep_top]
            if len(top_mut) > 4 * keep_top:
                top_mut = sorted(top_mut, reverse=True)[:keep_top]
        else:
            for o in survivors:
                o["id"] = new_id()

        # stop conditions (as run_stage2 with stop_on_blanket=True, patience as configured)
        if peaks_colonized >= math.ceil(cfg.blanket_fraction * K):
            if cfg.stop_on_blanket:
                break
        if cfg.no_progress_patience and (g - last_new_colonization) >= cfg.no_progress_patience \
                and peaks_colonized > 0:
            break
        population = survivors
        if not population:
            break

    summary = {
        "peaks": K,
        "final_peaks_colonized": len(colonized),
        "per_peak_convergence": dict(colonized),
        "colonization_source": dict(colonization_source),
        "generations_run": rows[-1]["generation"] + 1 if rows else 0,
        "offspring_total": n_offspring,
        "offspring_corrected": n_corrected,
        "offspring_changed_by_corrector": n_changed if instrument else None,
        "offspring_with_eligible_nonword": n_eligible if instrument else None,
    }
    out = {"run_id": run_id, "rows": rows, "summary": summary}
    if instrument:
        out["instr"] = _finish_instrumentation(geno, colonizer_id, agg, hist, mut_agg, samples,
                                                top_corr, top_mut, keep_top, cfg)
    return out


def _finish_instrumentation(geno, colonizer_id, agg, hist, mut_agg, samples, top_corr, top_mut,
                            keep_top, cfg):
    # line of descent: union of ancestors of every colonizer
    lod_ids = set()
    lods = {}
    for pk, cid in colonizer_id.items():
        chain = []
        x = cid
        while x and x in geno:
            chain.append(x)
            lod_ids.add(x)
            x = geno[x]["pid"]
        lods[pk] = chain
    last_col_gen = max((geno[c]["g"] for c in colonizer_id.values()), default=-1)
    # background among survivors over the same generations (0..last colonization)
    bg = defaultdict(int)
    bg_m = defaultdict(int)
    lod_c = defaultdict(int)
    lod_m = defaultdict(int)
    for rid, r in geno.items():
        if r["g"] < 0 or r["g"] > last_col_gen:
            continue
        bg[r["cls"]] += 1
        bg_m[r["mcls"]] += 1
        if rid in lod_ids:
            lod_c[r["cls"]] += 1
            lod_m[r["mcls"]] += 1
    # event records on the lines of descent (with strings) for qualitative inspection
    lod_events = []
    for pk, chain in lods.items():
        for x in reversed(chain):
            r = geno[x]
            if r["g"] < 0:
                continue
            par = geno.get(r["pid"])
            lod_events.append({"peak_colonized": pk, "g": r["g"], "cls": r["cls"], "mcls": r["mcls"],
                               "P": par["s"] if par else None, "M": r["m"], "C": r["s"],
                               "fit": r["fit"], "ref": r["ref"], "nearest": r["peak"],
                               "dcorr": r["dcorr"], "dmut": r["dmut"],
                               "restored": r.get("restored"), "novel": r.get("novel")})

    def top(lst):
        outl = []
        for d, rid in sorted(lst, reverse=True)[:keep_top]:
            r = geno[rid]
            par = geno.get(r["pid"])
            outl.append({"delta": d, "g": r["g"], "cls": r["cls"], "mcls": r["mcls"],
                         "P": par["s"] if par else None, "M": r["m"], "C": r["s"], "ref": r["ref"],
                         "on_lod": int(rid in lod_ids), "restored": r.get("restored"),
                         "novel": r.get("novel")})
        return outl

    return {
        "agg": {f"{k[0]}|{k[1]}": v for k, v in agg.items()},
        "hist": {str(k): dict(v) for k, v in hist.items()},
        "mut_agg": {f"{k[0]}|{k[1]}": v for k, v in mut_agg.items()},
        "lod_class_counts": {str(k): v for k, v in lod_c.items()},
        "lod_mut_counts": {str(k): v for k, v in lod_m.items()},
        "bg_class_counts": {str(k): v for k, v in bg.items()},
        "bg_mut_counts": {str(k): v for k, v in bg_m.items()},
        "last_colonization_gen": last_col_gen,
        "n_lod_nodes": len(lod_ids),
        "lod_events": lod_events,
        "samples": samples,
        "top_corr": top(top_corr) if cfg.use_ecm else [],
        "top_mut": top(top_mut),
    }
