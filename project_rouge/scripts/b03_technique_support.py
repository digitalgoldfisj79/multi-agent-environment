"""Phase B (round 2): metadata-based coding of SUPPORT and ILLUSTRATION TECHNIQUE (matching covariates
required by the prior frozen Rouge design). Coded from catalogue text only, never from images or pigment.

support_norm   : parchment | paper | mixed | unknown
technique_norm : pen_drawing (incl. tinted/coloured pen drawing, lavis, Federzeichnung, disegno a penna)
                 | painted (opaque miniature, Deckfarben, miniatura, peinture) | both | unknown
Evidence text and rule are kept. Multilingual keyword rules (en/fr/de/it/nl/la). A record mentioning both
families is 'both'. Coverage is reported per source (it is low for HSP and Mandragore).
Output: register/register_technique_support.parquet (register_id + coded columns), checkpoint pickle.
"""
import json
import os
import re
import sys
import unicodedata

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcommon import CKPT, log, save_pickle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PARCH = re.compile(r"parchemin|parchment|pergament|membran|vellum|velin|perg\b|\bmembr|perkament")
PAPER = re.compile(r"papier|paper|cartace|\bchart\b|carta\b|papel")
PEN = re.compile(r"pen[- ]?(and[- ]ink )?drawing|tinted drawing|outline drawing|coloured drawing|colored drawing|"
                 r"drawn in (ink|pen)|federzeichnung|kolorierte zeichnung|lavierte|laviert|zeichnung|"
                 r"dessin(s)? a la plume|dessin(s)? au trait|\bdessin|lavis|grisaille|disegn|a penna|acquerell|acquarell|"
                 r"pentekening|tekening|\bdrawing")
PAINT = re.compile(r"miniatur|miniature|deckfarben|deckfarbe|historiated|historiee|istoriat|peinture|painted|"
                   r"gouache|illuminat|enlumin|minié|minie\b|\bminiat")


FIG = re.compile(r"figur|figure|scene|scena|personagg|\bman\b|\bmen\b|woman|women|saint|santo|santi|christ|cristo|"
                 r"virgin|vergine|madonna|king|\bre\b|evangelist|angel|angelo|portrait|ritratt|illustraz|illustration|"
                 r"bild|menschen|gestalt|volto|viso|face|head|testa|busto|bust")
NONFIG_CTX = re.compile(r"inizial|initial|lettrine|filigran|flourish|fleuronn|manicul|diagram|schema|schéma|"
                        r"\bfregi|fregio|border|bordure|cornice|paraph|rubric|capitals|majuscul|maiuscol")


def fold(s):
    s = unicodedata.normalize("NFKD", str(s or ""))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def code(row):
    of = {}
    try:
        of = json.loads(row.original_fields) if isinstance(row.original_fields, str) else {}
    except ValueError:
        pass
    sup_txt = " ".join(str(x) for x in (row.substrate, of.get("material-display"), of.get("raw", "")[:0]) if x)
    if row.source == "kb_byvanck":
        m = re.search(r"<dcterms:medium>(.*?)</dcterms:medium>", of.get("raw", ""))
        sup_txt += " " + (m.group(1) if m else "")
    if row.source == "mandragore":
        sup_txt += " " + str(of.get("support", ""))
    s = fold(sup_txt)
    p, q = bool(PARCH.search(s)), bool(PAPER.search(s))
    support = "mixed" if p and q else "parchment" if p else "paper" if q else "unknown"
    tech_txt = " ".join(str(x) for x in (row.illustration_technique, of.get("decoNote_text"), of.get("illustrations"),
                                          row.genre if row.source == "kb_byvanck" else None) if x)
    if row.source == "manus":
        tech_txt = str(row.illustration_technique or "")
    t = fold(tech_txt)
    # figurative pen drawing: drawing term + figurative term within 80 chars, not in initial/flourish/diagram
    # context (refined 2026-12-01 after spot check showed 'a penna' = pen-flourished initials, manicula, diagrams)
    pen = False
    for m in PEN.finditer(t):
        w = t[max(0, m.start() - 80): m.end() + 80]
        if FIG.search(w) and not NONFIG_CTX.search(t[max(0, m.start() - 40): m.end() + 25]):
            pen = True
            break
    paint = bool(PAINT.search(t))
    tech = "both" if pen and paint else "pen_drawing" if pen else "painted" if paint else "unknown"
    ev = ""
    for rx in (PEN, PAINT):
        m = rx.search(t)
        if m:
            ev += t[max(0, m.start() - 60): m.end() + 60].replace("\n", " ") + " || "
    return support, tech, ev[:400]


def main():
    df = pd.read_parquet(os.path.join(ROOT, "register", "local_only", "unified_register_with_eggyk.parquet"))
    out = []
    for r in df.itertuples():
        sup, tech, ev = code(r)
        out.append({"register_id": r.register_id, "support_norm": sup, "technique_norm": tech, "technique_evidence": ev})
    o = pd.DataFrame(out)
    save_pickle(os.path.join(CKPT, "technique_support.pkl"), o)
    o.to_parquet(os.path.join(ROOT, "register", "register_technique_support.parquet"), index=False)
    m = df[["register_id", "source"]].merge(o, on="register_id")
    log("technique/support coded: " + json.dumps({s: {"support": g.support_norm.value_counts().to_dict(),
                                                     "technique": g.technique_norm.value_counts().to_dict()}
                                                 for s, g in m.groupby("source")}))


if __name__ == "__main__":
    main()
