"""Step 8: record reading verdicts for every T1/T3 record-category row.

Verdicts were assigned by Claude after reading every context on 2026-11-30.
They are NOT human-verified. The user must check ADJACENT_* rows against images.

Verdict vocabulary
  TARGET_RED_CHEEK_DABS          explicit red dabs/colour on cheeks (none found)
  TARGET_RED_LIPS                explicit separately coloured lips (none found as such)
  ADJACENT_*                     facial colouring described, but not the target as specified
  NOT_TARGET_*                   lexical false positive
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, log

csv.field_size_limit(10 ** 9)

BY_ID = {
    "839922": "ADJACENT_RED_MOUTHS_IN_PEN_DRAWING: brown-ink pen drawing (c.147v) of two nude male figures; "
              "'il bastone, i genitali e le bocche di entrambi sono ricoperti di inchiostro rosso, come rivoli di sangue'. "
              "Cataloguer reads red as blood. Paper, 1390-1490 (envelope record). No digital images. INSPECT.",
    "846256": "ADJACENT_PINK_FLESH_IN_PAINTED_MINIATURES: conservation note 'piccoli distacchi nelle miniature "
              "specialmente al rosa dei visi'. Painted miniatures, not pen drawings. Images linked.",
    "595666": "ADJACENT_FLESH_TONES_RED_PINK_TEMPERA: 'dipinte a tempera nei colori ... rosso e rosa per gli incarnati'. "
              "Painted miniatures (1301-1400). Images linked.",
    "829476": "ADJACENT_FACE_DRAWN_IN_RED: initials O and D at c.56r contain 'un viso tracciato in rosso di fattura "
              "piuttosto rozza'. Whole face in red line, not cheek dabs. Images linked.",
    "1457735": "ADJACENT_FACE_DRAWN_BLACK_AND_RED_INK: initial D at c.114rB, 'tratteggiato un volto in inchiostro nero e "
               "rosso'. Distribution of red within face not stated. 1201-1400.",
    "600850": "ADJACENT_FACE_IN_RED_PENWORK_FILIGREE: red filigree terminals 'assumono l'aspetto di un volto di persona' "
              "(cc. 6r, 24v). Images linked.",
    "579468": "NOT_TARGET_FACE_NO_FACIAL_COLOUR: profile faces in red and brown ink in calligraphic initials, "
              "16th-17th c. additions.",
    "638455": "NOT_TARGET_FACE_NO_FACIAL_COLOUR: marginal pen drawing with a human face; red refers to other pen strokes.",
    "612758": "NOT_TARGET_FACE_NO_FACIAL_COLOUR: letter O contains 'il disegno di un volto umano'; red refers to rubrics "
              "(pre-classifier mislabelled TEXTUAL).",
    "579020": "NOT_TARGET_FACE_NO_FACIAL_COLOUR: 'volto di profilo ghignante' in initial; red refers to filigree "
              "(pre-classifier mislabelled TEXTUAL).",
    "598225": "NOT_TARGET_FACE_NO_FACIAL_COLOUR: 'volti abbozzati a matita nel margine inferiore' (pencil sketches; "
              "red refers to initials). Candidate for image inspection.",
    "650205": "NOT_TARGET_CONSERVATION: 'macchia scura in corrispondenza del viso del giovane' (stain on a face).",
    "1845170": "NOT_TARGET_TEXT: Latin 'grossorum'.",
    "605131": "NOT_TARGET_ORNAMENT: 'piccoli tocchi di rosso' in interlace ornament.",
    "666622": "NOT_TARGET_ORNAMENT: initial on ground 'a puntini rossi'.",
    "678764": "NOT_TARGET_TEXT: letter incipit 'Ho rossore della mia negligenza' (17th c.).",
    "572576": "NOT_TARGET_BINDING: 'labbri della coperta'.",
    "587890": "NOT_TARGET_BINDING: 'labbri' of cover.",
    "669577": "NOT_TARGET_BINDING: 'labbri e unghiature dorati'.",
    "695373": "NOT_TARGET_TEXT: colophon 'che faccia misericordia'.",
    "722468": "NOT_TARGET_FACE_NO_FACIAL_COLOUR: Trivulzio ex libris 'volto umano trifronte'; red = pencil number.",
    "719065": "NOT_TARGET_FACE_NO_FACIAL_COLOUR: Trivulzio ex libris 'volto umano trifronte'.",
    "823080": "NOT_TARGET_TEXT: 'interventi ... volti a consolidare' (verb).",
    "832128": "NOT_TARGET_TEXT: bibliography 'Il volto storico di Brescia'.",
    "841970": "NOT_TARGET_TEXT: 'facce esterne/interne del bifoglio'.",
    "733985": "NOT_TARGET_TEXT: 'Gesù verbo incarnato' (iconography), colours refer to ornament.",
    "922159": "NOT_TARGET_TEXT: poem incipit 'pioggia di rose dal bel viso piove'.",
    "721213": "NOT_TARGET_TEXT: legal incipit 'Viso suprascripto punto'.",
}
CATEGORY_DEFAULT = {
    "RUBRICATION_STROKING": "NOT_TARGET_RUBRICATION: red touches on majuscules/initials/rubrics (context read).",
    "CONSERVATION_STAIN": "NOT_TARGET_CONSERVATION: reddish stains (context read).",
    "BINDING": "NOT_TARGET_BINDING: 'labbro' = edge of binding board (context read).",
    "TARGET_CHEEK_LIP_RED": "NOT_TARGET_BINDING: 'labbro' = edge of binding board; red = edges/ink (context read).",
    "TEXTUAL": "NOT_TARGET_TEXT (context read).",
    "FACE_IN_DECORATION": "NOT_TARGET_FACE_NO_FACIAL_COLOUR: face depicted; colour terms refer to garments/ground/"
                          "initial, not the face (context read).",
    "OTHER": "NOT_TARGET (context read).",
}


def main():
    p = os.path.join(OUT, "pigmentation_hits_classified.csv")
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    for r in rows:
        r["manual_verdict"] = BY_ID.get(r["id"]) or CATEGORY_DEFAULT.get(r["category"], "UNREVIEWED")
        r["verdict_source"] = "Claude reading of catalogue text, 2026-11-30; not human-verified"
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    c = Counter(r["manual_verdict"].split(":")[0] for r in rows)
    log(f"verdicts: {dict(c)}")


if __name__ == "__main__":
    main()
