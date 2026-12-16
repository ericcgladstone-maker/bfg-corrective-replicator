"""Dictionary provenance audit (revision check P).

Compares the 110,879-word correction dictionary embedded in analysis/BFG_Simulation_v6.ipynb
(loaded exactly as run_stage2.load_real_data does) with the general en-US word list shipped
with the original Java implementation (archive/original_java/BFG-master.zip:
BFG-master/BFG/en-US.dic.orig, the unmodified list, and en-US.dic, the list after the Java
DictionaryUpdate step). Reports which dictionary entries are absent from the general list,
which target words those are, and which experiments' active targets contain them.
Writes outputs/dictionary_provenance.json.
"""
import glob, json, os, re, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
PROJECT = os.path.dirname(REV)
sys.path.insert(0, os.path.join(PROJECT, "analysis"))
import run_stage2 as r2  # noqa

ZIP = os.path.join(PROJECT, "archive", "original_java", "BFG-master.zip")


def read_list(z, name):
    with z.open(name) as f:
        return [l.decode("utf-8").strip().lstrip("﻿") for l in f if l.strip()]


def main():
    W, _, seeds, targets = r2.load_real_data()
    z = zipfile.ZipFile(ZIP)
    out = {"embedded_dictionary_words": len(W)}
    tw = sorted(set(w for t in targets for w in t.split()))
    out["distinct_target_words"] = len(tw)
    for name in ("BFG-master/BFG/en-US.dic.orig", "BFG-master/BFG/en-US.dic"):
        raw = read_list(z, name)
        low = set(x.lower() for x in raw)
        alpha = set(x for x in low if re.fullmatch(r"[a-zà-ü]+", x))
        extra = sorted(W - low)
        rec = {
            "entries": len(raw), "lowercased_unique": len(low), "alphabetic_lowercase": len(alpha),
            "embedded_entries_from_list": len(W & low),
            "embedded_entries_not_in_list": len(extra),
            "target_words_not_in_list": sorted(set(tw) - low),
            "n_target_words_not_in_list": len(set(tw) - low),
            "n_target_words_in_list": len(set(tw) & low),
            "nontarget_entries_not_in_list": sorted(set(extra) - set(tw)),
            "alphabetic_list_entries_not_in_embedded": len(alpha - W),
            "alphabetic_list_entries_not_in_embedded_examples": sorted(alpha - W, key=len)[:30],
        }
        out[name.split("/")[-1]] = rec
    # The unmodified general list is en-US.dic.orig. en-US.dic already contains words written into it
    # by the Java DictionaryUpdate step, so "added" is defined against the unmodified list.
    added = set(out["en-US.dic.orig"]["target_words_not_in_list"])
    added_after_java = set(out["en-US.dic"]["target_words_not_in_list"])
    orig_low = set(x.lower() for x in read_list(z, "BFG-master/BFG/en-US.dic.orig"))
    upd_low = set(x.lower() for x in read_list(z, "BFG-master/BFG/en-US.dic"))
    out["java_update_added_entries"] = sorted(upd_low - orig_low)
    extra = sorted(W - orig_low)
    out["composition_vs_unmodified_list"] = {
        "from_unmodified_list": len(W & orig_low),
        "added_total": len(extra),
        "added_target_words": sorted(set(extra) & set(tw)),
        "added_target_words_n": len(set(extra) & set(tw)),
        "added_via_java_update_target_words": sorted((upd_low - orig_low) & set(tw)),
        "added_fragments_from_java_split": sorted((upd_low - orig_low) & W - set(tw)),
        "added_contractions_and_other": sorted(set(extra) - set(tw) - (upd_low - orig_low)),
    }
    exps = {}
    for m in sorted(glob.glob(os.path.join(PROJECT, "data", "**", "manifest.json"), recursive=True)):
        j = json.load(open(m))
        if not j.get("peaks"):
            continue
        rel = os.path.relpath(os.path.dirname(m), os.path.join(PROJECT, "data"))
        words = set(w for p in j["peaks"] for w in p.split())
        exps[rel] = {"peak_indices": j.get("peak_indices"), "distinct_active_words": len(words),
                     "active_words_not_in_general_list": sorted(words & added),
                     "active_words_not_in_java_updated_list": sorted(words & added_after_java)}
    out["experiments"] = exps
    os.makedirs(os.path.join(REV, "outputs"), exist_ok=True)
    json.dump(out, open(os.path.join(REV, "outputs", "dictionary_provenance.json"), "w"), indent=1)
    d = out["en-US.dic"]
    print("embedded", len(W), "| from general list", d["embedded_entries_from_list"],
          "| not in list", d["embedded_entries_not_in_list"],
          "(target forms", d["n_target_words_not_in_list"], "+ other",
          len(d["nontarget_entries_not_in_list"]), ")")
    print("target words in general list:", d["n_target_words_in_list"], "of", len(tw))
    print("orig list: target words not in list", out["en-US.dic.orig"]["n_target_words_not_in_list"])
    for k, v in exps.items():
        if v["active_words_not_in_general_list"] or k in ("stage2_run2_v2", "asymptotic"):
            print(k, v["peak_indices"], v["active_words_not_in_general_list"])


if __name__ == "__main__":
    main()
