"""Phase A (round 2): IRHT Arca API harvest (user override of robots.txt, 2026-12-01).

GET https://api.irht.cnrs.fr/manuscripts?imagesOnline=1&processType[]=numérique&dating[]=<13e–15e s. values>
      &mode=full&nbPerPage=100&page=N
Dating values = every 'dating' facet value (top-100 facet list) containing 13e/14e/15e s. and not 12e/16e/17e.
NOTE: the facet list is capped at 100 values, so rarer dating strings are NOT covered (logged as a gap).
Arca country/city/repository = HOLDING location, never production origin.
Raw pages -> raw/irht/api/arca_pages/; checkpoint per page -> checkpoints/arca.pkl.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rcommon
from rcommon import CKPT, RAW, atomic_write_bytes, fetch, load_pickle, log, log_failure, save_pickle

BASE = "https://api.irht.cnrs.fr/manuscripts"
rcommon.HOST_DELAY["api.irht.cnrs.fr"] = 1.0


def main_partitioned():
    """The API caps deep paging at 10,000 results (page 101 x 100 -> HTTP 500), so the query is partitioned
    by dating value; each partition is paged separately; ids de-duplicated across partitions."""
    agg = json.load(open(os.path.join(RAW, "irht", "api", "probe_aggregations.json")))
    dat = [b["key"] for b in agg["aggrs"]["dating"]["buckets"]]
    win = [d for d in dat if any(c in d for c in ("13e s", "14e s", "15e s")) and not any(c in d for c in ("12e", "16e", "17e"))]
    ck = os.path.join(CKPT, "arca_partitioned.pkl")
    st = load_pickle(ck, {"parts": {}})
    for v in win:
        ps = st["parts"].setdefault(v, {"pages": {}, "nbResults": None, "capped": False})
        page = 1
        while True:
            if ps["nbResults"] is not None and ((page - 1) * 100 >= ps["nbResults"] or page > 100):
                ps["capped"] = ps["nbResults"] > 10000
                break
            if page in ps["pages"]:
                page += 1
                continue
            params = [("imagesOnline", 1), ("processType[]", "numérique"), ("mode", "full"), ("nbPerPage", 100),
                      ("page", page), ("dating[]", v)]
            r, tries, err = fetch(BASE, params=params, timeout=180, max_tries=3, context=f"arca {v} p{page}")
            if r is None or r.status_code != 200:
                log_failure({"provider": "irht_arca", "dating": v, "page": page, "error": err})
                break
            dd = os.path.join(RAW, "irht", "api", "arca_parts", re.sub(r"[^A-Za-z0-9]+", "_", v))
            os.makedirs(dd, exist_ok=True)
            atomic_write_bytes(os.path.join(dd, f"page_{page:05d}.json"), r.content)
            j = r.json()
            ps["nbResults"] = j.get("nbResults")
            ps["pages"][page] = [x.get("id") for x in j.get("data", [])]
            save_pickle(ck, st)
            page += 1
        log(f"arca part '{v}': nbResults={ps['nbResults']} pages={len(ps['pages'])} capped={ps.get('capped')}")
    ids = {i for ps in st["parts"].values() for p in ps["pages"].values() for i in p}
    tot = sum((ps["nbResults"] or 0) for ps in st["parts"].values())
    log(f"arca partitioned: DONE unique={len(ids)} sum_of_partition_totals={tot} (overlaps possible for multi-dated records)")


def main():
    agg = json.load(open(os.path.join(RAW, "irht", "api", "probe_aggregations.json")))
    dat = [b["key"] for b in agg["aggrs"]["dating"]["buckets"]]
    win = [d for d in dat if any(c in d for c in ("13e s", "14e s", "15e s")) and not any(c in d for c in ("12e", "16e", "17e"))]
    d = os.path.join(RAW, "irht", "api", "arca_pages")
    os.makedirs(d, exist_ok=True)
    ck = os.path.join(CKPT, "arca.pkl")
    st = load_pickle(ck, {"pages": {}, "nbResults": None, "dating_values": win})
    page = 1
    while True:
        if st["nbResults"] is not None and (page - 1) * 100 >= st["nbResults"]:
            break
        if page in st["pages"]:
            page += 1
            continue
        params = [("imagesOnline", 1), ("processType[]", "numérique"), ("mode", "full"), ("nbPerPage", 100), ("page", page)]
        params += [("dating[]", v) for v in win]
        r, tries, err = fetch(BASE, params=params, timeout=180, context=f"arca p{page}")
        if r is None or r.status_code != 200:
            log_failure({"provider": "irht_arca", "page": page, "error": err})
            if st["nbResults"] is None:
                break
            page += 1
            continue
        atomic_write_bytes(os.path.join(d, f"page_{page:05d}.json"), r.content)
        j = r.json()
        st["nbResults"] = j.get("nbResults")
        st["pages"][page] = [x.get("id") for x in j.get("data", [])]
        save_pickle(ck, st)
        if page % 20 == 0:
            log(f"arca: page {page} / ~{(st['nbResults'] or 0) // 100 + 1}")
        page += 1
    ids = [i for p in st["pages"].values() for i in p]
    log(f"arca: DONE nbResults={st['nbResults']} pages={len(st['pages'])} rows={len(ids)} unique={len(set(ids))}")


if __name__ == "__main__":
    main_partitioned() if "--partitioned" in sys.argv else main()
