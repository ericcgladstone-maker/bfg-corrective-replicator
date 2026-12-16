"""Block E2 dictionary sets (computed before E2 runs): near neighbors of the active target words
(non-target entries of W with corrector similarity >= threshold to some active target word of
two or more letters) and a size-matched random set of non-target, non-neighbor entries."""
import contextlib, io, json, os, random, sys
import numpy as np
from rapidfuzz import process
from rapidfuzz.distance import Levenshtein
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run_iter2 as ri  # noqa
s2 = ri.s2
with contextlib.redirect_stdout(io.StringIO()):
    ri._init()
T = ri._G["targets"]; W = sorted(ri._G["W"])
act = sorted(set(w for i in (0, 13, 16, 36, 84) for w in T[i].split() if len(w) >= 2))
Wl = np.array([len(x) for x in W])
nb = set()
for t in act:
    D = process.cdist([t], W, scorer=Levenshtein.distance, workers=-1)[0]
    lmax = np.maximum(Wl, len(t))
    sim = (lmax - D) / lmax
    nb |= set(W[k] for k in np.nonzero(sim >= s2.SIMILARITY_THRESHOLD)[0])
allt = set(w for i in (0, 13, 16, 36, 84) for w in T[i].split())
nb -= allt
pool = sorted(set(W) - nb - allt)
rnd = sorted(random.Random("it2|E2|sizematched").sample(pool, len(nb)))
json.dump({"active_words_ge2": act, "neighbors": sorted(nb), "size_matched_random": rnd},
          open(os.path.join(ri.REV, "outputs", "e2_dictionary_sets.json"), "w"), indent=0)
print(len(act), "active words;", len(nb), "near neighbors removed; random set", len(rnd))
