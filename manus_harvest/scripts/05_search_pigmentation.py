"""Step 5: search full descriptions for facial-pigmentation terminology.

Case-insensitive, accent-insensitive regex with morphological variants, applied to
the union of (a) every JSON detail field and (b) the full TEI msDesc text.

Tiers:
  T1_face_red_proximity : a FACE term (cheeks/lips/face/flesh) within +-WINDOW tokens
                          of a RED/PIGMENT/COLOURING term  -> candidate for the target
  T2_face_term          : a face term occurs (any context)
  T3_red_dabs_phrase    : 'tocchi/macchie/punti/puntini/pennellate di rosso'-type
                          phrase, anywhere
  T4_pigment_only       : vermiglione/cinabro/minio/coloritura/lumeggiature/
                          acquerellatura etc. without a face term nearby
'minio' and 'rosso' are extremely common for rubrication; T4 is therefore NOT
evidence for the facial feature.

Outputs data/out/pigmentation_matches.csv (one row per match with context window
and the complete description), pigmentation_record_summary.csv (one row per record),
pigmentation_term_counts.csv.
Catalogue silence is NOT evidence of visual absence.
"""
import csv
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CKPT, OUT, load_pickle, log, save_pickle

csv.field_size_limit(10 ** 9)
WINDOW = 12  # tokens

# Patterns are applied to accent-stripped, lower-cased text.
FACE = {
    # Italian
    "guance": r"guanc[ei]a?\w*|guancia\w*",
    "gote": r"\bgot[ae]\b|\bgote\b|gotin\w*",
    "pomelli": r"pomell[oi]\w*",
    "zigomi": r"zigom[oi]\w*",
    "labbra": r"\blabbr[aoi]\w*|\blabbro\b|\blabial\w*",
    "incarnato": r"\bincarnat[oie]\b",  # excludes incarnazione/incarnatione (dating formula)
    "volto/viso": r"\bvolt[oi]\b|\bvis[oi]\b|\bfacc[ei]a?\b|\bfaccia\b",
    "bocca": r"\bbocc[ah]e?\b",
    # French
    "joues": r"\bjoues?\b|\bpommettes?\b",
    "levres": r"\blevres?\b",
    "carnation(fr/en)": r"\bcarnations?\b",
    "visage": r"\bvisages?\b",
    # German
    "Wangen": r"\bwangen?\w*|\bbacken\b|\bbacke\b",
    "Lippen": r"\blippen?\w*",
    "Inkarnat": r"\binkarnat\w*",
    "Gesicht": r"\bgesicht\w*",
    # English
    "cheeks": r"\bcheeks?\b|cheekbones?",
    "lips": r"\blips?\b",
    "flesh tones": r"flesh[- ]?tones?|flesh[- ]?colou?r\w*",
    "faces": r"\bfaces?\b",
}
RED = {
    "rosso": r"\bross[oaie]\w*|rossett\w*|rossicc\w*|rossor\w*|arrossat\w*|arross\w*",
    "vermiglio": r"vermigli\w*|vermiglion\w*",
    "cinabro": r"cinabr\w*",
    "minio": r"\bminio\b|\bminiat\w*(?=\s+in\s+rosso)",
    "carminio/lacca": r"\bcarmini[oa]\b|\bcarmin\b|\blacca\b",  # excludes Latin carmina/carminum
    "rosa/roseo": r"\bros[ae]\b|\brose[oi]\b|rosat[oi]",
    "colore/coloritura": r"colorit\w*|colorat\w*|\bcolor[ei]\b|colorazion\w*",
    "lumeggiature": r"lumeggi\w*",
    "acquerello": r"acquerell\w*|acquarell\w*",
    "tocchi/macchie/punti": r"\btocc(hi|o)\b|macchi[ae]\w*|\bpunt(i|o|ini|ino)\b|pennellat\w*|\bchiazz\w*",
    # French
    "rouge": r"\brouges?\b|vermillon\w*|cinabre\w*|\bminium\b|rehauts?|lavis|aquarell\w*|touches?",
    # German
    "rot": r"\brot(e|en|er|es)?\b|zinnober\w*|mennige\w*|\bgehoht\w*|aquarelliert\w*|laviert\w*|tupf\w*|\bwangenrot\w*",
    # English
    "red": r"\bred\b|reddened|rouged?|vermilion\w*|cinnabar\w*|\bminium\b|tinted|tints?\b|wash(ed|es)?\b|dabs?\b|dots?\b|spots?\b|touche[sd]\b|highlight\w*|watercolou?r\w*",
}
DABS = {
    "tocchi di rosso": r"tocc(hi|o)\s+(di\s+)?ross\w*",
    "macchie rosse": r"macchi[ae]\w*\s+(di\s+)?ross\w*|macchiett\w*\s+ross\w*",
    "punti rossi": r"punt(i|ini|ino|o)\s+(di\s+)?ross\w*",
    "pennellate rosse": r"pennellat\w*\s+(di\s+)?ross\w*",
    "guance/gote rosse": r"(guanc\w*|got[ae]|pomell\w*|zigom\w*)\s+(\w+\s+){0,3}(ross|arross|rosat|vermigl|color)\w*",
    "labbra rosse": r"labbr\w*\s+(\w+\s+){0,3}(ross|vermigl|rosat|color)\w*",
    "arrossate": r"arrossat\w*|rossor\w*",
    "FR joues rouges": r"joues?\s+(\w+\s+){0,3}(rouge|rose|carmin|vermill)\w*|touches?\s+de\s+rouge",
    "DE rote Wangen": r"(rot\w*|gerot\w*)\s+(\w+\s+){0,2}(wangen|backen|lippen)|wangen\w*\s+(\w+\s+){0,3}rot\w*",
    "EN red cheeks": r"(red|rosy|rouged|pink)\s+(\w+\s+){0,2}(cheeks?|lips?)|(cheeks?|lips?)\s+(\w+\s+){0,3}(red|rouged|tinted)|dabs?\s+of\s+red|touches?\s+of\s+red|red\s+(dots?|spots?|dabs?)",
}
PIGMENT_ONLY = {k: RED[k] for k in ("vermiglio", "cinabro", "minio", "carminio/lacca",
                                    "colore/coloritura", "lumeggiature", "acquerello")}
