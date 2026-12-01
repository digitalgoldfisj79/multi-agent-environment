"""Step 1: harvest every result page for the search queries.

Queries (form-encoded POST to /o/manus-api/titles-search-post, exactly as the
public results page sends them via its infinite-scroll widget):

  main   : Datazione manoscritto da 1400 a 1450
           server Solr query: (datada in [1400,1450]) OR (dataa in [1400,1450])
  deco   : main + caratteristiche_s=decorato
  le1450 : Datazione manoscritto a 1450 only  -> any date bound <= 1450
           used to find "envelope" records (datada < 1400 AND dataa > 1450,
           e.g. 'secc. XIV-XV'), which the server's main query does NOT return.

Each page's raw response is saved; a pickle checkpoint is written atomically
after every page. Re-running resumes.

Usage: python -I 01_harvest_lists.py [query ...]
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (CKPT, RAW, DATE_LO, DATE_HI, SEARCH_URL, atomic_write_text, load_pickle, log,
                    log_failure, request, save_pickle)

PAGE_SIZE = 50
DATE_FROM = "filter:31:Anno_manoscritto:4:4"   # relation 4 = >=
DATE_TO = "filter:31:Anno_manoscritto:2:4"     # relation 2 = <=

QUERIES = {
    "main": {DATE_TO: DATE_HI, DATE_FROM: DATE_LO},
    "deco": {DATE_TO: DATE_HI, DATE_FROM: DATE_LO, "caratteristiche_s": "decorato"},
    "le1450": {DATE_TO: DATE_HI},  # name kept for script compatibility: any bound <= DATE_HI
}


def harvest(qname):
    params = QUERIES[qname]
    outdir = os.path.join(RAW, "lists", qname)
    os.makedirs(outdir, exist_ok=True)
    ck_path = os.path.join(CKPT, f"lists_{qname}.pkl")
    st = load_pickle(ck_path, {"query": qname, "params": params, "pages": {},
                               "total": None, "n_pages": None, "failed": []})
    page = 1
    while True:
        if st["n_pages"] and page > st["n_pages"]:
            break
        if page in st["pages"]:
            page += 1
            continue
        data = dict(params, page=str(page), **{"page-size": str(PAGE_SIZE)})
        r, tries, err = request("POST", SEARCH_URL, data=data, min_interval=0.5,
                                context=f"{qname} p{page}")
        if r is None or r.status_code != 200:
            log_failure({"step": "list", "query": qname, "page": page, "error": err})
            st["failed"].append(page)
            save_pickle(ck_path, st)
            page += 1
            if st["n_pages"] is None:
                log(f"FATAL first page failed for {qname}")
                return st
            continue
        atomic_write_text(os.path.join(outdir, f"page_{page:04d}.json"), r.text)
        j = r.json()
        d = j.get("data") or {}
        if st["total"] is None:
            st["total"] = d.get("total")
            st["n_pages"] = (d.get("pagination") or {}).get("total")
            st["solr_query"] = d.get("query")
            log(f"{qname}: total={st['total']} pages={st['n_pages']} (page-size {PAGE_SIZE})")
        ids = [res.get("id") for res in d.get("results", [])]
        st["pages"][page] = {"ids": ids, "results": d.get("results", []),
                             "total_reported": d.get("total"), "attempts": tries}
        if page in st["failed"]:
            st["failed"].remove(page)
        save_pickle(ck_path, st)
        if page % 20 == 0:
            log(f"{qname}: page {page}/{st['n_pages']}")
        page += 1
    # retry any failed pages once more
    for p in list(st["failed"]):
        data = dict(params, page=str(p), **{"page-size": str(PAGE_SIZE)})
        r, tries, err = request("POST", SEARCH_URL, data=data, min_interval=1.0, max_tries=8)
        if r is not None and r.status_code == 200:
            atomic_write_text(os.path.join(outdir, f"page_{p:04d}.json"), r.text)
            d = r.json().get("data") or {}
            st["pages"][p] = {"ids": [x.get("id") for x in d.get("results", [])],
                              "results": d.get("results", []), "total_reported": d.get("total"),
                              "attempts": tries}
            st["failed"].remove(p)
            save_pickle(ck_path, st)
    uniq = {i for pg in st["pages"].values() for i in pg["ids"]}
    n_rows = sum(len(pg["ids"]) for pg in st["pages"].values())
    st["unique_ids"] = len(uniq)
    st["rows"] = n_rows
    save_pickle(ck_path, st)
    log(f"{qname}: DONE pages_ok={len(st['pages'])}/{st['n_pages']} rows={n_rows} "
        f"unique={len(uniq)} reported_total={st['total']} failed_pages={st['failed']}")
    return st


if __name__ == "__main__":
    for q in (sys.argv[1:] or list(QUERIES)):
        harvest(q)
