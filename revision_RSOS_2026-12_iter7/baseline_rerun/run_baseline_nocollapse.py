"""Rerun the 100-target global-selection baseline (SI S16, Fig. S4) without the collapse stop.

Eric's instruction (2026-12-19): preserve the original seeds and configuration and change only the
premature stopping rule. The original run_one (analysis/bfg_stage2.py, md5 da0c3832...) stops a run
after generation 3 whenever all 1,000 retained replicators are the same sentence, even when that
sentence is not an exact match. Here that single test is removed. Everything else is identical:
seeding (md5 of run_id), data (load_real_data from the v6 notebook), pop 1000, 10 offspring,
500 generations, the all-1,000-exact exit rule, mutation, correction, and fitness from bfg_stage2.

analysis/bfg_stage2.py and data/stage1_baseline/ are not modified. Output goes to ./data/.

Usage: python3 run_baseline_nocollapse.py RUN_ID [RUN_ID ...]   (or 'affected' / 'check')
"""
import os, sys, csv, json, hashlib, random, time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
ANALYSIS = os.path.join(ROOT, 'analysis')
sys.path.insert(0, ANALYSIS)
import bfg_stage2 as s2
from run_stage2 import load_real_data

ORIG_CSV = os.path.join(ROOT, 'data', 'stage1_baseline', 'stage1_per_generation.csv')
OUT = os.path.join(HERE, 'data')
FIELDS = ["run_id", "generation", "mutation_scalar", "use_ecm", "mean_fitness", "max_fitness", "n_full_fit"]
EXPECTED_MD5 = 'da0c3832aca5a80524ad09c47f452ac3'
_G = {}


def run_one_nocollapse(run_id, scalar, use_ecm, targets, seeds, word_set, tg_idx,
                       pop_size=1000, n_children=10, max_gens=500,
                       exit_fit=0.99999, exit_count=1000):
    """bfg_stage2.run_one with the collapse stop removed. No other change."""
    pop = list(seeds)
    cache = {}
    rows = []

    def gf(s):
        if s not in cache:
            cache[s] = s2.fitness(s, targets)
        return cache[s]

    for g in range(max_gens):
        offspring = []
        for parent in pop:
            for _ in range(n_children):
                child = s2.mutate(parent, scalar)
                if use_ecm:
                    child = s2.correct(child, word_set, tg_idx)
                offspring.append(child)
        offspring.sort(key=gf, reverse=True)
        pop = offspring[:pop_size]
        fits = [gf(s) for s in pop]
        rows.append({"run_id": run_id, "generation": g, "mutation_scalar": scalar,
                     "use_ecm": 1 if use_ecm else 0,
                     "mean_fitness": round(sum(fits) / len(fits), 5),
                     "max_fitness": round(fits[0], 5),
                     "n_full_fit": sum(1 for f in fits if f >= exit_fit)})
        if sum(1 for f in fits if f >= exit_fit) >= exit_count:
            break
        # REMOVED: if g >= 3 and len(set(pop)) == 1: break
    cache.clear()
    return rows


def _init(targs, seeds, word_set, tg_idx):
    _G["targs"], _G["seeds"], _G["ws"], _G["tg"] = targs, seeds, word_set, tg_idx


def parse(run_id):
    _, sc, ecm, rep = run_id.split('_')
    return float(sc), int(ecm[3:]), int(rep)


def _run(run_id):
    sc, ecm, rep = parse(run_id)
    assert run_id == f"s1_{sc}_ecm{ecm}_{rep:02d}"
    random.seed(int(hashlib.md5(run_id.encode()).hexdigest()[:8], 16))
    t0 = time.time()
    rows = run_one_nocollapse(run_id, sc, bool(ecm), _G["targs"], _G["seeds"], _G["ws"], _G["tg"],
                              pop_size=1000, n_children=10, max_gens=500)
    return run_id, rows, time.time() - t0


def classify_original():
    import collections
    rows = collections.defaultdict(list)
    for r in csv.DictReader(open(ORIG_CSV)):
        rows[r['run_id']].append(r)
    affected, exact, full = [], [], []
    for k, v in rows.items():
        last = v[-1]
        if int(last['n_full_fit']) >= 1000:
            exact.append(k)
        elif int(last['generation']) < 499:
            affected.append(k)
        else:
            full.append(k)
    return rows, sorted(affected), sorted(exact), sorted(full)


def main():
    assert hashlib.md5(open(os.path.join(ANALYSIS, 'bfg_stage2.py'), 'rb').read()).hexdigest() == EXPECTED_MD5
    orig, affected, exact, full = classify_original()
    args = sys.argv[1:]
    if args == ['affected']:
        ids = affected
    elif args == ['check']:
        # reproduction check on runs the collapse rule never stopped: one exact-ending and one
        # full-length run per condition where available (fixed choice: lowest replicate number)
        ids = []
        for pool in (exact, full):
            seen = set()
            for k in pool:
                cond = k.rsplit('_', 1)[0]
                if cond not in seen:
                    seen.add(cond); ids.append(k)
    else:
        ids = args
    os.makedirs(OUT, exist_ok=True)
    tag = args[0] if args in (['affected'], ['check']) else 'adhoc'
    csv_path = os.path.join(OUT, f'nocollapse_{tag}.csv')
    done = set()
    if os.path.exists(csv_path) and os.path.getsize(csv_path) > 0:
        done = {r['run_id'] for r in csv.DictReader(open(csv_path))}
    todo = [i for i in ids if i not in done]
    json.dump({"purpose": "baseline rerun without collapse stop (only change)", "run_ids": ids,
               "bfg_stage2_md5": EXPECTED_MD5, "original_data": "data/stage1_baseline/stage1_per_generation.csv",
               "pop_size": 1000, "n_children": 10, "max_generations": 500,
               "seed_rule": "random.seed(int(md5(run_id)[:8], 16))"},
              open(os.path.join(OUT, f'manifest_{tag}.json'), 'w'), indent=2)
    print(f'{len(ids)} runs, {len(done)} done, {len(todo)} to run', flush=True)
    word_set, tg_idx, seeds, targets = load_real_data()
    targs = s2.make_peaks(targets)
    f = open(csv_path, 'a', newline='')
    w = csv.DictWriter(f, fieldnames=FIELDS)
    if not done:
        w.writeheader()
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 4) - 2),
                             initializer=_init, initargs=(targs, seeds, word_set, tg_idx)) as pool:
        from concurrent.futures import as_completed
        futs = [pool.submit(_run, r) for r in todo]
        for i, fut in enumerate(as_completed(futs), 1):
            rid, rows, dt = fut.result()
            w.writerows(rows); f.flush()
            print(f'{i}/{len(todo)} {rid} gens={len(rows)} {dt:.0f}s total {time.time()-t0:.0f}s', flush=True)
    f.close()


if __name__ == '__main__':
    main()
