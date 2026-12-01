"""Coding copies for the blinded covariate-coding tool.

Formalises the one-off step of 2026-12-01: from each blind copy (pilot/blinding/images/<CODE>.jpg),
convert to RGB, downscale so the long side is <= 1600 px (PIL thumbnail, LANCZOS), save JPEG q90,
optimize=True, embedded ICC profile kept, no EXIF. Writes pilot/coding_copies/<CODE>.jpg and _index.json.

--only CODE[,CODE...] regenerates just those codes and updates their _index.json rows.
--check verifies that regeneration reproduces the existing files byte-for-byte (determinism test).
"""
import argparse
import hashlib
import io
import json
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYP = os.path.join(ROOT, "pilot", "blinding", "KEY_DO_NOT_SHARE.json")
OUT = os.path.join(ROOT, "pilot", "coding_copies")


def make(code):
    im = Image.open(os.path.join(ROOT, "pilot", "blinding", "images", f"{code}.jpg"))
    icc = im.info.get("icc_profile")
    im = im.convert("RGB")
    im.thumbnail((1600, 1600), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=90, icc_profile=icc, optimize=True)
    return b.getvalue(), im.size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    key = json.load(open(KEYP))["images"]
    ip = os.path.join(OUT, "_index.json")
    idx = {r["code"]: r for r in json.load(open(ip))} if os.path.exists(ip) else {}
    codes = [c for c in a.only.split(",") if c] or sorted(key)
    diff = 0
    for c in codes:
        b, (w, h) = make(c)
        sh = hashlib.sha256(b).hexdigest()
        if a.check:
            diff += int(idx.get(c, {}).get("sha256") != sh)
            continue
        with open(os.path.join(OUT, f"{c}.jpg"), "wb") as f:
            f.write(b)
        idx[c] = {"code": c, "w": w, "h": h, "sha256": sh, "full_w": key[c]["width"], "full_h": key[c]["height"]}
    if a.check:
        print(f"checked {len(codes)}; differing from _index.json: {diff}")
        return
    json.dump([idx[c] for c in sorted(idx)], open(ip, "w"), indent=0)
    print(f"wrote {len(codes)} coding copies")


if __name__ == "__main__":
    main()
