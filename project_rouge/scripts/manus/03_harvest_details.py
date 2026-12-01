"""Step 3: fetch the full manuscript description for every target id.

For each bid two sources are retrieved and kept raw:
  - JSON  : GET https://manus.iccu.sbn.it/o/manus-api/title?id=<bid>
            (the exact payload the public detail page renders)
  - TEI   : GET https://mol.iccu.sbn.it/rest/schedacatalografica/xmltei/<bid>
            (the 'XML' export linked from every detail page)

Raw files: data/raw/detail_json/<bid>.json, data/raw/tei/<bid>.xml
Checkpoint: data/checkpoints/details.pkl, written atomically after every batch.
Resumable: ids already on disk (and recorded ok) are skipped.

Usage: python -I 03_harvest_details.py [--workers 4] [--batch 40]
"""
import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (CACHE_RAW, CKPT, DETAIL_URL, OUT, RAW, TEI_URL, atomic_write_text,
                    load_pickle, log, log_failure, request, save_pickle)

DJ = os.path.join(RAW, "detail_json")
DT = os.path.join(RAW, "tei")


TEI_ONLY = False


def _reuse(sub, fn):
    """hard-link a file from the earlier 1400-1450 harvest instead of downloading it again"""
    src, dst = os.path.join(CACHE_RAW, sub, fn), os.path.join(RAW, sub, fn)
    if not os.path.exists(dst) and os.path.exists(src) and os.path.getsize(src) > 0:
        try:
            os.link(src, dst)
        except OSError:
            import shutil
            shutil.copy2(src, dst)
        return True
    return False


def fetch_one(bid):
    res = {"id": bid}
    res["reused_json"] = _reuse("detail_json", f"{bid}.json")
    res["reused_tei"] = _reuse("tei", f"{bid}.xml")
    # JSON detail
    p = os.path.join(DJ, f"{bid}.json")
    if TEI_ONLY:
        res["json"] = "skipped"
    elif os.path.exists(p) and os.path.getsize(p) > 0:
        res["json"] = "cached"
    else:
        r, tries, err = request("GET", DETAIL_URL, params={"id": bid}, min_interval=0.3,
                                context=f"json {bid}")
        if r is not None and r.status_code == 200:
            try:
                j = r.json()
                ok = j.get("status") == "success" and j.get("data")
            except ValueError:
                ok = False
            atomic_write_text(p if ok else p + ".bad", r.text)
            res["json"] = "ok" if ok else "bad_payload"
            if not ok:
                log_failure({"step": "detail_json", "id": bid, "error": "bad payload"})
        else:
            res["json"] = f"fail:{err}"
            log_failure({"step": "detail_json", "id": bid, "error": err,
                         "status": getattr(r, "status_code", None)})
    # TEI
    p = os.path.join(DT, f"{bid}.xml")
    if os.path.exists(p) and os.path.getsize(p) > 0:
        res["tei"] = "cached"
    else:
        r, tries, err = request("GET", TEI_URL.format(id=bid), min_interval=0.3,
                                context=f"tei {bid}")
        if r is not None and r.status_code == 200 and "<TEI" in r.text[:2000]:
            atomic_write_text(p, r.text)
            res["tei"] = "ok"
        else:
            res["tei"] = f"fail:{err or getattr(r, 'status_code', None)}"
            log_failure({"step": "tei", "id": bid, "error": err,
                         "status": getattr(r, "status_code", None)})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--batch", type=int, default=40)
    ap.add_argument("--targets", default=os.path.join(OUT, "target_ids.json"))
    ap.add_argument("--tei-only", action="store_true",
                    help="screening mode: fetch only TEI (used for envelope-date screening)")
    ap.add_argument("--ckpt", default="details.pkl")
    a = ap.parse_args()
    global TEI_ONLY
    TEI_ONLY = a.tei_only
    okj = ("ok", "cached", "skipped") if TEI_ONLY else ("ok", "cached")
    os.makedirs(DJ, exist_ok=True)
    os.makedirs(DT, exist_ok=True)
    targets = json.load(open(a.targets))["ids"]
    ck_path = os.path.join(CKPT, a.ckpt)
    st = load_pickle(ck_path, {"status": {}})
    todo = [i for i in targets
            if not (st["status"].get(i, {}).get("json") in okj
                    and st["status"].get(i, {}).get("tei") in ("ok", "cached"))]
    log(f"details: {len(targets)} targets, {len(todo)} to fetch, workers={a.workers}")
    with ThreadPoolExecutor(a.workers) as ex:
        for k in range(0, len(todo), a.batch):
            batch = todo[k:k + a.batch]
            for res in ex.map(fetch_one, batch):
                st["status"][res["id"]] = res
            save_pickle(ck_path, st)
            done = sum(1 for v in st["status"].values()
                       if v.get("json") in okj and v.get("tei") in ("ok", "cached"))
            if (k // a.batch) % 10 == 0:
                log(f"details: {k + len(batch)}/{len(todo)} this run; complete total {done}/{len(targets)}")
    bad = {i: v for i, v in st["status"].items()
           if not (v.get("json") in okj and v.get("tei") in ("ok", "cached"))}
    log(f"details: DONE; incomplete records: {len(bad)}")


if __name__ == "__main__":
    main()
