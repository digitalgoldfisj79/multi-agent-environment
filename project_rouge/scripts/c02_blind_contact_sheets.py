"""Phase C: blinded contact sheets.

- Each pilot image gets a code = first 8 hex of HMAC-SHA256(salt, image sha256); the salt is random
  and stored ONLY in pilot/blinding/KEY_DO_NOT_SHARE.json together with the code->provenance key.
- Blind copies are byte copies of the JPEG with APP1 (EXIF/XMP) and COM segments removed; APP2 (ICC
  colour profile) and all image data are kept, so pixels and colour management are unchanged.
- Contact sheets (pilot/blinding/contact_sheet_NN.html) show codes only, in a seeded random order
  across all cells; no region, period, source, shelfmark or filename information.
Caveat: image content (script, style, language) can partially unblind an expert coder.
"""
import hashlib
import hmac
import html
import json
import os
import random
import secrets
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcommon import atomic_write_bytes, atomic_write_text, log

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PILOT = os.path.join(ROOT, "pilot")
BL = os.path.join(PILOT, "blinding")
BIMG = os.path.join(BL, "images")
PER_PAGE = 60


def strip_jpeg(b):
    """Remove APP1 (EXIF/XMP) and COM segments; keep everything else byte-identical."""
    if not b.startswith(b"\xff\xd8"):
        return b
    out, i = bytearray(b[:2]), 2
    while i < len(b):
        if b[i] != 0xFF:
            return bytes(out) + b[i:]
        marker = b[i + 1]
        if marker == 0xDA:  # start of scan: copy rest
            out += b[i:]
            return bytes(out)
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            out += b[i:i + 2]
            i += 2
            continue
        seglen = int.from_bytes(b[i + 2:i + 4], "big")
        seg = b[i:i + 2 + seglen]
        if marker not in (0xE1, 0xFE):
            out += seg
        i += 2 + seglen
    return bytes(out)


def main():
    os.makedirs(BIMG, exist_ok=True)
    keyp = os.path.join(BL, "KEY_DO_NOT_SHARE.json")
    key = json.load(open(keyp)) if os.path.exists(keyp) else {"salt": secrets.token_hex(16), "images": {}}
    recs = [json.loads(l) for l in open(os.path.join(PILOT, "provenance.jsonl"), encoding="utf-8")]
    for r in recs:
        code = hmac.new(bytes.fromhex(key["salt"]), r["sha256"].encode(), hashlib.sha256).hexdigest()[:8].upper()
        if code in key["images"]:
            continue
        b = open(os.path.join(ROOT, r["file"]), "rb").read()
        sb = strip_jpeg(b)
        atomic_write_bytes(os.path.join(BIMG, f"{code}.jpg"), sb)
        key["images"][code] = {"blind_file": f"images/{code}.jpg", "blind_sha256": hashlib.sha256(sb).hexdigest(),
                               "original_sha256": r["sha256"], "file": r["file"], "register_id": r["register_id"],
                               "source": r["source"], "shelfmark": r["shelfmark"], "canvas_label": r.get("canvas_label"),
                               "cell": r["file"].split(os.sep)[2] + "|" + r["file"].split(os.sep)[3],
                               "width": r["width"], "height": r["height"], "resolution_class": r["resolution_class"]}
    atomic_write_text(keyp, json.dumps(key, indent=1, ensure_ascii=False))
    codes = sorted(key["images"])
    random.Random(20261201).shuffle(codes)
    pages = [codes[i:i + PER_PAGE] for i in range(0, len(codes), PER_PAGE)]
    for n, pg in enumerate(pages, 1):
        tiles = "\n".join(
            f'<figure><a href="images/{c}.jpg" target="_blank"><img loading="lazy" src="images/{c}.jpg" alt="{c}"></a>'
            f"<figcaption>{c}</figcaption></figure>" for c in pg)
        nav = " ".join(f'<a href="contact_sheet_{i:02d}.html">{i}</a>' if i != n else f"<b>{i}</b>"
                       for i in range(1, len(pages) + 1))
        doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Rouge pilot sheet {n}</title>
<style>:root{{--bg:#fff;--fg:#111;--mute:#666}}@media (prefers-color-scheme:dark){{:root{{--bg:#fff;--fg:#111}}}}
body{{background:var(--bg);color:var(--fg);font:14px system-ui,sans-serif;margin:16px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}}
figure{{margin:0}}img{{width:100%;height:auto;display:block;border:1px solid #ccc;background:#fff}}
figcaption{{font:600 13px ui-monospace,monospace;text-align:center;padding:4px}}
.note{{color:var(--mute);max-width:70ch}}</style></head><body>
<h1>Project Rouge pilot: blinded contact sheet {n}/{len(pages)}</h1>
<p class="note">Images are identified by code only. Order is randomised across all region×period cells.
White page background is fixed in both colour schemes so image colour is judged against the same surround.
Do not consult the key file before coding is complete. Click a tile to open the full-resolution blind copy.</p>
<p>Sheets: {nav}</p><div class="g">{tiles}</div></body></html>"""
        atomic_write_text(os.path.join(BL, f"contact_sheet_{n:02d}.html"), doc)
    log(f"blind sheets: {len(codes)} images on {len(pages)} sheets")


if __name__ == "__main__":
    main()
