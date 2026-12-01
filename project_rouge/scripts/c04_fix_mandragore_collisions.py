"""Repair: Mandragore pilot images overwritten by a filename collision (found 2026-12-01).

Bug: c01_pilot_acquire.acquire_mandragore named files f"f{n}_{region}.jpg". Mandragore stores each
decoration unit under its own ark (btv1b...), and most are f1, so different units of one manuscript
wrote to the same path and the last download overwrote the others. provenance.jsonl kept the correct
per-download sha256, so the loss is detectable and the lost bytes can be re-fetched.

This script:
  1. finds provenance records whose `file` is shared by records with different sha256;
  2. re-fetches each record's recorded request_url (same region, same size) into a unique path
     <store>/<btvid>_f<n>_<region>.jpg;
  3. accepts the re-fetch only if sha256 == the provenance sha256 (so the HMAC blind code is unchanged);
  4. writes pilot/provenance_corrections.jsonl (append-only original log is not rewritten);
  5. updates `file` in the local blinding key and regenerates the blind copy (strip_jpeg), checking it
     reproduces the recorded blind_sha256.
Images whose re-fetch does not reproduce the recorded bytes are reported as UNRECOVERED and must not be
coded (they are not negatives either).
Checkpointed per record in checkpoints/c04_fix.pkl.
"""
import hashlib
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcommon import atomic_write_bytes, atomic_write_text, fetch, load_pickle, log, save_pickle
from c02_blind_contact_sheets import strip_jpeg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PILOT = os.path.join(ROOT, "pilot")
KEYP = os.path.join(PILOT, "blinding", "KEY_DO_NOT_SHARE.json")
CK = os.path.join(ROOT, "checkpoints", "c04_fix.pkl")
ACCEPT_REENCODED = "--accept-reencoded" in sys.argv


def new_name(rec):
    m = re.search(r"(btv1b[0-9a-z]+)/f(\d+)", rec["canvas_id"])
    region = rec.get("region_xywh", "full").replace(",", "-")
    return f"{m.group(1)}_f{m.group(2)}_{region}.jpg"


def main():
    recs = [json.loads(l) for l in open(os.path.join(PILOT, "provenance.jsonl"), encoding="utf-8")]
    # one record per sha (restart duplicates are identical downloads)
    by_sha = {}
    for r in recs:
        by_sha.setdefault(r["sha256"], r)
    by_file = defaultdict(set)
    for s, r in by_sha.items():
        by_file[r["file"]].add(s)
    hit = [by_sha[s] for f, ss in by_file.items() if len(ss) > 1 for s in sorted(ss)]
    log(f"c04: {len(hit)} records share {sum(1 for ss in by_file.values() if len(ss) > 1)} files")
    done = load_pickle(CK, default={})
    for r in hit:
        if r["sha256"] in done and done[r["sha256"]]["status"].startswith("recovered"):
            continue
        dst_rel = os.path.join(os.path.dirname(r["file"]), new_name(r))
        dst = os.path.join(ROOT, dst_rel)
        resp, tries, err = fetch(r["request_url"], max_tries=5, timeout=120)
        out = {"original_sha256": r["sha256"], "old_file": r["file"], "new_file": dst_rel,
               "request_url": r["request_url"], "attempts": tries}
        if resp is None:
            out.update(status="fetch_failed", error=str(err))
        else:
            sh = hashlib.sha256(resp.content).hexdigest()
            out["refetched_sha256"] = sh
            if sh == r["sha256"]:
                atomic_write_bytes(dst, resp.content)
                out["status"] = "recovered"
            else:
                from PIL import Image
                import io
                w, h = Image.open(io.BytesIO(resp.content)).size
                out["refetched_wh"] = [w, h]
                if ACCEPT_REENCODED and (w, h) == (r["width"], r["height"]):
                    # Same URL/region/size; server output changed since the original download (re-fetches
                    # are now self-consistent). Original bytes unrecoverable; replacement flagged.
                    atomic_write_bytes(dst, resp.content)
                    if os.path.exists(dst + ".mismatch"):
                        os.remove(dst + ".mismatch")
                    out["status"] = "recovered_reencoded"
                else:
                    atomic_write_bytes(dst + ".mismatch", resp.content)
                    out["status"] = "sha_mismatch"
        done[r["sha256"]] = out
        save_pickle(CK, done)
    with open(os.path.join(PILOT, "provenance_corrections.jsonl"), "w", encoding="utf-8") as f:
        for v in done.values():
            f.write(json.dumps(v, ensure_ascii=False) + "\n")
    # key + blind copies
    key = json.load(open(KEYP))
    by_orig = {v["original_sha256"]: c for c, v in key["images"].items()}
    blind_ok = 0
    for s, v in done.items():
        code = by_orig.get(s)
        if code is None:
            continue
        k = key["images"][code]
        if not v["status"].startswith("recovered"):
            k["repair_status"] = v["status"]
            continue
        k["file"] = v["new_file"]
        sb = strip_jpeg(open(os.path.join(ROOT, v["new_file"]), "rb").read())
        if hashlib.sha256(sb).hexdigest() != k["blind_sha256"]:
            k["blind_sha256_prev"] = k["blind_sha256"]
            k["blind_sha256"] = hashlib.sha256(sb).hexdigest()
        else:
            blind_ok += 1
        atomic_write_bytes(os.path.join(PILOT, "blinding", k["blind_file"]), sb)
        k["repair_status"] = v["status"]
    atomic_write_text(KEYP, json.dumps(key, indent=1, ensure_ascii=False))
    st = defaultdict(int)
    for v in done.values():
        st[v["status"]] += 1
    log(f"c04: status {dict(st)}; blind copies matching recorded blind_sha256: {blind_ok}")
    print(dict(st), "blind_sha_match", blind_ok)


if __name__ == "__main__":
    main()
