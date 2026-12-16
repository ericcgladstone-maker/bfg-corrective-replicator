"""Runner for the RSOS revision experiments (see docs/01_Analysis_Plan_PRESPECIFIED_2026-12-11.md).

Experiments (--exp):
  validate : re-run seed-identical runs of data/stage2_run2_v2 uninstrumented (--reps small)
  a1       : instrumented re-runs of stage2_run2_v2 (fitness pruning), multipliers 0.5,1.0,1.5,
             correction and no correction, 20 reps  -> event-level mechanism data
  a2       : template proofreading corrector, multipliers 0.5,1.0, 20 reps (seeds = dictionary arm)
  a3       : global truncation selection (250 retained), correction x none, 0.5,1.0, 20 reps
  a4       : dictionary composition, f in {0.30,0.10,0.03,0}, multiplier 1.0, 20 reps
Seeds follow run_stage2.py: md5(run_id)[:8] with the published run_id format; new arms
that are meant to be seed-paired reuse the published run_id for the seed.
"""

import argparse, csv, gzip, hashlib, json, os, random, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
PROJECT = os.path.dirname(REV)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PROJECT, "analysis"))
import bfg_stage2 as s2  # noqa
import run_stage2 as r2  # noqa  (load_real_data, select_peaks_close)
import bfg_revision as br  # noqa

PER_GEN_FIELDS = ["run_id", "arm", "mutation_scalar", "use_ecm", "generation", "mean_fitness",
                  "max_fitness", "n_full_fit", "peaks_colonized", "n_in_slot", "n_valley"]
SUMMARY_FIELDS = ["run_id", "arm", "mutation_scalar", "use_ecm", "selection", "corrector",
                  "dict_fraction", "dict_draw", "dict_words", "seed_run_id", "seed",
                  "generations_run", "final_peaks_colonized", "per_peak_convergence",
                  "colonization_source", "offspring_total", "offspring_changed_by_corrector",
                  "offspring_with_eligible_nonword", "seconds"]
ACTIVE = [0, 13, 16, 36, 84]

_G = {}


def published_run_id(sc, ecm, rep, vr="top_fitness"):
    return f"s{sc}_ecm{int(ecm)}_{vr}_vc200_sl10_{rep:02d}"


def seed_of(run_id):
    return int(hashlib.md5(run_id.encode()).hexdigest()[:8], 16)


def _init(payload):
    _G.update(payload)


def _job(job):
    t0 = time.time()
    ws, tg = _G["dicts"][job["dict_key"]]
    cfg = s2.Stage2Config(n_peaks=5, slots_per_peak=10, valley_capacity=200,
                          valley_reaper="top_fitness", displacement="fitness_based",
                          fitness_rule="max_to_nearest", max_generations=job["max_gens"],
                          mutation_scalar=job["sc"], use_ecm=job["ecm"],
                          seed=seed_of(job["seed_run_id"]), stop_on_blanket=True,
                          no_progress_patience=0)
    out = br.run(cfg, _G["peaks"], _G["seeds"], ws, tg, run_id=job["run_id"],
                 selection=job["selection"], corrector=job["corrector"],
                 instrument=job["instrument"])
    out["job"] = job
    out["seed"] = cfg.seed
    out["seconds"] = round(time.time() - t0, 1)
    return out


def _append(path, fields, rows):
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        if new:
            w.writeheader()
        for r in rows:
            w.writerow(r)
        f.flush()
        os.fsync(f.fileno())


