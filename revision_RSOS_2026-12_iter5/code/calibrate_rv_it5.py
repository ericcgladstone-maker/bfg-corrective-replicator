"""Calibration of the random-veto probability (docs/30, section 3), written before any CAL run.
Reads ONLY the counts, offspring totals, arm labels, and rv_q of the archived H/HX restricted arms and of the
CAL runs. No attainment field is read. Writes outputs/RV_calibration.json."""
import csv, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); REV = os.path.dirname(HERE)
ACC = ("restore", "intro_target", "intro_nontarget")
KEEP = ("arm", "counts", "offspring_total", "rv_q")


def rows(block):
    for r in csv.DictReader(open(os.path.join(REV, "data", block, "summary.csv"))):
        yield {k: r[k] for k in KEEP if k in r}


def acc(r):
    c = json.loads(r["counts"]); return sum(c.get(k, 0) for k in ACC)


def main():
    target = {}
    for blk in ("H", "HX"):
        for r in rows(blk):
            nm, arm = r["arm"].split("_", 1)
            if arm in ("Ronly", "Ionly") and (blk == "H" or nm == "HA") and nm != "HR":
                t = target.setdefault(nm, {}).setdefault(arm, [0, 0])
                t[0] += acc(r); t[1] += int(r["offspring_total"])
    cal = {}
    for r in rows("CAL"):
        nm = r["arm"].split("_", 1)[0]
        cal.setdefault(nm, []).append((float(r["rv_q"]), acc(r) / int(r["offspring_total"])))
    out = {}
    for nm in sorted(target):
        pts = cal[nm]; n = len(pts)
        mx = sum(q for q, _ in pts) / n; my = sum(y for _, y in pts) / n
        b = sum((q - mx) * (y - my) for q, y in pts) / sum((q - mx) ** 2 for q, _ in pts); a = my - b * mx
        res = {"n_cal": n, "intercept": a, "slope": b,
               "cal_mean_rate_by_q": {str(q): sum(y for qq, y in pts if qq == q) / sum(1 for qq, _ in pts if qq == q)
                                      for q in sorted({q for q, _ in pts})}}
        for arm, rv in (("Ronly", "RVR"), ("Ionly", "RVI")):
            tr = target[nm][arm][0] / target[nm][arm][1]
            q = min(1.0, max(0.05, (tr - a) / b))
            res[rv] = {"target_rate": tr, "q_raw": q, "q": round(q + 1e-12, 2)}
        out[nm] = res
    json.dump(out, open(os.path.join(REV, "outputs", "RV_calibration.json"), "w"), indent=1)
    print({k: (v["RVR"]["q"], v["RVI"]["q"]) for k, v in out.items()})


if __name__ == "__main__":
    main()
