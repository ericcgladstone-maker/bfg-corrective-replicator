"""Job definitions for the iteration-2 blocks. Each block is defined here before it is run
(see docs/10_Experimental_Program_PLAN_2026-12-11.md and its addenda)."""
import json, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
S5 = [0, 13, 16, 36, 84]
S4 = [0, 13, 36, 84]
# replication numbers and horizons (plan section 3; fixed in addendum 1 before blocks run)
A_N10, A_N05, B_N, SINGLE_GENS, E_N10, E_N05, F_N = 120, 60, 120, 1500, 60, 40, 60
# addendum 1 (after P0): single-target horizon 1000, single-target n 80 in B and D; C as below
SINGLE_GENS, B_SINGLE_N = 1000, 80
C1_N, C2_N, C2_SETS = 16, 40, 6  # addendum 2: C1 24 -> 16
RESPELL13 = {13: "first i would have you note this is an honorable man"}
W = {"base": "W"}
U = {"base": "U"}


def feats():
    return json.load(open(os.path.join(REV, "outputs", "target_features.json")))["features"]


def published_run_id(sc, ecm, rep):
    return f"s{sc}_ecm{int(ecm)}_top_fitness_vc200_sl10_{rep:02d}"


def J(block, arm, rep, sc, ecm, peaks, dict_=W, selection="niche", veto=None, fitness="standard",
      max_gens=500, respell=None, row_every=10, seed_run_id=None, tag=""):
    seed_run_id = seed_run_id or f"it2|{block}|s{sc}|{rep:03d}"
    rid = f"{block}|{arm}{tag}|s{sc}|{rep:03d}"
    return dict(run_id=rid, seed_run_id=seed_run_id, block=block, arm=arm, sc=sc, ecm=ecm,
                peaks=list(peaks), dict=dict_, selection=selection, veto=veto, fitness=fitness,
                max_gens=max_gens, respell=respell or {}, row_every=row_every)


def strata():
    F = feats()
    C = [f for f in F if f["n_missing_U"] == 0]
    M = [f for f in F if f["n_missing_U"] > 0]

    def terciles(fs):
        fs = sorted(fs, key=lambda f: (f["n_chars"], f["idx"]))
        n = len(fs)
        return [fs[:n // 3], fs[n // 3:2 * n // 3], fs[2 * n // 3:]]
    return C, M, terciles


def p0_targets():
    C, _, terc = strata()
    out = []
    for t, k in zip(terc([f for f in C if f["idx"] not in S5]), (3, 3, 2)):
        rng = random.Random(f"it2|P0|{len(out)}")
        out += [f["idx"] for f in rng.sample(t, k)]
    return out + [13, 16]


def _lev():
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(REV), "analysis"))
    import bfg_stage2 as s2
    return s2.levenshtein


def c2_sets():
    """Close-cluster sets (original rule: anchor plus its four nearest targets by edit distance),
    anchors and neighbors drawn from stratum C (all words in U), anchors excluding S5."""
    lev = _lev()
    F = feats()
    T = [f["target"] for f in F]
    C = [f["idx"] for f in F if f["n_missing_U"] == 0]
    pool = [i for i in C if i not in S5]
    anchors = random.Random("it2|C2|anchors").sample(pool, C2_SETS)
    out = []
    for a in anchors:
        nb = sorted((i for i in C if i != a), key=lambda i: (lev(T[a], T[i]), i))[:4]
        out.append(sorted([a] + nb))
    return out


def c1_targets():
    """(target, respell, tag): every member of the C2 sets, the S5 targets (13 respelled, and 13 as
    written, whose word honourable is absent from U), and a stratified draw of six stratum-M targets
    (two per length tercile), which keep their missing words."""
    _, M, terc = strata()
    members = sorted(set(i for cl in c2_sets() for i in cl) | set(S5))
    out = [(t, RESPELL13 if t == 13 else None, "r" if t == 13 else "") for t in members]
    out.append((13, None, "asis"))
    Mpool = [f for f in M if f["idx"] not in members]
    for k, tt in enumerate(terc(Mpool)):
        for f in random.Random(f"it2|C1|M|{k}").sample(tt, 2):
            out.append((f["idx"], None, "m"))
    return out


