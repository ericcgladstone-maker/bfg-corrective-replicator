"""Validate the no-collapse rerun against the original baseline and compare the S16 / Fig. S4 findings.

1. Validation: every rerun must reproduce the original per-generation rows exactly up to the
   original's last generation (the collapse stop never consumed random numbers, so the prefixes
   must match). Check runs (never stopped by the rule) must reproduce their whole original record.
2. Corrected dataset: original rows for runs the rule never stopped, rerun rows for the 42 it did.
   Written to data/stage1_per_generation_nocollapse.csv. The original file is not modified.
3. Comparison of the quantities behind the S16 and Fig. S4 statements, original vs corrected.
4. Fig. S4 redrawn from the corrected data with the unchanged plotting code
   (analysis/make_fig2_baseline.py), written to fig_S4_nocollapse.png here.
"""
import os, sys, csv, json, statistics, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
ORIG = os.path.join(ROOT, 'data', 'stage1_baseline', 'stage1_per_generation.csv')
DATA = os.path.join(HERE, 'data')
KEYS = ["generation", "mutation_scalar", "use_ecm", "mean_fitness", "max_fitness", "n_full_fit"]
MULTS = [0.25, 0.5, 1.0, 1.5]


def load(path):
    d = collections.defaultdict(list)
    for r in csv.DictReader(open(path)):
        d[r['run_id']].append(r)
    return d


def same(a, b):
    return all(float(a[k]) == float(b[k]) for k in KEYS)


def summarize(runs):
    """Per (multiplier, ecm): final mean fitness with 95% CI, exact-match counts, time to thresholds."""
    out = {}
    for sc in MULTS:
        for ecm in ('0', '1'):
            rs = [v for k, v in runs.items() if v[0]['use_ecm'] == ecm and abs(float(v[0]['mutation_scalar']) - sc) < 1e-9]
            fin = [float(v[-1]['mean_fitness']) for v in rs]   # carry-forward final value, as in the figure
            fmax = [float(v[-1]['max_fitness']) for v in rs]
            m = statistics.mean(fin); h = 1.96 * statistics.stdev(fin) / len(fin) ** 0.5

            def first_gen(v, key, thr):
                for r in v:
                    if float(r[key]) >= thr:
                        return int(r['generation'])
                return None
            t_exact = [first_gen(v, 'max_fitness', 0.99999) for v in rs]
            t95 = [first_gen(v, 'mean_fitness', 0.95) for v in rs]
            out[f'{sc}_ecm{ecm}'] = {
                'n': len(rs), 'final_mean_fitness': round(m, 4), 'ci95_halfwidth': round(h, 4),
                'final_max_fitness_mean': round(statistics.mean(fmax), 4),
                'runs_with_exact_match': sum(t is not None for t in t_exact),
                'median_gen_first_exact_among_reaching': (statistics.median([t for t in t_exact if t is not None]) if any(t is not None for t in t_exact) else None),
                'runs_mean_fitness_ge_0.95': sum(t is not None for t in t95),
                'median_gen_mean_ge_0.95_among_reaching': (statistics.median([t for t in t95 if t is not None]) if any(t is not None for t in t95) else None),
                'runs_ending_before_500': sum(int(v[-1]['generation']) < 499 for v in rs),
            }
    return out


def main():
    orig = load(ORIG)
    new = {}
    for tag in ('affected', 'check'):
        p = os.path.join(DATA, f'nocollapse_{tag}.csv')
        if os.path.exists(p):
            for k, v in load(p).items():
                new[k] = (tag, v)
    report = {'validation': {}, 'n_rerun': len(new)}
    ok = True
    for k, (tag, v) in sorted(new.items()):
        o = orig[k]
        n = len(o) if tag == 'affected' else max(len(o), len(v))
        if tag == 'check' and len(o) != len(v):
            match = False
        else:
            match = all(same(a, b) for a, b in zip(o[:n], v[:n]))
        ok &= match
        report['validation'][k] = {'set': tag, 'orig_gens': len(o), 'rerun_gens': len(v), 'prefix_identical': match,
                                   'orig_final_mean': float(o[-1]['mean_fitness']), 'rerun_final_mean': float(v[-1]['mean_fitness']),
                                   'orig_final_max': float(o[-1]['max_fitness']), 'rerun_final_max': float(v[-1]['max_fitness'])}
    report['all_validated'] = ok
    affected = [k for k, (t, _) in new.items() if t == 'affected']
    corrected = {k: (new[k][1] if k in affected else v) for k, v in orig.items()}
    outcsv = os.path.join(DATA, 'stage1_per_generation_nocollapse.csv')
    with open(outcsv, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['run_id'] + KEYS)
        w.writeheader()
        for k in sorted(corrected):
            for r in corrected[k]:
                w.writerow({kk: r[kk] for kk in ['run_id'] + KEYS})
    report['n_affected_replaced'] = len(affected)
    report['original'] = summarize(orig)
    report['corrected'] = summarize(corrected)
    json.dump(report, open(os.path.join(HERE, 'comparison.json'), 'w'), indent=1)
    # redraw Fig. S4 from corrected data with the unchanged plotting code
    sys.path.insert(0, os.path.join(ROOT, 'analysis'))
    import make_fig2_baseline as mf
    mf.CSV = outcsv
    mf.OUT = os.path.join(HERE, 'fig_S4_nocollapse.png')
    mf.main()
    mf.CSV = ORIG
    mf.OUT = os.path.join(HERE, 'fig_S4_original_redrawn.png')
    mf.main()
    print('validated:', ok, 'affected replaced:', len(affected))
    for k in report['original']:
        a, b = report['original'][k], report['corrected'][k]
        print(k, 'final', a['final_mean_fitness'], '->', b['final_mean_fitness'], '+-', b['ci95_halfwidth'],
              '| exact runs', a['runs_with_exact_match'], '->', b['runs_with_exact_match'],
              '| ended<500', a['runs_ending_before_500'], '->', b['runs_ending_before_500'])


if __name__ == '__main__':
    main()
