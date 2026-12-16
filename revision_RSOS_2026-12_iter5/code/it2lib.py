"""Shared analysis helpers for iteration 2 (all numbers are computed from data/<block>/summary.csv)."""
import csv, json, math, os, random, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
Z = 1.959963984540054


def load(block):
    rows = list(csv.DictReader(open(os.path.join(REV, "data", block, "summary.csv"))))
    for r in rows:
        r["peaks_l"] = json.loads(r["peaks"])
        conv = {int(k): v for k, v in json.loads(r["per_peak_convergence"]).items()}
        r["first"] = {r["peaks_l"][k]: g for k, g in conv.items()}  # target index -> generation
        r["n500"] = sum(1 for g in conv.values() if g < 500)
        r["counts_d"] = json.loads(r["counts"]) if r.get("counts") else {}
        r["sc"] = float(r["mutation_scalar"])
        r["gens"] = int(r["generations_run"])
    return rows


def cell(rows, **kw):
    return [r for r in rows if all((r[k] == v) if not callable(v) else v(r[k]) for k, v in kw.items())]


def mean_ci(x):
    n = len(x)
    m = sum(x) / n
    se = (st.variance(x) / n) ** 0.5 if n > 1 else float("nan")
    return m, se


def diff(a, b):
    """Welch difference a - b with normal 95% interval."""
    ma, sa = mean_ci(a)
    mb, sb = mean_ci(b)
    d = ma - mb
    se = (sa ** 2 + sb ** 2) ** 0.5
    return {"a": round(ma, 3), "b": round(mb, 3), "diff": round(d, 3), "lo": round(d - Z * se, 3),
            "hi": round(d + Z * se, 3), "se": round(se, 4), "na": len(a), "nb": len(b)}


def did(a1, b1, a2, b2):
    """(a1 - b1) - (a2 - b2)."""
    # unrounded components (review R7: rounding before combining shifted bounds by 0.001)
    m = [mean_ci(x) for x in (a1, b1, a2, b2)]
    d = (m[0][0] - m[1][0]) - (m[2][0] - m[3][0])
    se = sum(v[1] ** 2 for v in m) ** 0.5
    return {"diff": round(d, 3), "lo": round(d - Z * se, 3), "hi": round(d + Z * se, 3)}


def wilson(k, n):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    den = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / den
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return c - h, c + h


def newcombe(k1, n1, k2, n2):
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    lo = d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return {"p1": round(p1, 3), "p2": round(p2, 3), "diff": round(d, 3), "lo": round(lo, 3),
            "hi": round(hi, 3), "k1": k1, "n1": n1, "k2": k2, "n2": n2}


def frac_retained(x, d, none, B=2000, seed="it2|boot"):
    """(mean x - mean none) / (mean d - mean none), percentile bootstrap over runs within arms."""
    rng = random.Random(seed)
    m = lambda v: sum(v) / len(v)
    est = (m(x) - m(none)) / (m(d) - m(none)) if m(d) != m(none) else float("nan")
    bs = []
    for _ in range(B):
        xs = [rng.choice(x) for _ in x]
        ds = [rng.choice(d) for _ in d]
        ns = [rng.choice(none) for _ in none]
        den = m(ds) - m(ns)
        if den > 0:
            bs.append((m(xs) - m(ns)) / den)
    bs.sort()
    lo = bs[int(0.025 * len(bs))] if bs else float("nan")
    hi = bs[int(0.975 * len(bs)) - 1] if bs else float("nan")
    return {"est": round(est, 3), "lo": round(lo, 3), "hi": round(hi, 3), "boot_valid": len(bs)}


def attained(rows, t, by=500):
    return [1 if (t in r["first"] and r["first"][t] < by) else 0 for r in rows]


def km_rmst(times, events, tau):
    """Kaplan-Meier restricted mean time to event up to tau; times are first-event generations or
    censoring generations. Returns (rmst, survival at tau)."""
    data = sorted(zip(times, events))
    n = len(data)
    s, t_prev, area, i = 1.0, 0, 0.0, 0
    at_risk = n
    while i < n:
        t = data[i][0]
        if t >= tau:
            break
        d = c = 0
        while i < n and data[i][0] == t:
            d += data[i][1]
            c += 1 - data[i][1]
            i += 1
        area += s * (t - t_prev)
        t_prev = t
        if at_risk > 0:
            s *= (1 - d / at_risk)
        at_risk -= d + c
    area += s * (tau - t_prev)
    return area, s
