"""A5: cumulative attainment over a finite search, from existing first-attainment records.

N_r(t) = number of distinct targets reached by run r at or before generation t (0-based).
Runs stop early only when all five targets are reached, so carrying the final count forward
is exact. A(T) = (1/T) sum_{t=0}^{T-1} N_r(t): the mean number of targets attained over the
interval, equal to expected attainment at a uniformly distributed stopping time in [0, T).
T*Delta A(T) is the integrated difference in target-generations.
Restricted mean time to first (k-th) attainment within T: mean of min(T_k, T); every run is
observed to T or to blanket completion, so censoring is administrative at T and the
restricted mean equals the Kaplan-Meier restricted mean.
Writes outputs/a5_cumulative.json and outputs/a5_curves.csv.
"""
import csv, json, math, os, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
PROJECT = os.path.dirname(REV)
D = lambda *p: os.path.join(PROJECT, "data", *p)
OUT = os.path.join(REV, "outputs")


def load(folder):
    return list(csv.DictReader(open(D(folder, "stage2_summary.csv"))))


def times(r):
    return sorted(int(v) for v in json.loads(r["per_peak_convergence"] or "{}").values())


def N_curve(r, T):
    ts = times(r)
    n, out, i = 0, [], 0
    for t in range(T):
        while i < len(ts) and ts[i] <= t:
            i += 1
        out.append(i)
    return out


def ms(v):
    m = st.mean(v)
    se = st.stdev(v) / math.sqrt(len(v)) if len(v) > 1 else 0.0
    return m, se


def diff(a, b):
    (ma, sa), (mb, sb) = ms(a), ms(b)
    d = ma - mb
    se = math.sqrt(sa * sa + sb * sb)
    return {"ecm": round(ma, 4), "ecm_se": round(sa, 4), "noecm": round(mb, 4), "noecm_se": round(sb, 4),
            "diff": round(d, 4), "ci": [round(d - 1.96 * se, 4), round(d + 1.96 * se, 4)],
            "n_ecm": len(a), "n_noecm": len(b)}


def block(rows, T, label):
    E = [r for r in rows if r["use_ecm"] == "1"]
    N = [r for r in rows if r["use_ecm"] == "0"]
    for r in rows:
        assert int(r["generations_run"]) == T or int(r["final_peaks_colonized"]) == 5 or \
            int(r["generations_run"]) >= T, r["run_id"]
    res = {"label": label, "T": T}
    res["N_T"] = diff([N_curve(r, T)[-1] for r in E], [N_curve(r, T)[-1] for r in N])
    res["A_T"] = diff([st.mean(N_curve(r, T)) for r in E], [st.mean(N_curve(r, T)) for r in N])
    res["integrated_target_generations"] = {k: (round(v * T, 1) if isinstance(v, float) else
                                                ([round(x * T, 1) for x in v] if isinstance(v, list) else v))
                                            for k, v in res["A_T"].items() if k in ("diff", "ci")}
    for k in (1, 2):
        tk = lambda r: (times(r)[k - 1] + 1) if len(times(r)) >= k else T  # generations elapsed
        res[f"rmst_{k}"] = diff([min(tk(r), T) for r in E], [min(tk(r), T) for r in N])
        res[f"reached_{k}_by_T"] = {"ecm": sum(1 for r in E if len(times(r)) >= k and times(r)[k-1] < T),
                                    "noecm": sum(1 for r in N if len(times(r)) >= k and times(r)[k-1] < T),
                                    "n_ecm": len(E), "n_noecm": len(N)}
    # share of the area difference accumulated in successive fifths of the interval
    ce = [st.mean(N_curve(r, T)[t] for r in E) for t in range(T)]
    cn = [st.mean(N_curve(r, T)[t] for r in N) for t in range(T)]
    res["mean_curve_ecm_at"] = {t: round(ce[t - 1], 3) for t in (100, 200, 300, 400, 500, 1000, 1500) if t <= T}
    res["mean_curve_noecm_at"] = {t: round(cn[t - 1], 3) for t in (100, 200, 300, 400, 500, 1000, 1500) if t <= T}
    gaps = [a - b for a, b in zip(ce, cn)]
    res["max_gap"] = {"gap": round(max(gaps), 3), "generation": gaps.index(max(gaps)) + 1}
    return res, ce, cn


def main():
    os.makedirs(OUT, exist_ok=True)
    head = load("stage2_run2_fixed") + load("stage2_run2_v2")
    ext = load("asymptotic")
    results = {}
    results["headline_pooled_T500"], he, hn = block(head, 500, "headline pooled 320/condition")
    for sc in ("0.25", "0.5", "1.0", "1.5"):
        results[f"headline_scalar_{sc}_T500"], _, _ = block([r for r in head if r["mutation_scalar"] == sc], 500, sc)
    curves = {}
    for T in (500, 1000, 1500):
        results[f"extended_T{T}"], ce, cn = block(ext, T, "extended 80 runs") if T == 1500 else \
            block_trunc(ext, T)
        curves[T] = (ce, cn)
    # check: extended runs share seeds with stage2_run2_v2 and must agree up to generation 500
    v2 = {r["run_id"]: r for r in load("stage2_run2_v2")}
    agree = tot = 0
    for r in ext:
        if r["run_id"] in v2:
            tot += 1
            a = [t for t in times(r) if t < 500]
            b = [t for t in times(v2[r["run_id"]]) if t < 500]
            agree += (a == b)
    results["check_extended_vs_v2_first500"] = {"runs_compared": tot, "identical": agree}
    json.dump(results, open(os.path.join(OUT, "a5_cumulative.json"), "w"), indent=2)
    with open(os.path.join(OUT, "a5_curves.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["design", "generation", "mean_N_ecm", "mean_N_noecm"])
        for t in range(500):
            w.writerow(["headline_pooled", t + 1, round(he[t], 4), round(hn[t], 4)])
        ce, cn = curves[1500]
        for t in range(1500):
            w.writerow(["extended", t + 1, round(ce[t], 4), round(cn[t], 4)])
    print(json.dumps(results, indent=1)[:6000])


def block_trunc(rows, T):
    # extended runs evaluated over a shorter window [0, T)
    E = [r for r in rows if r["use_ecm"] == "1"]
    N = [r for r in rows if r["use_ecm"] == "0"]
    res = {"label": f"extended runs truncated at {T}", "T": T}
    res["N_T"] = diff([N_curve(r, T)[-1] for r in E], [N_curve(r, T)[-1] for r in N])
    res["A_T"] = diff([st.mean(N_curve(r, T)) for r in E], [st.mean(N_curve(r, T)) for r in N])
    ce = [st.mean(N_curve(r, T)[t] for r in E) for t in range(T)]
    cn = [st.mean(N_curve(r, T)[t] for r in N) for t in range(T)]
    return res, ce, cn


if __name__ == "__main__":
    main()
