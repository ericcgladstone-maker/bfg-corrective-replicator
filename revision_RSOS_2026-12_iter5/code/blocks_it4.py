"""Job definitions for iteration 4 (docs/20_Iteration4_PLAN_2026-12-12.md), written before any run.
H: four-arm restricted-corrector replication on six close-cluster sets plus the respelled reference set.
P4: pilot of target pursuit under global selection (excluded from confirmatory estimates).
G: correction x retention architecture on responder-only and decoy sets (sets fixed in the plan;
   G4 and the primary horizon fixed by an addendum after P4)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from blocks import J, U, W, c2_sets, RESPELL13  # noqa: E402

N_H, N_P4, N_G = 120, 20, 120
REF = [0, 13, 16, 36, 84]
H_SETS = {f"H{k}": s for k, s in enumerate(c2_sets())}
H_SETS["HR"] = REF
G_SETS_PLAN = {"G1": [77, 86, 75, 13, 11], "G2": [77, 86, 75, 11, 89], "G3": [13, 36, 45, 46, 64]}
K86 = [16, 45, 73, 86, 89]
# Addendum docs/22 (after P4, before any confirmatory run): G2 failed its decoy premise (89 pursued in 5% of
# pilot global runs) and is replaced as decoy by K86 (GK; non-responder 16 pursued in 90%). G2, which concentrated
# on responders (95%), is kept as a secondary responder-concentrated set. H2 and H4 met the G4 rule (97.5% and 100%
# pursuing a responder) and are added as G4 and G5. Primary sets are listed first so that they run first.
G_SETS = {"G1": G_SETS_PLAN["G1"], "G3": G_SETS_PLAN["G3"], "GK": K86,
          "G2": G_SETS_PLAN["G2"], "G4": [18, 60, 61, 77, 86], "G5": [11, 45, 46, 70, 80]}
G4 = G_SETS["G4"]


def _resp(peaks):
    return RESPELL13 if 13 in peaks else None


def jobs(block):
    js = []
    if block == "VAL4":  # reproduce four stored Block A runs exactly
        for arm, ecm, veto in (("D", True, None), ("none", False, None)):
            for rep in (0, 1):
                js.append(J("A", arm, rep, 1.0, ecm, REF, veto=veto))
    elif block == "H":
        arms = [("D", True, None), ("Ronly", True, "novel"), ("Ionly", True, "restore"), ("none", False, None)]
        for name, peaks in H_SETS.items():
            for rep in range(N_H):
                sid = f"it4|H|{name}|{rep:03d}"
                for arm, ecm, veto in arms:
                    js.append(J("H", f"{name}_{arm}", rep, 1.0, ecm, peaks, dict_=U, veto=veto,
                                respell=_resp(peaks), seed_run_id=sid))
    elif block == "P4":
        sets = dict(G_SETS_PLAN, K86=K86, **{k: v for k, v in H_SETS.items() if k != "HR"})
        for name, peaks in sets.items():
            for rep in range(N_P4):
                sid = f"it4|P4|{name}|{rep:03d}"
                for arm, ecm in (("D", True), ("none", False)):
                    js.append(J("P4", f"{name}_global_{arm}", rep, 1.0, ecm, peaks, dict_=U, selection="global",
                                respell=_resp(peaks), seed_run_id=sid, max_gens=1000, row_every=25))
    elif block == "G":
        sets = dict(G_SETS)
        for name, peaks in sets.items():
            for rep in range(N_G):
                sid = f"it4|G|{name}|{rep:03d}"
                for sel in ("niche", "global"):
                    for arm, ecm in (("D", True), ("none", False)):
                        js.append(J("G", f"{name}_{sel}_{arm}", rep, 1.0, ecm, peaks, dict_=U, selection=sel,
                                    respell=_resp(peaks), seed_run_id=sid, max_gens=1000, row_every=25))
    elif block == "HX":  # addendum docs/24, added after the H results: reference set under dictionary W
        arms = [("D", True, None), ("Ronly", True, "novel"), ("Ionly", True, "restore"), ("none", False, None)]
        for name, resp in (("HA", None), ("HW", RESPELL13)):  # HA = Block A conditions; HW = W with 13 respelled
            for rep in range(N_H):
                sid = f"it4|HX|{name}|{rep:03d}"
                for arm, ecm, veto in arms:
                    js.append(J("HX", f"{name}_{arm}", rep, 1.0, ecm, REF, dict_=W, veto=veto, respell=resp, seed_run_id=sid))
    return js