PIGMENT_ONLY["incarnato"] = FACE["incarnato"]
PIGMENT_ONLY["coloritura_explicit"] = r"coloritur\w*"


def norm(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.lower()


C = lambda d: {k: re.compile(v) for k, v in d.items()}
FACE_C, RED_C, DABS_C, PIG_C = C(FACE), C(RED), C(DABS), C(PIGMENT_ONLY)
TOK = re.compile(r"\w+")


def token_spans(text):
    return [(m.start(), m.end()) for m in TOK.finditer(text)]


def tok_index(spans, pos):
    lo, hi = 0, len(spans) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if spans[mid][1] <= pos:
            lo = mid + 1
        elif spans[mid][0] > pos:
            hi = mid - 1
        else:
            return mid
    return lo


def context(orig, a, b, pad=300):
    return orig[max(0, a - pad):min(len(orig), b + pad)]


def search_record(rec):
    orig = rec.get("search_text", "") or ""
    # normalisation preserves length for most Latin text; guard anyway
    text = norm(orig)
    if len(text) != len(orig):
        orig_for_ctx = text
    else:
        orig_for_ctx = orig
    spans = token_spans(text)
    hits = []
    face_hits = [(k, m) for k, rx in FACE_C.items() for m in rx.finditer(text)]
    red_hits = [(k, m) for k, rx in RED_C.items() for m in rx.finditer(text)]
    red_tok = [(k, m, tok_index(spans, m.start())) for k, m in red_hits]
    for fk, fm in face_hits:
        ft = tok_index(spans, fm.start())
        near = [(rk, rm, rt) for rk, rm, rt in red_tok if abs(rt - ft) <= WINDOW and rm.start() != fm.start()]
        tier = "T1_face_red_proximity" if near else "T2_face_term"
        a = min([fm.start()] + [rm.start() for _, rm, _ in near])
        b = max([fm.end()] + [rm.end() for _, rm, _ in near])
        hits.append({"tier": tier, "face_term": fk, "face_match": fm.group(0),
                     "near_terms": "; ".join(sorted({f"{rk}:{rm.group(0)}" for rk, rm, _ in near})),
                     "min_token_distance": min([abs(rt - ft) for _, _, rt in near], default=""),
                     "pos": fm.start(), "context": context(orig_for_ctx, a, b)})
    for dk, rx in DABS_C.items():
        for m in rx.finditer(text):
            hits.append({"tier": "T3_red_dabs_phrase", "face_term": "", "face_match": "",
                         "near_terms": f"{dk}:{m.group(0)}", "min_token_distance": "",
                         "pos": m.start(), "context": context(orig_for_ctx, m.start(), m.end())})
    face_pos = [tok_index(spans, fm.start()) for _, fm in face_hits]
    for pk, rx in PIG_C.items():
        for m in rx.finditer(text):
            t = tok_index(spans, m.start())
            if any(abs(t - fp) <= WINDOW for fp in face_pos):
                continue
            hits.append({"tier": "T4_pigment_only", "face_term": "", "face_match": "",
                         "near_terms": f"{pk}:{m.group(0)}", "min_token_distance": "",
                         "pos": m.start(), "context": context(orig_for_ctx, m.start(), m.end(), 200)})
    # de-duplicate: JSON fields and TEI repeat the same catalogue text
    seen, out = set(), []
    for h in hits:
        a = h["pos"]
        key = (h["tier"], h["face_match"] or h["near_terms"],
               re.sub(r"\W+", " ", text[max(0, a - 60):a + 60]).strip())
        if key in seen:
            continue
        seen.add(key)
        out.append(h)
    return out


def main():
    st = load_pickle(os.path.join(CKPT, "extract.pkl"))
    recs = st["records"]
    ids = json.load(open(os.path.join(OUT, "target_ids.json")))["ids"]
    ck = os.path.join(CKPT, "search.pkl")
    sst = load_pickle(ck, {"hits": {}})
    for n, bid in enumerate(ids):
        sig = len(recs[bid].get("search_text", "") or "")
        if bid in sst["hits"] and sst.get("sig", {}).get(bid) == sig:
            continue  # unchanged since last search
        sst["hits"][bid] = search_record(recs[bid])
        sst.setdefault("sig", {})[bid] = sig
        if n % 1000 == 0:
            save_pickle(ck, sst)
    save_pickle(ck, sst)

    def meta(r):
        dates = "; ".join(f"{d.get('from') or d.get('when') or ''}-{d.get('to') or ''}"
                          f"({d.get('type')})" for d in r.get("dates", []))
        return {"id": r["id"], "cnmd_permalink": r.get("permalink", ""),
                "shelfmark": r.get("title_shelfmark") or
                f"{r.get('settlement','')}, {r.get('institution','')}, {r.get('collection','')}, {r.get('segnatura','')}",
                "institution": r.get("institution", ""), "settlement": r.get("settlement", ""),
                "dates": dates, "date_formulation": " | ".join(r.get("date_formulations", [])),
                "production_place": " | ".join(r.get("places", [])),
                "support_material": "; ".join(r.get("materials_support", [])),
                "materials_all": "; ".join(r.get("materials", [])),
                "miniatore_illustratore": "; ".join(sum((v for k, v in r.get("names_by_role", {}).items()
                                                         if re.search(r"miniat|illustr|disegn", k)), [])),
                "facet_decorato": r.get("facet_decorato"),
                "in_server_date_query": r.get("in_server_date_query"),
                "scope_basis": r.get("scope_basis", ""),
                "narrowest_overlapping_span_years": r.get("narrowest_overlapping_span_years") or "",
                "digital_image_links": " ".join(r.get("digital_image_links", [])),
                "all_external_links": " ".join(r.get("digital_links", [])),
                "detail_page": r.get("detail_page"), "tei_url": r.get("tei_url")}

    rows, summ = [], []
    from collections import Counter
    counts = Counter()
    rec_counts = Counter()
    for bid in ids:
        r = recs[bid]
        hs = sst["hits"][bid]
        tiers = Counter(h["tier"] for h in hs)
        for h in hs:
            counts[(h["tier"], h["face_term"] or h["near_terms"].split(":")[0])] += 1
        for t in tiers:
            rec_counts[t] += 1
        m = meta(r)
        if hs:
            summ.append(dict(m, **{t: tiers.get(t, 0) for t in
                                   ("T1_face_red_proximity", "T2_face_term",
                                    "T3_red_dabs_phrase", "T4_pigment_only")}))
        for h in hs:
            if h["tier"] == "T4_pigment_only":
                continue  # exported separately (very large)
            rows.append(dict(m, tier=h["tier"], face_term=h["face_term"], face_match=h["face_match"],
                             near_terms=h["near_terms"], min_token_distance=h["min_token_distance"],
                             context=h["context"], decoration_text=r.get("decoration_text", ""),
                             complete_description=r.get("search_text", "")))
    order = {"T1_face_red_proximity": 0, "T3_red_dabs_phrase": 1, "T2_face_term": 2}
    rows.sort(key=lambda x: (order[x["tier"]], x["id"]))

    def wcsv(name, rws):
        p = os.path.join(OUT, name)
        if not rws:
            open(p, "w").write("no rows\n")
            return
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rws[0].keys()))
            w.writeheader()
            w.writerows(rws)

    wcsv("pigmentation_matches.csv", rows)
    t4 = []
    for bid in ids:
        r = recs[bid]
        for h in sst["hits"][bid]:
            if h["tier"] == "T4_pigment_only":
                t4.append({"id": bid, "shelfmark": r.get("title_shelfmark", ""),
                           "term": h["near_terms"], "context": h["context"]})
    wcsv("pigmentation_pigment_only_T4.csv", t4)
    wcsv("pigmentation_record_summary.csv", summ)
    wcsv("pigmentation_term_counts.csv",
         [{"tier": k[0], "term": k[1], "n_matches": v} for k, v in sorted(counts.items())]
         + [{"tier": t, "term": "__records_with_tier__", "n_matches": v} for t, v in rec_counts.items()])
    log(f"search: records={len(ids)} with_any_hit={len(summ)} "
        + " ".join(f"{t}={rec_counts.get(t,0)}" for t in
                   ("T1_face_red_proximity", "T2_face_term", "T3_red_dabs_phrase", "T4_pigment_only")))


if __name__ == "__main__":
    main()
