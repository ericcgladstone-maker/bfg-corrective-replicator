"""Rows of ESM Tables S15 and S16 (random-veto control), computed from outputs/RV_results.json and
outputs/RV_calibration.json. No value is typed by hand. Half-up rounding as in si_tables_it4."""
from si_tables_it4 import O, n, ci

ORDER = [("HA", "Reference set, default dictionary")] + [(f"H{k}", f"Set {k + 1}") for k in range(6)]


def table_s15():
    R, Q = O("RV_results.json"), O("RV_calibration.json")
    rows = [["Configuration", "q (RVR, RVI)", "R only", "RVR", "I only", "RVI",
             "R only − RVR", "I only − RVI"]]
    for k, lab in ORDER:
        c = R["configs"][k]; m = c["means500"]
        rows.append([lab, f"{Q[k]['RVR']['q']:.2f}, {Q[k]['RVI']['q']:.2f}", n(m["Ronly"]), n(m["RVR"]), n(m["Ionly"]), n(m["RVI"]),
                     ci(c["dR"]["est"], c["dR"]["lo"], c["dR"]["hi"]), ci(c["dI"]["est"], c["dI"]["lo"], c["dI"]["hi"])])
    p = R["pooled"]
    rows.append(["Sets 1 to 6, fixed effect", "", "", "", "", "", ci(p["dR"]["fe"], p["dR"]["fe_lo"], p["dR"]["fe_hi"]),
                 ci(p["dI"]["fe"], p["dI"]["fe_lo"], p["dI"]["fe_hi"])])
    rows.append(["Sets 1 to 6, unweighted mean (t, 5 df)", "", "", "", "", "", ci(p["dR"]["unw"], p["dR"]["unw_lo"], p["dR"]["unw_hi"]),
                 ci(p["dI"]["unw"], p["dI"]["unw_lo"], p["dI"]["unw_hi"])])
    return rows


def table_s16():
    R = O("RV_results.json")
    rows = [["Configuration", "Full", "R only", "RVR", "I only", "RVI", "RVR / R only",
             "RVI / I only"]]
    for k, lab in ORDER:
        e = R["configs"][k]["exposure"]
        rows.append([lab] + [n(1000 * e[a]["acc_per_offspring"], 1) for a in ("D", "Ronly", "RVR", "Ionly", "RVI")]
                    + [n(e["ratio_RVR_to_Ronly"], 2), n(e["ratio_RVI_to_Ionly"], 2)])
    pr = R["pooled_exposure_ratio"]
    rows.append(["Sets 1 to 6, pooled", "", "", "", "", "", n(pr["RVR"], 2), n(pr["RVI"], 2)])
    return rows