def build_jobs(exp, reps, max_gens):
    jobs = []
    if exp == "validate":
        for rep in range(reps):
            for sc in (1.0, 0.5):
                for ecm in (True, False):
                    rid = published_run_id(sc, ecm, rep)
                    jobs.append(dict(run_id=rid, seed_run_id=rid, arm="validate", sc=sc, ecm=ecm,
                                     selection="niche", corrector="dictionary", instrument=False,
                                     dict_key="full", fraction=1.0, draw=None, max_gens=max_gens))
    elif exp == "a1":
        for rep in range(reps):
            for sc in (1.0, 0.5, 1.5):
                for ecm in (True, False):
                    rid = published_run_id(sc, ecm, rep)
                    jobs.append(dict(run_id=rid, seed_run_id=rid, arm="a1_instrumented", sc=sc,
                                     ecm=ecm, selection="niche", corrector="dictionary",
                                     instrument=True, dict_key="full", fraction=1.0, draw=None,
                                     max_gens=max_gens))
    elif exp == "a2":
        for rep in range(reps):
            for sc in (1.0, 0.5):
                srid = published_run_id(sc, True, rep)
                jobs.append(dict(run_id="proof_" + srid, seed_run_id=srid, arm="a2_proofread", sc=sc,
                                 ecm=True, selection="niche", corrector="proofread", instrument=True,
                                 dict_key="full", fraction=1.0, draw=None, max_gens=max_gens))
    elif exp == "a3":
        for rep in range(reps):
            for sc in (1.0, 0.5):
                for ecm in (True, False):
                    rid = "global250_" + published_run_id(sc, ecm, rep)
                    jobs.append(dict(run_id=rid, seed_run_id=rid, arm="a3_global", sc=sc, ecm=ecm,
                                     selection="global", corrector="dictionary", instrument=False,
                                     dict_key="full", fraction=1.0, draw=None, max_gens=max_gens))
    elif exp == "a4":
        for rep in range(reps):
            for f in (0.30, 0.10, 0.03, 0.0):
                draw = 0 if (f == 0.0 or rep < reps // 2) else 1
                srid = published_run_id(1.0, True, rep)
                jobs.append(dict(run_id=f"dict{f:.2f}_d{draw}_" + srid, seed_run_id=srid,
                                 arm="a4_dictcomp", sc=1.0, ecm=True, selection="niche",
                                 corrector="dictionary", instrument=False,
                                 dict_key=f"f{f:.2f}_d{draw}", fraction=f, draw=draw,
                                 max_gens=max_gens))
    elif exp == "a6":
        for rep in range(reps):
            for sc in (1.0, 0.5):
                for ecm in (True, False):
                    srid = published_run_id(sc, ecm, rep)
                    jobs.append(dict(run_id="usspell_" + srid, seed_run_id=srid, arm="a6_usspell", sc=sc,
                                     ecm=ecm, selection="niche", corrector="dictionary", instrument=False,
                                     dict_key="unmodified", fraction=None, draw=None, max_gens=max_gens))
    return jobs


# A6: target-derived entries absent from the unmodified Java list en-US.dic.orig
A6_REMOVE = None


def make_dicts(jobs, word_set, peak_strs):
    active_words = set()
    for p in peak_strs:
        active_words |= set(p.split())
    rest = sorted(word_set - active_words)
    dicts, meta = {}, {}
    for j in jobs:
        k = j["dict_key"]
        if k in dicts:
            continue
        if k == "full":
            ws = set(word_set)
        elif k == "unmodified":
            ws = set(word_set) - A6_REMOVE
        else:
            f, d = j["fraction"], j["draw"]
            rng = random.Random(f"bfg-rsos-dictcomp|{f:.2f}|{d}")  # private generator
            n = int(round(f * len(rest)))
            ws = set(rng.sample(rest, n)) | active_words
        dicts[k] = s2.build_index(ws)
        meta[k] = {"words": len(ws), "md5": hashlib.md5("\n".join(sorted(ws)).encode()).hexdigest(),
                   "active_target_words": len(active_words)}
    return dicts, meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True, choices=["validate", "a1", "a2", "a3", "a4", "a6"])
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--max-gens", type=int, default=500)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default=None)
    ap.add_argument("--only", default="", help="substring filter on run_id")
    args = ap.parse_args()
    out = args.out or os.path.join(REV, "data", args.exp)
    os.makedirs(out, exist_ok=True)
    os.makedirs(os.path.join(out, "instr"), exist_ok=True)

    word_set, tg_idx, seeds, targets = r2.load_real_data()
    peak_idx = r2.select_peaks_close(targets, 5)
    assert peak_idx == ACTIVE, peak_idx
    peak_strs = [targets[i] for i in peak_idx]
    if args.exp == "a6":
        global A6_REMOVE
        import zipfile
        sys.path.insert(0, HERE)
        import dictionary_provenance as dp
        z = zipfile.ZipFile(os.path.join(PROJECT, "archive", "original_java", "BFG-master.zip"))
        orig = set(x.lower() for x in dp.read_list(z, "BFG-master/BFG/en-US.dic.orig"))
        upd = set(x.lower() for x in dp.read_list(z, "BFG-master/BFG/en-US.dic"))
        tw = set(w for t in targets for w in t.split())
        A6_REMOVE = ((word_set - orig) & tw) | ((upd - orig) & word_set)
        assert len(A6_REMOVE) == 54, len(A6_REMOVE)
        assert peak_strs[1] == "first i would have you note this is an honourable man"
        peak_strs[1] = "first i would have you note this is an honorable man"
        aw = set(w for p in peak_strs for w in p.split())
        assert aw <= orig and aw <= (word_set - A6_REMOVE), sorted(aw - orig)
    jobs = build_jobs(args.exp, args.reps, args.max_gens)
    if args.only:
        jobs = [j for j in jobs if args.only in j["run_id"]]
    dicts, dmeta = make_dicts(jobs, word_set, peak_strs)

    per_gen_csv = os.path.join(out, "per_generation.csv")
    summary_csv = os.path.join(out, "summary.csv")
    code_hash = {n: hashlib.md5(open(p, "rb").read()).hexdigest() for n, p in [
        ("bfg_stage2.py", os.path.join(PROJECT, "analysis", "bfg_stage2.py")),
        ("bfg_revision.py", os.path.join(HERE, "bfg_revision.py")),
        ("run_revision.py", os.path.abspath(__file__))]}
    manifest = {"exp": args.exp, "reps": args.reps, "max_generations": args.max_gens,
                "peak_indices": peak_idx, "peaks": peak_strs, "seeds": seeds,
                "dictionaries": dmeta, "code_md5": code_hash, "n_jobs": len(jobs),
                "started": time.strftime("%Y-%m-%d %H:%M:%S"),
                "fixed": {"slots_per_peak": 10, "valley_capacity": 200,
                          "valley_reaper": "top_fitness", "children_per_parent": 10,
                          "exit_fitness": 0.99999, "similarity_threshold": s2.SIMILARITY_THRESHOLD}}
    mpath = os.path.join(out, "manifest.json")
    if os.path.exists(mpath):
        old = json.load(open(mpath))
        if old.get("code_md5") != code_hash:
            print("WARNING: code hash differs from existing manifest; writing manifest_<time>.json")
            mpath = os.path.join(out, f"manifest_{time.strftime('%Y%m%d_%H%M%S')}.json")
    json.dump(manifest, open(mpath, "w"), indent=2)

    done = set()
    if os.path.exists(summary_csv):
        done = {r["run_id"] for r in csv.DictReader(open(summary_csv))}
    if os.path.exists(per_gen_csv) and done:
        rows = [r for r in csv.DictReader(open(per_gen_csv)) if r["run_id"] in done]
        with open(per_gen_csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=PER_GEN_FIELDS)
            w.writeheader()
            w.writerows(rows)
    remaining = [j for j in jobs if j["run_id"] not in done]
    print(f"[{time.strftime('%H:%M:%S')}] {args.exp}: {len(done)} done, {len(remaining)} remaining",
          flush=True)

    import multiprocessing as mp
    payload = {"dicts": dicts, "peaks": s2.make_peaks(peak_strs), "seeds": seeds}
    n = len(done)
    with mp.get_context("spawn").Pool(args.workers, initializer=_init, initargs=(payload,)) as pool:
        for res in pool.imap_unordered(_job, remaining):
            j = res["job"]
            for r in res["rows"]:
                r["arm"] = j["arm"]
            _append(per_gen_csv, PER_GEN_FIELDS, res["rows"])
            sm = res["summary"]
            if "instr" in res:
                with gzip.open(os.path.join(out, "instr", res["run_id"] + ".json.gz"), "wt") as f:
                    json.dump(res["instr"], f)
            _append(summary_csv, SUMMARY_FIELDS, [{
                "run_id": res["run_id"], "arm": j["arm"], "mutation_scalar": j["sc"],
                "use_ecm": int(j["ecm"]), "selection": j["selection"], "corrector": j["corrector"],
                "dict_fraction": j["fraction"], "dict_draw": j["draw"],
                "dict_words": dmeta[j["dict_key"]]["words"], "seed_run_id": j["seed_run_id"],
                "seed": res["seed"], "generations_run": sm["generations_run"],
                "final_peaks_colonized": sm["final_peaks_colonized"],
                "per_peak_convergence": json.dumps(sm["per_peak_convergence"]),
                "colonization_source": json.dumps(sm["colonization_source"]),
                "offspring_total": sm["offspring_total"],
                "offspring_changed_by_corrector": sm["offspring_changed_by_corrector"],
                "offspring_with_eligible_nonword": sm["offspring_with_eligible_nonword"],
                "seconds": res["seconds"]}])
            n += 1
            print(f"[{time.strftime('%H:%M:%S')}] {n}/{len(jobs)} {res['run_id']} "
                  f"gens={sm['generations_run']} peaks={sm['final_peaks_colonized']} "
                  f"{res['seconds']}s", flush=True)
    print(f"[{time.strftime('%H:%M:%S')}] DONE {args.exp}", flush=True)


if __name__ == "__main__":
    main()
