"""Post hoc (iteration 3, added in response to the iteration 3 external review; no new runs).
(1) Block F: per-target restricted mean time to first attainment within 3,000 generations and per-target
    attainment at 3,000, correction (D) versus none, with bootstrap (RMST) and Newcombe (proportion) intervals.
(2) Block B: restricted mean time to the first attainment of any target within 500 generations, all runs,
    for each retention architecture and target set, with bootstrap intervals.
(3) Block A: ratio-scale check of the restoration x introduction interaction."""
import json, os, random
from it2lib import load, km_rmst, newcombe, REV

B_BOOT = 4000


def rmst_rows(rows, t_fn, tau):
    times, ev = [], []
    for r in rows:
        g = t_fn(r)
        if g is not None and g < tau:
            times.append(g); ev.append(1)
        else:
            times.append(min(r["gens"], tau)); ev.append(0)
    return km_rmst(times, ev, tau)[0]


def boot_diff(a, b, t_fn, tau, seed):
    rnd = random.Random(seed)
    est = rmst_rows(a, t_fn, tau) - rmst_rows(b, t_fn, tau)
    ds = sorted(rmst_rows([rnd.choice(a) for _ in a], t_fn, tau) - rmst_rows([rnd.choice(b) for _ in b], t_fn, tau)
                for _ in range(B_BOOT))
    return round(rmst_rows(a, t_fn, tau), 1), round(rmst_rows(b, t_fn, tau), 1), round(est, 1), round(ds[int(0.025 * B_BOOT)], 1), round(ds[int(0.975 * B_BOOT) - 1], 1)


out = {}
F = load("F")
fd = [r for r in F if r["arm"] == "D"]
fn = [r for r in F if r["arm"] == "none"]
assert len(fd) == 60 and len(fn) == 60, (len(fd), len(fn), sorted({r["arm"] for r in F}))
out["F_per_target"] = {}
for t in (0, 13, 16, 36, 84):
    f = lambda r, t=t: r["first"].get(t)
    rm = boot_diff(fd, fn, f, 3000, f"it3|F|{t}")
    kd = sum(1 for r in fd if t in r["first"] and r["first"][t] < 3000)
    kn = sum(1 for r in fn if t in r["first"] and r["first"][t] < 3000)
    out["F_per_target"][t] = {"rmst_D": rm[0], "rmst_none": rm[1], "rmst_diff": rm[2], "rmst_lo": rm[3], "rmst_hi": rm[4],
                              "k3000_D": kd, "k3000_none": kn, "prop": newcombe(kd, 60, kn, 60)}
Bb = load("B")
out["B_first_any"] = {}
for cellname in ("S5_niche", "S5_global", "S4_niche", "S4_global"):
    a = [r for r in Bb if r["arm"] == cellname + "_D"]
    b = [r for r in Bb if r["arm"] == cellname + "_none"]
    if not a:
        continue
    f = lambda r: min(r["first"].values()) if r["first"] else None
    rm = boot_diff(a, b, f, 500, f"it3|B|{cellname}")
    out["B_first_any"][cellname] = {"n": [len(a), len(b)], "rmst_D": rm[0], "rmst_none": rm[1], "diff": rm[2], "lo": rm[3], "hi": rm[4],
                                     "any_D": sum(1 for r in a if r["first"] and min(r["first"].values()) < 500),
                                     "any_none": sum(1 for r in b if r["first"] and min(r["first"].values()) < 500)}
# global selection without target 16: which target was reached (each run reaches at most one)
g = {arm: [r for r in Bb if r["arm"] == arm] for arm in ("S4_global_D", "S4_global_none")}
out["B_S4_global_target_shift"] = {t: newcombe(sum(1 for r in g["S4_global_D"] if t in r["first"] and r["first"][t] < 500), 120,
                                                sum(1 for r in g["S4_global_none"] if t in r["first"] and r["first"][t] < 500), 120)
                                   for t in (0, 84)}
A = json.load(open(os.path.join(REV, "outputs", "A_interaction_posthoc.json")))["means"]
out["A_ratio_scale"] = {"R_over_none": round(A["Ronly"] / A["none"], 3), "I_over_none": round(A["Ionly"] / A["none"], 3),
                        "product": round(A["Ronly"] * A["Ionly"] / A["none"] ** 2, 3), "D_over_none": round(A["D"] / A["none"], 3)}
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(REV, "outputs", "timing_posthoc_it3.json"), "w"), indent=1)
