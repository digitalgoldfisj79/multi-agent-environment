"""Phase B helper: HSP manuscript (kod-id) -> IIIF manifest URL(s), from the full digitisation index.

Input: raw/hsp/search/digitizeds_all/*.json (api/digitizeds/search payloads).
Output: checkpoints/hsp_digitizeds_map.pkl {kod_id: [manifest urls]}, out/hsp_digitizeds_map.csv,
and fills `iiif_manifest` for HSP rows in the register on the next b01 run (via this map).
"""
import csv
import glob
import json
import os
import sys
from collections import Counter
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcommon import CKPT, OUT, RAW, log, save_pickle


def main():
    m, rows, hosts = {}, [], Counter()
    files = sorted(glob.glob(os.path.join(RAW, "hsp", "search", "digitizeds_all", "*.json")))
    for f in files:
        for p in json.load(open(f))["payload"]:
            k, u = p.get("kod-id-display"), p.get("manifest-url-display")
            rows.append({"digitized_id": p.get("id"), "kod_id": k, "manifest": u,
                         "institution": p.get("digitization-institution-display"),
                         "external_url": p.get("external-url-display")})
            if k and u:
                m.setdefault(k, []).append(u)
                hosts[urlparse(u).netloc] += 1
    save_pickle(os.path.join(CKPT, "hsp_digitizeds_map.pkl"), m)
    with open(os.path.join(OUT, "hsp_digitizeds_map.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    log(f"hsp digimap: {len(rows)} digitisations, {len(m)} manuscripts with manifest; hosts {hosts.most_common(15)}")


if __name__ == "__main__":
    main()
