"""Phase A: Handschriftenportal (HSP) harvest of all records with decoration.

Endpoint (recovered from the public front-end bundle /hsp-fo-app.*.js, 2026-12-01):
  GET https://handschriftenportal.de/api/kods/search?q=*&rows=100&start=N&fq={"illuminated-facet":["yes"]}
  - fq is a JSON object of facet -> [values]; rows max 100 (500 -> error); response
    {"payload":[...], "metadata":{"numFound","rows","start"}}
  - illuminated-facet values: yes/no. digitized-iiif-object-facet: ["true"].
Each page saved raw; checkpoint after every page. Completeness = unique ids vs numFound.
A second pass records which of the decorated records have IIIF digitisation (fq adds the IIIF facet).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcommon import CKPT, RAW, atomic_write_bytes, fetch, load_pickle, log, log_failure, save_pickle

BASE = "https://handschriftenportal.de/api/kods/search"
DIGI = "https://handschriftenportal.de/api/digitizeds/search"
ROWS = 100
QUERIES = {
    "digitizeds_all": None,  # full digitisation index (kod-id-display -> manifest-url-display)
    "illuminated": {"illuminated-facet": ["yes"]},
    "illuminated_iiif": {"illuminated-facet": ["yes"], "digitized-iiif-object-facet": ["true"]},
}


def harvest(name):
    fq = QUERIES[name]
    base = DIGI if name == "digitizeds_all" else BASE
    d = os.path.join(RAW, "hsp", "search", name)
    os.makedirs(d, exist_ok=True)
    ck = os.path.join(CKPT, f"hsp_{name}.pkl")
    st = load_pickle(ck, {"pages": {}, "numFound": None, "fq": fq})
    start = 0
    while True:
        if st["numFound"] is not None and start >= st["numFound"]:
            break
        if start in st["pages"]:
            start += ROWS
            continue
        params = {"q": "*", "rows": ROWS, "start": start}
        if fq:
            params["fq"] = json.dumps(fq)
        r, tries, err = fetch(base, params=params,
                              timeout=120, context=f"hsp {name} {start}")
        if r is None or r.status_code != 200:
            log_failure({"provider": "hsp", "query": name, "start": start, "error": err})
            start += ROWS
            if st["numFound"] is None:
                break
            continue
        atomic_write_bytes(os.path.join(d, f"start_{start:07d}.json"), r.content)
        j = r.json()
        st["numFound"] = j["metadata"]["numFound"]
        st["pages"][start] = [p["id"] for p in j["payload"]]
        save_pickle(ck, st)
        if (start // ROWS) % 20 == 0:
            log(f"hsp {name}: start {start}/{st['numFound']}")
        start += ROWS
    ids = [i for s in sorted(st["pages"]) for i in st["pages"][s]]
    st["rows"], st["unique"] = len(ids), len(set(ids))
    save_pickle(ck, st)
    log(f"hsp {name}: DONE numFound={st['numFound']} pages={len(st['pages'])} rows={len(ids)} unique={len(set(ids))}")


if __name__ == "__main__":
    for q in (sys.argv[1:] or list(QUERIES)):
        harvest(q)
