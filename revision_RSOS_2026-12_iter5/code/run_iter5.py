"""Runner for iteration 5: run_iter4.py with jobs from blocks_it5.py and the random-veto arm of bfg_iter5.py (job key rv_q). Earlier docstring follows. Runner for iteration 4 (identical to run_iter2.py except that jobs come from blocks_it4.py). Originally: runner for the iteration-2 experimental program (docs/10_Experimental_Program_PLAN_2026-12-11.md).

Usage: python3 run_iter2.py --block <name> [--workers 10]
Each block's jobs are defined in blocks.py (written with the block's plan, before execution).
A job is a dict: run_id, seed_run_id, block, arm, sc, ecm, selection, veto, fitness, peaks (list
of target indices), respell ({index: string}), dict (spec), max_gens, row_every.

Dictionary spec: {"base": "W" | "U" | "T" (active target words only), "remove": [words],
"mode": "reject" | "recognize"}. reject removes words from both membership and candidate
generation (the corrector then treats them as errors). recognize removes them from candidate
generation only (they are left alone when present but are never produced).
Seeds: md5(seed_run_id)[:8] as in run_stage2.py. Output: data/<block>/summary.csv and
per_generation.csv (thinned), manifest.json with code hashes. Resumable.
"""
import argparse, csv, hashlib, json, os, sys, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
PROJECT = os.path.dirname(REV)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PROJECT, "analysis"))
import bfg_stage2 as s2  # noqa
import bfg_iter2 as bi  # noqa
import bfg_iter5 as b5  # noqa

PG_FIELDS = ["run_id", "block", "arm", "mutation_scalar", "use_ecm", "generation", "mean_fitness",
             "max_fitness", "n_full_fit", "peaks_colonized", "n_in_slot", "n_valley", "best_by_peak",
             "peaks_occupied", "max_peak_share"]
SUM_FIELDS = ["run_id", "block", "arm", "mutation_scalar", "use_ecm", "selection", "veto", "fitness",
              "peaks", "respell", "dict", "dict_words", "dict_md5", "seed_run_id", "seed", "max_gens",
              "generations_run", "final_peaks_colonized", "per_peak_convergence", "colonization_source",
              "best_by_peak_500", "best_by_peak_final", "best_str_500", "best_str_final", "counts", "offspring_total", "seconds", "rv_q"]
_G = {}


def seed_of(rid):
    return int(hashlib.md5(rid.encode()).hexdigest()[:8], 16)


def _init():
    import io, contextlib
    import run_stage2 as r2
    import dictionary_provenance as dp
    with contextlib.redirect_stdout(io.StringIO()):
        W, _, seeds, targets = r2.load_real_data()
    z = zipfile.ZipFile(os.path.join(PROJECT, "archive", "original_java", "BFG-master.zip"))
    orig = set(x.lower() for x in dp.read_list(z, "BFG-master/BFG/en-US.dic.orig"))
    _G.update(W=frozenset(W), U=frozenset(set(W) & orig), seeds=seeds, targets=targets, cache={})
    if not os.environ.get("BFG_ORIGINAL_CORRECTOR"):
        import fastcorrect
        fastcorrect.install()  # performance only; equivalence validated (test_fastcorrect.py, V0)


def target_strings(job):
    rs = {int(k): v for k, v in (job.get("respell") or {}).items()}
    return [rs.get(i, _G["targets"][i]) for i in job["peaks"]]


def get_dict(spec, peak_strs):
    key = json.dumps(spec, sort_keys=True) + "|" + "|".join(peak_strs)
    c = _G["cache"]
    if key in c:
        return c[key]
    base = spec.get("base", "W")
    tw = set(w for p in peak_strs for w in p.split())
    words = set(_G[base]) if base in ("W", "U") else set(tw)
    rem = set(spec.get("remove", []))
    if spec.get("mode", "reject") == "reject":
        ws, tg = s2.build_index(words - rem)
    else:
        ws, _ = s2.build_index(words)
        _, tg = s2.build_index(words - rem)
    md5 = hashlib.md5(("\n".join(sorted(ws)) + "#" + "\n".join(sorted(words - rem))).encode()).hexdigest()
    if len(c) > 3:
        c.clear()
    c[key] = (ws, tg, len(ws), md5)
    return c[key]


def _job(job):
    t0 = time.time()
    peak_strs = target_strings(job)
    for p in peak_strs:  # CAUTION.md: inputs must already be lowercase letters and spaces
        assert p == p.lower() and set(p) <= set("abcdefghijklmnopqrstuvwxyz-' "), p
    ws, tg, nwords, md5 = get_dict(job["dict"], peak_strs)
    cfg = s2.Stage2Config(n_peaks=len(peak_strs), slots_per_peak=10, valley_capacity=200,
                          valley_reaper="top_fitness", displacement="fitness_based",
                          fitness_rule="max_to_nearest", max_generations=job["max_gens"],
                          mutation_scalar=job["sc"], use_ecm=job["ecm"], seed=seed_of(job["seed_run_id"]),
                          stop_on_blanket=True, no_progress_patience=0)
    if job.get("rv_q") is not None:
        assert job["ecm"] and not job.get("veto")
        out = b5.run_rv(cfg, s2.make_peaks(peak_strs), _G["seeds"], ws, tg, job["rv_q"],
                        seed_of("veto|" + job["seed_run_id"]), run_id=job["run_id"], selection=job["selection"],
                        fitness=job.get("fitness", "standard"), row_every=job.get("row_every", 10))
    else:
        out = bi.run(cfg, s2.make_peaks(peak_strs), _G["seeds"], ws, tg, run_id=job["run_id"],
                     selection=job["selection"], veto=job.get("veto"), fitness=job.get("fitness", "standard"),
                     row_every=job.get("row_every", 10))
    out.update(job=job, seed=cfg.seed, seconds=round(time.time() - t0, 1), dict_words=nwords, dict_md5=md5)
    return out


