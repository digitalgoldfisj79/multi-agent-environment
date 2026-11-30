"""Step 6: coverage statistics, completeness re-sweep, SHA256 manifest, zip.

  --resweep : re-query page totals now and diff against the harvested id sets
Outputs: data/out/coverage_statistics.json, data/out/coverage_statistics.md,
         SHA256_MANIFEST.txt, ../MANUS_ONLINE_1400_1450_COMPLETE.zip
"""
import hashlib
import json
import os
import sys
import zipfile
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CKPT, DATA, LOGS, OUT, RAW, ROOT, SEARCH_URL, atomic_write_text, load_pickle, log, request

ZIPNAME = "MANUS_ONLINE_1400_1450_COMPLETE.zip"


def resweep():
    """Re-run the main query now; compare id set with harvested set."""
    from importlib import import_module
    lists = import_module("01_harvest_lists")
    ids, total = [], None
    p = 1
    while True:
        data = dict(lists.QUERIES["main"], page=str(p), **{"page-size": "50"})
        r, _, err = request("POST", SEARCH_URL, data=data, min_interval=0.4)
        if r is None:
            return {"error": err, "page": p}
        d = r.json()["data"]
        total = d["total"]
        ids += [x["id"] for x in d["results"]]
        if p >= d["pagination"]["total"]:
            break
        p += 1
    st = load_pickle(os.path.join(CKPT, "lists_main.pkl"))
    old = {i for pg in st["pages"].values() for i in pg["ids"]}
    new = set(ids)
    return {"resweep_total": total, "resweep_unique": len(new), "first_harvest_unique": len(old),
            "only_in_first": sorted(old - new), "only_in_resweep": sorted(new - old)}


def coverage():
    cov = {}
    for q in ("main", "deco", "le1450"):
        st = load_pickle(os.path.join(CKPT, f"lists_{q}.pkl"))
        cov[f"list_{q}"] = {"reported_total": st["total"], "n_pages": st["n_pages"],
                            "pages_ok": len(st["pages"]), "failed_pages": st["failed"],
                            "rows": st.get("rows"), "unique_ids": st.get("unique_ids"),
                            "solr_query": st.get("solr_query")}
    tgt = json.load(open(os.path.join(OUT, "target_ids.json")))
    env = json.load(open(os.path.join(OUT, "envelope_ids.json"))) if os.path.exists(
        os.path.join(OUT, "envelope_ids.json")) else {}
    cov["targets"] = {"n_total": len(tgt["ids"]), "n_main": tgt.get("n_main"),
                      "n_deco": tgt.get("n_deco"), "n_envelope_added": tgt.get("n_envelope"),
                      "deco_not_in_main": tgt.get("deco_not_in_main")}
    cov["envelope_screen"] = {k: (v if not isinstance(v, (list, dict)) else len(v))
                              for k, v in env.items()}
    det = load_pickle(os.path.join(CKPT, "details.pkl"), {"status": {}})["status"]
    tids = tgt["ids"]
    js = Counter((det.get(i) or {}).get("json", "not_attempted") for i in tids)
    ts = Counter((det.get(i) or {}).get("tei", "not_attempted") for i in tids)
    on_disk_json = sum(os.path.exists(os.path.join(RAW, "detail_json", f"{i}.json")) for i in tids)
    on_disk_tei = sum(os.path.exists(os.path.join(RAW, "tei", f"{i}.xml")) for i in tids)
    cov["details"] = {"json_status": dict(js), "tei_status": dict(ts),
                      "json_on_disk": on_disk_json, "tei_on_disk": on_disk_tei,
                      "missing_json_ids": [i for i in tids if not os.path.exists(
                          os.path.join(RAW, "detail_json", f"{i}.json"))],
                      "missing_tei_ids": [i for i in tids if not os.path.exists(
                          os.path.join(RAW, "tei", f"{i}.xml"))]}
    ex = load_pickle(os.path.join(CKPT, "extract.pkl"), {"records": {}})["records"]
    recs = [ex[i] for i in tids if i in ex]
    fld = Counter()
    for r in recs:
        for k in ("title_shelfmark", "dates", "places", "materials", "materials_support", "decoration_text",
                  "digital_image_links", "digital_links", "permalink", "institution", "segnatura"):
            fld[k] += bool(r.get(k))
    cov["field_presence"] = {k: f"{v}/{len(recs)}" for k, v in fld.items()}
    cov["decorated"] = {"facet_decorato": sum(r.get("facet_decorato", False) for r in recs),
                        "has_decoration_flag(facet OR JSON 'Decorato' OR TEI decoNote text)":
                            sum(r.get("has_decoration_flag", False) for r in recs)}
    mats = Counter()
    for r in recs:
        for m in r.get("materials_support", []) or ["(none)"]:
            mats[m] += 1
    cov["materials"] = dict(mats.most_common())
    fails = []
    fp = os.path.join(LOGS, "failed_requests.jsonl")
    if os.path.exists(fp):
        fails = [json.loads(l) for l in open(fp)]
    cov["failed_requests_logged"] = len(fails)
    cov["failed_requests_by_step"] = dict(Counter(f["step"] for f in fails))
    return cov


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def package():
    files = []
    for base, _, fs in os.walk(ROOT):
        if "__pycache__" in base:
            continue
        for f in fs:
            if f.endswith(".tmp") or f == ZIPNAME or f == "SHA256_MANIFEST.txt":
                continue
            files.append(os.path.join(base, f))
    files.sort()
    lines = [f"{sha256(p)}  {os.path.relpath(p, ROOT)}" for p in files]
    atomic_write_text(os.path.join(ROOT, "SHA256_MANIFEST.txt"), "\n".join(lines) + "\n")
    zp = os.path.join(os.path.dirname(ROOT), ZIPNAME)
    tmp = zp + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in files + [os.path.join(ROOT, "SHA256_MANIFEST.txt")]:
            z.write(p, os.path.join("MANUS_ONLINE_1400_1450_COMPLETE", os.path.relpath(p, ROOT)))
    os.replace(tmp, zp)
    log(f"package: {len(files)} files, zip {os.path.getsize(zp)/1e6:.1f} MB -> {zp}")
    return zp


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--resweep" in args:
        rs = resweep()
        atomic_write_text(os.path.join(OUT, "resweep.json"), json.dumps(rs, indent=1))
        log(f"resweep: {json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in rs.items()})}")
    if "--coverage" in args or not args:
        cov = coverage()
        atomic_write_text(os.path.join(OUT, "coverage_statistics.json"),
                          json.dumps(cov, indent=1, ensure_ascii=False))
        log("coverage written")
    if "--package" in args or not args:
        package()
