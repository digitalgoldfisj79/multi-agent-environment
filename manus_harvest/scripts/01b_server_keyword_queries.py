"""Step 1b: independent cross-check using the server's own full-text index.

For every keyword, POST monocampo=<kw> to titles-search-post
  (a) restricted to 1400-1450 (same date params as the main harvest)
  (b) unrestricted (whole Manus catalogue) -> positive control: does Manus ever use the term?
All result pages for (a) are retrieved (ids); for (b) only page 1 + total (plus all
ids if total <= 500). Raw responses saved under data/raw/server_keyword/.
Server field searched: any_t (as shown by the returned Solr query).
Checkpoint: data/checkpoints/server_keywords.pkl after every request.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CKPT, RAW, SEARCH_URL, atomic_write_text, load_pickle, log, log_failure, request, save_pickle

DATE = {"filter:31:Anno_manoscritto:2:4": "1450", "filter:31:Anno_manoscritto:4:4": "1400"}
KEYWORDS = [
    # Italian (user list + variants)
    "guance", "guancia", "gote", "gota", "pomelli", "pomello", "zigomi", "labbra", "labbro",
    "incarnato", "incarnati", "rossore", "arrossate", "arrossati", "arrossato",
    "tocchi", "tocco", "macchie", "macchia", "punti rossi", "puntini", "puntini rossi",
    "pennellate", "pennellata", "vermiglione", "vermiglio", "cinabro", "minio",
    "coloritura", "colorito", "lumeggiature", "lumeggiato", "acquerellatura", "acquerellato",
    "acquerellati", "acquarellato", "volto", "volti", "viso", "visi", "carnagione",
    "disegno a penna", "disegni a penna", "disegnato a penna",
    # French
    "joues", "lèvres", "carnation", "rehauts", "lavis", "vermillon", "touches de rouge",
    # German
    "Wangen", "Lippen", "Inkarnat", "Zinnober", "laviert", "Federzeichnung",
    # English
    "cheeks", "lips", "flesh", "tinted", "pen drawing", "vermilion",
]
PAGE_SIZE = 50


def run(kw, dated):
    params = dict(DATE) if dated else {}
    params["monocampo"] = kw
    ids, total, pages, first = [], None, None, None
    p = 1
    while True:
        data = dict(params, page=str(p), **{"page-size": str(PAGE_SIZE)})
        r, tries, err = request("POST", SEARCH_URL, data=data, min_interval=0.5, context=f"kw {kw} p{p}")
        if r is None:
            log_failure({"step": "server_keyword", "kw": kw, "dated": dated, "page": p, "error": err})
            return {"kw": kw, "dated": dated, "error": err, "ids": ids, "total": total}
        tag = re.sub(r"\W+", "_", kw)
        d = os.path.join(RAW, "server_keyword", "dated" if dated else "all")
        os.makedirs(d, exist_ok=True)
        atomic_write_text(os.path.join(d, f"{tag}_p{p:03d}.json"), r.text)
        j = r.json().get("data") or {}
        if total is None:
            total = j.get("total", 0)
            pages = (j.get("pagination") or {}).get("total", 0)
            first = j.get("query")
        ids += [x["id"] for x in j.get("results", [])]
        if p >= (pages or 0) or (not dated and total > 500):
            break
        p += 1
    return {"kw": kw, "dated": dated, "total": total, "ids": ids, "solr": first}


def main():
    ck = os.path.join(CKPT, "server_keywords.pkl")
    st = load_pickle(ck, {})
    for kw in KEYWORDS:
        for dated in (True, False):
            k = (kw, dated)
            if k in st and "error" not in st[k]:
                continue
            st[k] = run(kw, dated)
            save_pickle(ck, st)
            log(f"server kw '{kw}' dated={dated}: total={st[k].get('total')}")
    rows = [{"keyword": kw, "total_1400_1450": st[(kw, True)].get("total"),
             "total_all_manus": st[(kw, False)].get("total"),
             "ids_1400_1450": " ".join(st[(kw, True)].get("ids", [])),
             "solr_query_dated": st[(kw, True)].get("solr")} for kw in KEYWORDS]
    import csv
    from common import OUT
    with open(os.path.join(OUT, "server_keyword_crosscheck.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    log("server keyword cross-check DONE")


if __name__ == "__main__":
    main()
