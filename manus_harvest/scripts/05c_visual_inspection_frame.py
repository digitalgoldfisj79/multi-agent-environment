"""Step 5c: visual-inspection sampling frame (NOT a finding).

Because catalogue silence is not evidence of visual absence, list every record whose
decoration/description text indicates FIGURATIVE drawings or human figures, and mark
pen technique and availability of digital images, so faces can be inspected directly.

Flags (accent-stripped regex on decoration_text, falling back to full text):
  figurative : disegn*|figur*|istoriat*|ritratt*|personagg*|volt[oi]|vis[oi]|santo|santi|
               madonna|cristo|uomo|uomini|donna|donne|testa|teste|busto|profilo
  pen        : a penna|penna|inchiostro|tratto|schizz*|disegno a penna
  tinted     : acquerell*|acquarell*|colorat*|colori|lumeggi*|ombreggiat*|tinte
  drawings_field : JSON 'Decorazione > Disegni: Presenza di disegni'
Output: data/out/visual_inspection_frame.csv
"""
import csv
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CKPT, OUT, load_pickle, log

FIG = re.compile(r"disegn|figur|istoriat|ritratt|personagg|\bvolt[oi]\b|\bvis[oi]\b|\bsant[oi]\b|madonna|"
                 r"cristo|\buom[oi]|\buomini\b|\bdonn[ae]\b|\btest[ae]\b|\bbusto|profilo|figurin")
PEN = re.compile(r"a penna|\bpenna\b|inchiostro|schizz|tratteggi")
TINT = re.compile(r"acquerell|acquarell|colorat|\bcolori\b|lumeggi|ombreggiat|\btint[ae]\b|lavis")


def n(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def main():
    recs = load_pickle(os.path.join(CKPT, "extract.pkl"))["records"]
    ids = json.load(open(os.path.join(OUT, "target_ids.json")))["ids"]
    rows = []
    for i in ids:
        r = recs.get(i) or {}
        dt = n(r.get("decoration_text", ""))
        drawings_field = bool(re.search(r"disegni\s*:\s*presenza di disegni", dt))
        fig = bool(FIG.search(dt))
        if not (fig or drawings_field):
            continue
        rows.append({
            "id": i, "shelfmark": r.get("title_shelfmark", ""),
            "dates": "; ".join(f"{d.get('from') or d.get('when') or ''}-{d.get('to') or ''}"
                               for d in r.get("dates", []) if d.get("type") != "decorazione"),
            "place": " | ".join(r.get("places", [])), "support_material": "; ".join(r.get("materials_support", [])),
            "figurative_terms": "; ".join(sorted(set(m.group(0) for m in FIG.finditer(dt)))),
            "drawings_field": drawings_field, "pen": bool(PEN.search(dt)),
            "tinted_terms": "; ".join(sorted(set(m.group(0) for m in TINT.finditer(dt)))),
            "has_digital_images": bool(r.get("digital_image_links")),
            "digital_image_links": " ".join(r.get("digital_image_links", [])),
            "detail_page": r.get("detail_page"),
            "decoration_text": r.get("decoration_text", ""),
        })
    rows.sort(key=lambda x: (not x["pen"], not x["has_digital_images"], x["id"]))
    with open(os.path.join(OUT, "visual_inspection_frame.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    log(f"visual frame: {len(rows)} figurative/drawing records; pen={sum(r['pen'] for r in rows)}; "
        f"pen+images={sum(r['pen'] and r['has_digital_images'] for r in rows)}")


if __name__ == "__main__":
    main()
