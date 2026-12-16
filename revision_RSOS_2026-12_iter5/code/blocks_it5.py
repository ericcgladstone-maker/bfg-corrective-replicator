"""Job definitions for iteration 5 (docs/30_Iteration5_PLAN_2026-12-13.md), written before any iteration 5 run.
Configurations: the six close-cluster sets H0-H5 (dictionary U) and the original reference configuration HA
(dictionary W, target 13 as written), with the seed identifiers of the archived iteration 4 runs.
REPRO: re-run archived runs (replicates 0 and 1 of every archived arm) to test that the current code reproduces them.
RVTEST: random veto with q = 1 (must equal full correction exactly) and q = 0.5 smoke runs.
CAL: calibration of the veto probability on separate seeds (it5|CAL|...), excluded from all estimates.
RV: confirmatory random-veto arms RVR and RVI on the archived seeds, q fixed per configuration by the
calibration addendum (Q below, empty until then)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from blocks import J, U, W  # noqa: E402
from blocks_it4 import H_SETS, REF, N_H  # noqa: E402

CONFIGS = {k: H_SETS[k] for k in ("H0", "H1", "H2", "H3", "H4", "H5")}
CONFIGS["HA"] = REF
ARMS4 = [("D", True, None), ("Ronly", True, "novel"), ("Ionly", True, "restore"), ("none", False, None)]
CAL_Q = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7)
N_CAL = 10
Q = {"H0": {"RVR": 0.37, "RVI": 0.48}, "H1": {"RVR": 0.33, "RVI": 0.56}, "H2": {"RVR": 0.42, "RVI": 0.43}, "H3": {"RVR": 0.42, "RVI": 0.46}, "H4": {"RVR": 0.27, "RVI": 0.52}, "H5": {"RVR": 0.31, "RVI": 0.59}, "HA": {"RVR": 0.36, "RVI": 0.52}}  # filled by the calibration addendum: {config: {"RVR": q, "RVI": q}}


def _cfg(name):
    if name == "HA":
        return dict(dict_=W, respell=None, sid=lambda r: f"it4|HX|HA|{r:03d}", block="HX")
    return dict(dict_=U, respell=None, sid=lambda r: f"it4|H|{name}|{r:03d}", block="H")


def jobs(block):
    js = []
    if block == "REPRO":
        for name, peaks in CONFIGS.items():
            c = _cfg(name)
            for rep in (0, 1):
                for arm, ecm, veto in ARMS4:
                    js.append(J(c["block"], f"{name}_{arm}", rep, 1.0, ecm, peaks, dict_=c["dict_"], veto=veto,
                                respell=c["respell"], seed_run_id=c["sid"](rep)))
    elif block == "RVTEST":
        for name in ("H0", "HA"):
            c = _cfg(name)
            for rep in (0, 1):
                for q in (1.0, 0.5):
                    j = J("RVTEST", f"{name}_RV{q}", rep, 1.0, True, CONFIGS[name], dict_=c["dict_"],
                          respell=c["respell"], seed_run_id=c["sid"](rep))
                    j["rv_q"] = q
                    js.append(j)
    elif block == "CAL":
        for name, peaks in CONFIGS.items():
            c = _cfg(name)
            for rep in range(N_CAL):
                for q in CAL_Q:
                    j = J("CAL", f"{name}_q{q}", rep, 1.0, True, peaks, dict_=c["dict_"], respell=c["respell"],
                          seed_run_id=f"it5|CAL|{name}|{rep:03d}")
                    j["rv_q"] = q
                    js.append(j)
    elif block == "RV":
        assert Q, "veto probabilities are fixed by the calibration addendum before any RV run"
        for name, peaks in CONFIGS.items():
            c = _cfg(name)
            for rep in range(N_H):
                for arm in ("RVR", "RVI"):
                    j = J("RV", f"{name}_{arm}", rep, 1.0, True, peaks, dict_=c["dict_"], respell=c["respell"],
                          seed_run_id=c["sid"](rep))
                    j["rv_q"] = Q[name][arm]
                    js.append(j)
    return js