def jobs(block):
    js = []
    if block == "V0":
        for rep in range(4):
            for sc in (1.0, 0.5):
                for ecm in (True, False):
                    rid = published_run_id(sc, ecm, rep)
                    j = J("V0", "ref", rep, sc, ecm, S5, row_every=1, seed_run_id=rid)
                    j["run_id"] = "V0ref|" + rid
                    js.append(j)
                    rid2 = "global250_" + rid
                    j = J("V0", "global", rep, sc, ecm, S5, selection="global", row_every=1, seed_run_id=rid2)
                    j["run_id"] = "V0glob|" + rid2
                    js.append(j)
        for rep in range(4):  # single-target architecture equivalence
            for sel in ("niche", "global"):
                js.append(J("V0", f"single13_{sel}", rep, 1.0, True, [13], selection=sel, row_every=1))
    elif block == "P0":
        for t in p0_targets():
            for ecm in (True, False):
                for rep in range(6):
                    js.append(J("P0", f"t{t}_{'D' if ecm else 'none'}", rep, 1.0, ecm, [t], dict_=U,
                                respell=RESPELL13 if t == 13 else None, max_gens=1500))
    elif block == "A":
        arms = [("D", True, None), ("Ronly", True, "novel"), ("Ionly", True, "restore"),
                ("DmT", True, "target_novel"), ("DmN", True, "nontarget_novel"), ("Drev", True, "reversion"),
                ("none", False, None)]
        for sc, n, keep in ((1.0, A_N10, None), (0.5, A_N05, ("D", "Ronly", "DmT", "Drev", "none"))):
            for arm, ecm, veto in arms:
                if keep and arm not in keep:
                    continue
                for rep in range(n):
                    js.append(J("A", arm, rep, sc, ecm, S5, veto=veto))
    elif block == "B":
        for rep in range(B_N):
            for ecm in (True, False):
                a = "D" if ecm else "none"
                for nm, st in (("S5", S5), ("S4", S4)):
                    for sel in ("niche", "global"):
                        js.append(J("B", f"{nm}_{sel}_{a}", rep, 1.0, ecm, st, selection=sel))
                if rep < B_SINGLE_N:
                    for t in S5:
                        js.append(J("B", f"single{t}_{a}", rep, 1.0, ecm, [t], max_gens=SINGLE_GENS))
    elif block == "D":
        for sc, n in ((1.0, A_N10), (0.5, A_N05)):
            for ecm in (True, False):
                for rep in range(n):
                    js.append(J("D", f"S5char_{'D' if ecm else 'none'}", rep, sc, ecm, S5, fitness="char",
                                seed_run_id=f"it2|A|s{sc}|{rep:03d}"))
        for t in (13, 16):
            for ecm in (True, False):
                for rep in range(B_SINGLE_N):
                    js.append(J("D", f"single{t}char_{'D' if ecm else 'none'}", rep, 1.0, ecm, [t], fitness="char",
                                max_gens=SINGLE_GENS, seed_run_id=f"it2|B|s1.0|{rep:03d}"))
    elif block == "E":
        act = sorted(set(w for i in S5 for w in feats()[i]["target"].split() if len(w) >= 2))
        for sc, qs, n in ((1.0, (0.25, 0.5, 1.0), E_N10), (0.5, (0.5, 1.0), E_N05)):
            for q in qs:
                for mode in ("reject", "recognize"):
                    for rep in range(n):
                        rem = sorted(random.Random(f"it2|E1|{q}|{rep}").sample(act, int(round(q * len(act)))))
                        js.append(J("E", f"E1_q{q}_{mode}", rep, sc, True, S5,
                                    dict_={"base": "W", "remove": rem, "mode": mode},
                                    seed_run_id=f"it2|A|s{sc}|{rep:03d}"))
        e2 = json.load(open(os.path.join(REV, "outputs", "e2_dictionary_sets.json")))
        for rep in range(E_N10):
            sid = f"it2|A|s1.0|{rep:03d}"
            js.append(J("E", "E2_targetonly", rep, 1.0, True, S5, dict_={"base": "T"}, seed_run_id=sid))
            js.append(J("E", "E2_noneighbors", rep, 1.0, True, S5,
                        dict_={"base": "W", "remove": e2["neighbors"], "mode": "reject"}, seed_run_id=sid))
            js.append(J("E", "E2_sizematched", rep, 1.0, True, S5,
                        dict_={"base": "W", "remove": e2["size_matched_random"], "mode": "reject"}, seed_run_id=sid))
    elif block == "C2":
        for k, cl in enumerate(c2_sets()):
            for ecm in (True, False):
                for rep in range(C2_N):
                    js.append(J("C2", f"set{k}_{'D' if ecm else 'none'}", rep, 1.0, ecm, cl, dict_=U))
    elif block == "C1":
        for t, resp, tag in c1_targets():
            for ecm in (True, False):
                for rep in range(C1_N):
                    js.append(J("C1", f"t{t}{tag}_{'D' if ecm else 'none'}", rep, 1.0, ecm, [t], dict_=U,
                                respell=resp, max_gens=SINGLE_GENS))
    elif block == "F":
        for ecm in (True, False):
            for rep in range(F_N):
                js.append(J("F", "D" if ecm else "none", rep, 1.0, ecm, S5, max_gens=3000, row_every=25))
    return js
