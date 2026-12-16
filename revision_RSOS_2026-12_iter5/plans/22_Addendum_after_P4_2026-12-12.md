# Addendum after pilot P4 (written 2026-12-12 16:48 EST, before any confirmatory G run)

The pilot (400 runs, global selection, D and none, 20 runs each, 1,000 generations, seeds `it4|P4|…`) is excluded from all estimates. Its analysis is `code/analyze_G_it4.py pilot` → `outputs/P4_pursuit.json`. The pursued target, as defined in the plan, is pooled over both arms. Responders are the nine covered targets whose single-target intervals lay above zero.

| Set | Targets | Pursued target (40 runs) | Share pursuing a responder |
|-----|---------|--------------------------|----------------------------|
| G1 | 77, 86, 75, 13r, 11 | 11: 31, 86: 9 | 1.00 |
| G2 | 77, 86, 75, 11, 89 | 11: 25, 86: 13, 89: 2 | 0.95 (89 in 0.05) |
| G3 | 13r, 36, 45, 46, 64 | 45: 35, 46: 3, 13: 2 | 1.00 |
| H0 | 16, 31, 42, 61, 64 | 16: 40 | 0.00 |
| H1 | 11, 16, 37, 75, 89 | 16: 31, 11: 8, 89: 1 | 0.20 |
| H2 | 18, 60, 61, 77, 86 | 86: 39, 61: 1 | 0.975 |
| H3 | 7, 18, 36, 37, 87 | 18: 27, 7: 8, 37: 5 | 0.00 |
| H4 | 11, 45, 46, 70, 80 | 11: 40 | 1.00 |
| H5 | 9, 10, 73, 89, 92 | 89: 40 | 0.00 |
| K86 | 16, 45, 73, 86, 89 | 16: 36, 86: 2, 89: 2 | 0.05 |

## Decisions under the plan's rules

1. **Concentration.** G1 and G3 meet their premise. G2 does not: 89 was pursued in 2 of 40 runs, against the required 60 percent. Global selection in G2 concentrated on the responders 11 and 86 instead.
2. **Replacement decoy.** The decoy role requires a set that contains responders but in which global selection concentrates on a non-responder. K86 is the one set in the pilot with that property: it contains the responders 86 and 45, and its runs pursued the non-responder 16 in 36 of 40. K86 is therefore the decoy, labeled GK. The decoy contrast is now G1 minus GK, plus G3 minus GK, on the global correction effect on any target reached. This change to `analyze_G_it4.py` was made before any G run. The pre-addendum copy is `logs/analyze_G_it4_preaddendum.py`. GK is a close cluster, whereas G1 and G3 are dispersed, so the G1-minus-GK difference does not isolate pursued-target identity from geometry. It is reported as consistent or inconsistent with (T), not as an identified contrast.
3. **G2 retained as a secondary set.** G2 concentrated on responders (0.95), so it is run as a secondary responder-concentrated set and is reported but not used in the verdict. This reclassification follows from the pilot, not from any confirmatory result.
4. **Primary horizon.** In G1, 12 of 20 global runs with correction reached a target by generation 500, which is at least 30 percent, so the primary horizon is **500 generations**. Outcomes at 1,000 are reported as secondary.
5. **G4.** Two close-cluster sets met the 60 percent rule: H2 (pursued 86 in 39 of 40) and H4 (pursued 11 in 40 of 40). The plan anticipated at most one. Both are added, as G4 = H2 and G5 = H4, and reported as secondary close-cluster sets that concentrate on responders.
6. **Verdict rule.** The condition for (L) now requires the G3 interval, as well as G1's, to lie below its own niche effect, as the plan states. The earlier script applied that condition to G1 only.

## Confirmatory runs

The six sets, in run order, are G1, G3, GK, G2, G4, and G5. Each has 2 × 2 cells (D or none, niche or global), 120 runs per cell, and 1,000 generations, with dictionary U and seeds `it4|G|<set>|<rep>` shared across the four cells. That is 2,880 runs. The pilot counts by arm, which are not estimates, are kept in `outputs/P4_pursuit.json` and are not reported as results.

The new hashes are recorded in docs/21 below the original record.
