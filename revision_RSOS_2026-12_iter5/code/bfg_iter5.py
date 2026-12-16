"""BFG I, iteration 5: random-veto (correction-exposure) control. docs/30_Iteration5_PLAN_2026-12-13.md.

Adds one corrector variant without modifying bfg_iter2.py or the simulation core. The unchanged dictionary
corrector proposes a replacement for each non-dictionary word exactly as in every other arm (same candidate
list, same draw from the main random stream). Each proposed replacement (replacement differs from the mutant
word) is then kept with probability q and vetoed otherwise, by a draw from a SEPARATE random stream
random.Random(veto_seed), so the main stream is consumed exactly as by the full corrector on the same input.
The veto ignores whether the replacement is a restoration (word present in the parent) or an introduction.
With q = 1 the arm is the full corrector, row for row (tested in test_rv_it5.py).

Counters: accepted replacements by class (restore, intro_target, intro_nontarget, the same keys as
bfg_iter2) and vetoed proposals by class (vetoed_restore, vetoed_intro_target, vetoed_intro_nontarget),
plus vetoed (total), so proposals = accepted + vetoed in every arm."""
import random
import bfg_iter2 as b2
import bfg_stage2 as s2


def make_rv_corrector(q, veto_seed):
    vr = random.Random(veto_seed)

    def factory(veto, word_set, tg_idx, tw_all, cnt):
        def correct_rv(m, parent):
            pw = set(parent.split(" "))
            out = []
            for w in m.split(" "):
                c = s2.correct_word(w, word_set, tg_idx) if w else w
                if c != w:
                    cls = "restore" if c in pw else ("intro_target" if c in tw_all else "intro_nontarget")
                    if vr.random() < q:
                        cnt[cls] += 1
                    else:
                        cnt["vetoed"] += 1
                        cnt["vetoed_" + cls] += 1
                        c = w
                out.append(c)
            return " ".join(out)
        return correct_rv
    return factory


def run_rv(cfg, peaks, seeds, word_set, tg_idx, q, veto_seed, **kw):
    """bfg_iter2.run with the random-veto corrector. The factory is swapped in for this call only."""
    assert 0.0 <= q <= 1.0
    orig = b2.make_corrector
    b2.make_corrector = make_rv_corrector(q, veto_seed)
    try:
        out = b2.run(cfg, peaks, seeds, word_set, tg_idx, veto=None, **kw)
    finally:
        b2.make_corrector = orig
    out["summary"]["rv_q"] = q
    return out
