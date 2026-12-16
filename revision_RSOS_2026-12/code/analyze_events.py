"""A1 analysis: event-level mechanism of correction (pre-specified in docs/01_Analysis_Plan).

Reads data/a1/instr/*.json.gz (instrumented re-executions of the published stage2_run2_v2 runs)
and data/a2/instr (proofreading arm). All estimates are computed per run, then summarized
across runs (mean and 95% normal interval over runs); the run is the independent unit.

Outputs: outputs/a1_events.json, outputs/a1_examples.md
"""
import csv, glob, gzip, json, math, os, statistics as st
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
OUT = os.path.join(REV, "outputs")
CLS = {1: "exact_reversion", 2: "restoration", 3: "novel_component", 4: "restoration_and_novel",
       5: "char_gain_no_word_change", 6: "char_loss_no_word_change", 7: "no_fitness_change"}
BANDS = ["<0.80", "0.80-0.90", "0.90-0.95", ">=0.95"]


def mci(v):
    v = [x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))]
    if not v:
        return None
    m = st.mean(v)
    se = st.stdev(v) / math.sqrt(len(v)) if len(v) > 1 else float("nan")
    return {"mean": round(m, 4), "ci": [round(m - 1.96 * se, 4), round(m + 1.96 * se, 4)], "n_runs": len(v)}


def load_dir(d):
    out = {}
    summ = {r["run_id"]: r for r in csv.DictReader(open(os.path.join(d, "summary.csv")))}
    for f in sorted(glob.glob(os.path.join(d, "instr", "*.json.gz"))):
        rid = os.path.basename(f)[:-8]
        out[rid] = (json.load(gzip.open(f, "rt")), summ.get(rid))
    return out


def per_run_event_stats(ins):
    agg = ins["agg"]
    tot = defaultdict(lambda: [0] * 13)
    byband = defaultdict(lambda: defaultdict(lambda: [0] * 13))
    for k, v in agg.items():
        c, b = (int(x) for x in k.split("|"))
        for i, x in enumerate(v):
            tot[c][i] += x
            byband[b][c][i] += x
    n_all = sum(v[0] for v in tot.values())
    res = {"n_events": n_all}
    for c in CLS:
        v = tot.get(c, [0] * 13)
        res[f"share_{c}"] = v[0] / n_all if n_all else None
        res[f"mean_dcorr_{c}"] = v[1] / v[0] if v[0] else None
        res[f"kept_{c}"] = v[3] / v[0] if v[0] else None
        res[f"cfkept_{c}"] = v[4] / v[0] if v[0] else None
    allv = [sum(tot[c][i] for c in tot) for i in range(13)]
    res["mean_dcorr_all"] = allv[1] / n_all if n_all else None
    res["kept_all"] = allv[3] / n_all if n_all else None
    res["cfkept_all"] = allv[4] / n_all if n_all else None
    res["share_redirect"] = allv[5] / n_all if n_all else None
    res["share_partial_overwrite"] = allv[7] / n_all if n_all else None
    res["share_restored_any"] = allv[11] / n_all if n_all else None
    res["share_novel_any"] = allv[12] / n_all if n_all else None
    res["share_improve"] = sum(tot[c][0] for c in (2, 3, 4, 5)) / n_all if n_all else None
    res["mean_dPM"] = allv[8] / n_all if n_all else None
    res["mean_dMC"] = allv[9] / n_all if n_all else None
    res["mean_dPC"] = allv[10] / n_all if n_all else None
    for b in range(4):
        nb = sum(v[0] for v in byband[b].values())
        res[f"band{b}_n"] = nb
        for c in CLS:
            res[f"band{b}_share_{c}"] = byband[b][c][0] / nb if nb else None
            res[f"band{b}_kept_{c}"] = byband[b][c][3] / byband[b][c][0] if byband[b][c][0] else None
        nb_all = [sum(byband[b][c][i] for c in byband[b]) for i in range(13)]
        res[f"band{b}_kept_all"] = nb_all[3] / nb if nb else None
        res[f"band{b}_cfkept_all"] = nb_all[4] / nb if nb else None
        res[f"band{b}_mean_dcorr"] = nb_all[1] / nb if nb else None
    return res


def lod_acquisitions(ins, peaks):
    """Walk each colonizing lineage with the colonized target as a FIXED reference and count,
    per step, target words acquired by mutation (in M not P, kept in C), introduced by correction
    (in C, not in P or M), restored by correction (in P, lost in M, back in C), and lost."""
    res = defaultdict(int)
    steps = 0
    by_peak = defaultdict(list)
    for e in ins["lod_events"]:
        by_peak[e["peak_colonized"]].append(e)
    for pk, evs in by_peak.items():
        Rw = set(peaks[int(pk)].split())
        for e in evs:
            if e["P"] is None:
                continue
            steps += 1
            P, C = e["P"], e["C"]
            M = e["M"] if e["M"] is not None else C
            TP, TM, TC = (set(s.split()) & Rw for s in (P, M, C))
            res["mut_gain"] += len((TM - TP) & TC)
            res["corr_novel"] += len(TC - TP - TM)
            res["corr_restore"] += len((TP - TM) & TC)
            res["lost_net"] += len(TP - TC)
            res["mut_loss_unrepaired"] += len((TP - TM) - TC)
            res["steps_corr_changed"] += int(e["M"] is not None and e["M"] != C)
            res["steps"] += 1
    res["lineages"] = len(by_peak)
    return dict(res)


