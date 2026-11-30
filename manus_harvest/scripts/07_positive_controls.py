"""Step 7: positive control for the local search.

Fetch out-of-window records that the server's own index says contain cheek/lip/
complexion words (guance, guancia, labbra, carnagione, rossore, pomelli, pennellate),
run the SAME local search (05) on them, and report whether the local regex catches
the term. A local search that misses terms the server confirms exists = search failure.
Raw files -> data/raw/positive_controls/. Output: data/out/positive_controls.csv
"""
import csv
import json
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CKPT, DETAIL_URL, OUT, RAW, TEI_URL, atomic_write_text, log, request, save_pickle, load_pickle
from importlib import import_module

ext = import_module("04_extract")
srch = import_module("05_search_pigmentation")
KWS = ["guance", "guancia", "labbra", "carnagione", "rossore", "pomelli", "pennellate", "gota", "lips"]
D = os.path.join(RAW, "positive_controls")
os.makedirs(D, exist_ok=True)


def main():
    st = pickle.load(open(os.path.join(CKPT, "server_keywords.pkl"), "rb"))
    ids = {}
    for kw in KWS:
        for i in st[(kw, False)]["ids"]:
            ids.setdefault(i, []).append(kw)
    ck = os.path.join(CKPT, "positive_controls.pkl")
    done = load_pickle(ck, {})
    rows = []
    for bid, kws in sorted(ids.items()):
        if bid not in done:
            r1, _, _ = request("GET", DETAIL_URL, params={"id": bid}, min_interval=0.3)
            r2, _, _ = request("GET", TEI_URL.format(id=bid), min_interval=0.3)
            if r1 is not None:
                atomic_write_text(os.path.join(D, f"{bid}.json"), r1.text)
            if r2 is not None:
                atomic_write_text(os.path.join(D, f"{bid}.xml"), r2.text)
            done[bid] = True
            save_pickle(ck, done)
        rec = {"id": bid}
        pj, pt = os.path.join(D, f"{bid}.json"), os.path.join(D, f"{bid}.xml")
        jt = ""
        if os.path.exists(pj):
            try:
                d = json.load(open(pj))["data"]
                trip = ext.flatten_json(d)
                jt = " | ".join(f"{t[1]} > {t[2]}: {t[3]}" for t in trip)
                rec["title"] = ext.clean(d.get("title"))
                rec["subtitle"] = ext.clean(d.get("subtitle"))
            except Exception:
                pass
        tei = ext.parse_tei(pt) if os.path.exists(pt) else {}
        rec["search_text"] = jt + " ||| " + tei.get("tei_fulltext", "")
        hits = srch.search_record(rec)
        local_terms = {h["face_term"] for h in hits if h["face_term"]} | \
                      {h["near_terms"].split(":")[0] for h in hits if not h["face_term"]}
        norm = srch.norm(rec["search_text"])
        for kw in kws:
            rows.append({"id": bid, "server_keyword": kw, "title": rec.get("title", ""),
                         "subtitle": rec.get("subtitle", ""),
                         "keyword_in_local_text": srch.norm(kw) in norm,
                         "local_tiers": ";".join(sorted({h["tier"] for h in hits})),
                         "local_terms": ";".join(sorted(local_terms)),
                         "context": next((norm[max(0, norm.find(srch.norm(kw)) - 250):
                                               norm.find(srch.norm(kw)) + 250]
                                          for _ in [0] if srch.norm(kw) in norm), "")})
    with open(os.path.join(OUT, "positive_controls.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    log(f"positive controls: {len(ids)} records, {len(rows)} keyword rows, "
        f"keyword found in local text {sum(r['keyword_in_local_text'] for r in rows)}/{len(rows)}")


if __name__ == "__main__":
    main()
