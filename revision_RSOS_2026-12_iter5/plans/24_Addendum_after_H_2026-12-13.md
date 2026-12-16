# Addendum after the H results (written 2026-12-13 00:12 EST, before any HX run)

## Why this follow-up was added

Experiment H did not support a general restoration × introduction interaction. The outcome-blind analysis (`outputs/H_results.json`) gave:
- set estimates of −0.108, 0.067, −0.008, 0.175, −0.092, and 0.250
- a fixed-effect pooled estimate of 0.036 (−0.046 to 0.118)

The plan's within-reference-set check, HR, gave −0.117 (−0.342 to 0.108). HR was not an exact replication of Block A, however. Block A used dictionary W (the published list, including 73 words added to it) with target 13 as written (honourable). HR used dictionary U with target 13 respelled (honorable). H therefore cannot show whether the Block A interaction (0.383, 0.147 to 0.620) replicates under its own conditions, or which of the two changes accompanies its absence in HR. This follow-up was added after the H results were seen. It is reported as such, and its rules are fixed here before any run.

## Design

- **Sets.** The reference set [0, 13, 16, 36, 84] at multiplier 1.0, 500 generations, with arms D, Ronly, Ionly, and none. Each set has 120 seeds, shared across arms within the set.
  - **HA:** dictionary W, target 13 as written. These are the Block A conditions with fresh seeds (`it4|HX|HA|<rep>`).
  - **HW:** dictionary W, target 13 respelled (`it4|HX|HW|<rep>`).
  - **HR**, already run in H: dictionary U, target 13 respelled.
- **Omitted cell.** The combination of dictionary U with target 13 as written is omitted, because honourable is absent from U and the corrector replaces it. That condition was characterized separately: target 13 was reached in 0 of 16 correcting runs.
- **Run count.** 960 runs, run concurrently with G, which does not affect either block's results.
- **Analysis.** `code/analyze_HX_it4.py`, written before any run.

## Rules

- **Exact replication.** HA replicates Block A if its interaction interval lies above zero. A pooled fixed-effect estimate of Block A and HA is reported in either case.
- **Attribution.** The contrast HA − HW isolates the spelling of target 13 under W, and HW − HR isolates dictionary W against U under the respelled target. Each is an unpaired normal difference between seed-paired set estimates. Neither contrast is used unless HA replicates. If HA does not replicate, Block A's interaction is reported as not reproduced with new seeds, and the two contrasts are reported only descriptively.
- **Multiplicity.** Three contrasts are reported, without adjustment, and are labeled as added after the H results.