def _append(path, fields, rows):
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerows(rows)
        f.flush()
        os.fsync(f.fileno())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", required=True)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    import blocks_it5 as blocks
    jobs = blocks.jobs(args.block)
    if args.limit:
        jobs = jobs[:args.limit]
    assert len({j["run_id"] for j in jobs}) == len(jobs), "duplicate run ids"
    out = args.out or os.path.join(REV, "data", args.block)
    os.makedirs(out, exist_ok=True)
    pg, sm = os.path.join(out, "per_generation.csv"), os.path.join(out, "summary.csv")
    code = {n: hashlib.md5(open(p, "rb").read()).hexdigest() for n, p in [
        ("bfg_stage2.py", os.path.join(PROJECT, "analysis", "bfg_stage2.py")),
        ("bfg_iter2.py", os.path.join(HERE, "bfg_iter2.py")),
        ("run_iter2.py", os.path.abspath(__file__)), ("blocks.py", os.path.join(HERE, "blocks.py")), ("blocks_it4.py", os.path.join(HERE, "blocks_it4.py")), ("blocks_it5.py", os.path.join(HERE, "blocks_it5.py")), ("bfg_iter5.py", os.path.join(HERE, "bfg_iter5.py")),
        ("fastcorrect.py", os.path.join(HERE, "fastcorrect.py"))]}
    code["fast_corrector"] = not os.environ.get("BFG_ORIGINAL_CORRECTOR")
    mpath = os.path.join(out, "manifest.json")
    if os.path.exists(mpath) and json.load(open(mpath)).get("code_md5") != code:
        mpath = os.path.join(out, f"manifest_{time.strftime('%Y%m%d_%H%M%S')}.json")
    json.dump({"block": args.block, "n_jobs": len(jobs), "code_md5": code,
               "started": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
               "similarity_threshold": s2.SIMILARITY_THRESHOLD,
               "fixed": {"slots_per_peak": 10, "valley_capacity": 200, "valley_reaper": "top_fitness",
                         "children_per_parent": 10, "exit_fitness": 0.99999}}, open(mpath, "w"), indent=1)
    done = set()
    if os.path.exists(sm):
        done = {r["run_id"] for r in csv.DictReader(open(sm))}
        if os.path.exists(pg):
            rows = [r for r in csv.DictReader(open(pg)) if r["run_id"] in done]
            with open(pg, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=PG_FIELDS)
                w.writeheader()
                w.writerows(rows)
    todo = [j for j in jobs if j["run_id"] not in done]
    # longest-expected jobs first
    todo.sort(key=lambda j: -j["max_gens"] * len(j["peaks"]))
    print(f"[{time.strftime('%H:%M:%S')}] {args.block}: {len(done)} done, {len(todo)} to run", flush=True)
    import multiprocessing as mp
    n = len(done)
    with mp.get_context("spawn").Pool(args.workers, initializer=_init) as pool:
        for res in pool.imap_unordered(_job, todo):
            j = res["job"]
            for r in res["rows"]:
                r["block"], r["arm"] = j["block"], j["arm"]
            _append(pg, PG_FIELDS, res["rows"])
            s = res["summary"]
            _append(sm, SUM_FIELDS, [{
                "run_id": res["run_id"], "block": j["block"], "arm": j["arm"], "mutation_scalar": j["sc"],
                "use_ecm": int(j["ecm"]), "selection": j["selection"], "veto": j.get("veto") or "",
                "fitness": j.get("fitness", "standard"), "peaks": json.dumps(j["peaks"]),
                "respell": json.dumps(j.get("respell") or {}), "dict": json.dumps(j["dict"], sort_keys=True),
                "dict_words": res["dict_words"], "dict_md5": res["dict_md5"], "seed_run_id": j["seed_run_id"],
                "seed": res["seed"], "max_gens": j["max_gens"], "generations_run": s["generations_run"],
                "final_peaks_colonized": s["final_peaks_colonized"],
                "per_peak_convergence": json.dumps(s["per_peak_convergence"]),
                "colonization_source": json.dumps(s["colonization_source"]),
                "best_by_peak_500": json.dumps(s["best_by_peak_500"]),
                "best_by_peak_final": json.dumps(s["best_by_peak_final"]),
                "best_str_500": json.dumps(s["best_str_500"]), "best_str_final": json.dumps(s["best_str_final"]),
                "counts": json.dumps(s["counts"]), "offspring_total": s["offspring_total"], "rv_q": j.get("rv_q", ""),
                "seconds": res["seconds"]}])
            n += 1
            print(f"[{time.strftime('%H:%M:%S')}] {n}/{len(jobs)} {res['run_id']} gens={s['generations_run']} "
                  f"peaks={s['final_peaks_colonized']} {res['seconds']}s", flush=True)
    print(f"[{time.strftime('%H:%M:%S')}] DONE {args.block}", flush=True)


if __name__ == "__main__":
    main()