def summarize_group(items, peaks, with_corr=True):
    per = [per_run_event_stats(ins) for ins, _ in items] if with_corr else []
    keys = per[0].keys() if per else []
    out = {"n_runs": len(items)}
    if with_corr:
        out["events"] = {k: mci([p[k] for p in per]) for k in keys}
        exp = []
        for ins, s in items:
            exp.append(int(s["offspring_changed_by_corrector"]) / int(s["offspring_total"]))
        out["exposure_changed"] = mci(exp)
    # line of descent versus background class composition (runs with >=1 colonization)
    lod_rat = defaultdict(list)
    lod_share = defaultdict(list)
    bg_share = defaultdict(list)
    mut_lod = defaultdict(list)
    mut_bg = defaultdict(list)
    acq = defaultdict(list)
    for ins, s in items:
        if ins["last_colonization_gen"] < 0:
            continue
        L = {int(k): v for k, v in ins["lod_class_counts"].items() if k != "None"}
        B = {int(k): v for k, v in ins["bg_class_counts"].items() if k != "None"}
        nL, nB = sum(L.values()), sum(B.values())
        keys = set(L) | set(B)
        for c in keys:
            sl, sb = L.get(c, 0) / nL, B.get(c, 0) / nB
            lod_share[c].append(sl)
            bg_share[c].append(sb)
        # any correction change (class >= 1) on LOD versus background
        lod_share["any_corr"].append(sum(v for c, v in L.items() if c >= 1) / nL)
        bg_share["any_corr"].append(sum(v for c, v in B.items() if c >= 1) / nB)
        ML = {int(k): v for k, v in ins["lod_mut_counts"].items() if k != "None"}
        MB = {int(k): v for k, v in ins["bg_mut_counts"].items() if k != "None"}
        for c in (0, 1, 2, 3):
            mut_lod[c].append(ML.get(c, 0) / sum(ML.values()))
            mut_bg[c].append(MB.get(c, 0) / sum(MB.values()))
        a = lod_acquisitions(ins, peaks)
        for k, v in a.items():
            acq[k].append(v)
        if a.get("lineages"):
            for k in ("mut_gain", "corr_novel", "corr_restore", "lost_net", "mut_loss_unrepaired",
                      "steps", "steps_corr_changed"):
                acq[k + "_per_lineage"].append(a.get(k, 0) / a["lineages"])
            gained = a.get("mut_gain", 0) + a.get("corr_novel", 0)
            if gained:
                acq["share_acquisitions_by_correction"].append(a.get("corr_novel", 0) / gained)
    out["lod_share"] = {str(c): mci(v) for c, v in lod_share.items()}
    out["bg_share"] = {str(c): mci(v) for c, v in bg_share.items()}
    out["mut_lod_share"] = {str(c): mci(v) for c, v in mut_lod.items()}
    out["mut_bg_share"] = {str(c): mci(v) for c, v in mut_bg.items()}
    out["lod_acquisitions"] = {k: mci(v) for k, v in acq.items()}
    out["n_runs_with_colonization"] = len(lod_share.get("any_corr", []))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    man = json.load(open(os.path.join(REV, "data", "a1", "manifest.json")))
    peaks = man["peaks"]
    runs = load_dir(os.path.join(REV, "data", "a1"))
    res = {}
    for sc in ("0.5", "1.0", "1.5"):
        for ecm in ("1", "0"):
            items = [v for k, v in runs.items() if k.startswith(f"s{sc}_ecm{ecm}_")]
            if items:
                res[f"s{sc}_ecm{ecm}"] = summarize_group(items, peaks, with_corr=(ecm == "1"))
    a2 = os.path.join(REV, "data", "a2")
    if os.path.exists(os.path.join(a2, "summary.csv")):
        pr = load_dir(a2)
        for sc in ("0.5", "1.0"):
            items = [v for k, v in pr.items() if k.startswith(f"proof_s{sc}_")]
            if items:
                res[f"proof_s{sc}"] = summarize_group(items, peaks, with_corr=True)
    json.dump(res, open(os.path.join(OUT, "a1_events.json"), "w"), indent=1)
    # qualitative examples: largest single-step gains under correction vs mutation alone
    lines = ["# A1 qualitative examples (generated by analyze_events.py)", ""]
    for key, label in (("s1.0_ecm1", "Correction, multiplier 1.0"), ("s1.0_ecm0", "No correction, multiplier 1.0")):
        items = [v for k, v in runs.items() if k.startswith(key.replace("_ecm", "_ecm") + "_")]
        pool = []
        for ins, s in items:
            for t in (ins["top_corr"] if key.endswith("ecm1") else ins["top_mut"]):
                pool.append((t["delta"], s["run_id"], t))
        pool.sort(key=lambda z: -z[0])
        lines.append(f"## {label}: ten largest single-step fitness gains among retained offspring")
        lines.append("")
        for d, rid, t in pool[:10]:
            lines.append(f"- {rid} gen {t['g']}, class {t['cls']}, delta {d:.3f}, on line of descent: {t['on_lod']}")
            lines.append(f"  - P: `{t['P']}`")
            if t["M"]:
                lines.append(f"  - M: `{t['M']}`")
            lines.append(f"  - C: `{t['C']}`")
            lines.append(f"  - reference target: `{peaks[t['ref']]}`; restored {t.get('restored')}, novel {t.get('novel')}")
        lines.append("")
    open(os.path.join(OUT, "a1_examples.md"), "w").write("\n".join(lines))
    print("wrote", os.path.join(OUT, "a1_events.json"))


if __name__ == "__main__":
    main()
