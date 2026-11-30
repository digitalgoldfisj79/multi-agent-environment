"""Step 5b: rule-based pre-classification of T1/T3 hits (record level), for manual review.

Categories (assigned on the match context, accent-stripped lower case):
  TARGET_CHEEK_LIP_RED   cheek/lip/pomelli/zigomi term within the window of a red/colour term
  FACE_IN_DECORATION     volto/viso/faccia etc. near colour terms inside Decorazione/decoDesc
  RUBRICATION_STROKING   'tocchi di rosso' etc. referring to majuscules/rubrics/initials
  CONSERVATION_STAIN     'macchie rossastre' etc. in conservation/restoration context
  TEXTUAL                face term inside incipit/explicit/title/letter text
  BINDING                'labbro' of boards etc.
  OTHER                  anything else
Output: data/out/pigmentation_hits_classified.csv  (one row per record x category,
with every context). The 'manual_verdict' column is filled in by reading the contexts
(see RESULTS_RUNNING.md); it is NOT human-verified.
"""
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, log

csv.field_size_limit(10 ** 9)
CHEEK = re.compile(r"guanc|\bgot[ae]\b|pomell|zigom|labbr[ao]?\b|labbra|\bjoue|\blevre|wange|lippe|cheek|\blips?\b")
FACE = re.compile(r"\bvolt[oi]\b|\bvis[oi]\b|\bfacc|\bvisage|gesicht|\bfaces?\b|incarnat")
TEXTUAL = re.compile(r"incipit|explicit|\binc\.|\bexpl\.|titolo|lettera|\bcarmen|sonett|egloga")
RUB = re.compile(r"maiuscol|rubric|iniziali|paragraf|capilettera|lemmi|titoli correnti|capitali")
CONS = re.compile(r"conservazion|restaur|abrasion|lacun|stato di")
BIND = re.compile(r"controass|legatura|assi\b|piatt")


def norm(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def classify(row):
    c = norm(row["context"])
    fm = norm(row.get("face_match", ""))
    if row["tier"].startswith("T1"):
        if CHEEK.search(fm):
            if fm.startswith("labbro") and BIND.search(c):
                return "BINDING"
            if TEXTUAL.search(c[max(0, len(c) // 2 - 200): len(c) // 2 + 50]):
                return "TEXTUAL"
            return "TARGET_CHEEK_LIP_RED"
        if TEXTUAL.search(c[max(0, len(c) // 2 - 200): len(c) // 2 + 50]):
            return "TEXTUAL"
        return "FACE_IN_DECORATION"
    if row["tier"].startswith("T3"):
        nt = norm(row["near_terms"])
        if "macchi" in nt and CONS.search(c):
            return "CONSERVATION_STAIN"
        if ("tocc" in nt or "pennellat" in nt or "punt" in nt) and RUB.search(c):
            return "RUBRICATION_STROKING"
        if CHEEK.search(nt):
            return "TARGET_CHEEK_LIP_RED"
        return "OTHER"
    return "OTHER"


def main():
    rows = [r for r in csv.DictReader(open(os.path.join(OUT, "pigmentation_matches.csv"), encoding="utf-8"))
            if r["tier"][:2] in ("T1", "T3")]
    agg = {}
    for r in rows:
        cat = classify(r)
        k = (r["id"], cat)
        a = agg.setdefault(k, {"id": r["id"], "category": cat, "shelfmark": r["shelfmark"],
                               "dates": r["dates"], "production_place": r["production_place"],
                               "support_material": r["support_material"], "facet_decorato": r["facet_decorato"],
                               "digital_image_links": r["digital_image_links"], "detail_page": r["detail_page"],
                               "terms": set(), "contexts": [], "manual_verdict": ""})
        a["terms"].add(f"{r['face_match']}|{r['near_terms']}")
        if r["context"] not in a["contexts"]:
            a["contexts"].append(r["context"])
    out = []
    for a in agg.values():
        a["terms"] = " ; ".join(sorted(a["terms"]))
        a["n_contexts"] = len(a["contexts"])
        a["contexts"] = "\n---\n".join(a["contexts"])
        out.append(a)
    pri = {"TARGET_CHEEK_LIP_RED": 0, "FACE_IN_DECORATION": 1, "OTHER": 2, "TEXTUAL": 3,
           "RUBRICATION_STROKING": 4, "CONSERVATION_STAIN": 5, "BINDING": 6}
    out.sort(key=lambda a: (pri[a["category"]], a["id"]))
    p = os.path.join(OUT, "pigmentation_hits_classified.csv")
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]) if out else ["id"])
        w.writeheader()
        w.writerows(out)
    from collections import Counter
    cnt = Counter(a["category"] for a in out)
    log(f"classify: {len(out)} record-category rows: {dict(cnt)}")


if __name__ == "__main__":
    main()
