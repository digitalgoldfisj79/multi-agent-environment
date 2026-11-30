"""Step 4: build the flattened corpus from raw JSON + TEI.

Outputs (data/out):
  corpus_complete.json   one object per target record: identifiers, shelfmark,
                         dates, places, materials, decoration text, digital links,
                         every JSON (section,key,value) triple, TEI section texts.
  corpus_decorated.json  subset with caratteristiche_s = decorato (server facet list)
                         OR TEI/JSON decoration flag.
  missing_fields.csv     per-record presence/absence of key fields.
Checkpoint: data/checkpoints/extract.pkl (atomic, every 500 records).
"""
import csv
import html
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CKPT, OUT, RAW, atomic_write_text, load_pickle, log, save_pickle

T = "{http://www.tei-c.org/ns/1.0}"
TAGRE = re.compile(r"<[^>]+>")


def clean(s):
    if s is None:
        return ""
    s = html.unescape(html.unescape(str(s)))
    s = TAGRE.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def flatten_json(data):
    """Yield (card, section, key, value, href) from the detail JSON."""
    out = []

    def walk(x, card, section, key):
        if isinstance(x, dict):
            k = x.get("key") or key
            v = x.get("value")
            typ = x.get("type")
            if typ == "table-title":
                return
            if isinstance(v, str) and clean(v):
                out.append((card, section, k or "", clean(v), x.get("href") or ""))
            for fld in ("link", "text", "label", "title"):
                fv = x.get(fld)
                if fld in ("link", "text") and isinstance(fv, str) and clean(fv):
                    out.append((card, section, (x.get("label") or k or fld), clean(fv), x.get("href") or ""))
            if x.get("href") and str(x.get("href")).startswith("http") and not (isinstance(v, str) and v):
                out.append((card, section, k or "href", "", x.get("href")))
            for kk in ("contents", "values", "content", "manifests"):
                if x.get(kk):
                    walk(x[kk], card, section, k)
            if x.get("body"):
                for row in x["body"]:
                    if isinstance(row, list) and row:
                        sec = clean(row[0].get("value")) if row[0].get("type") == "table-title" else section
                        for cell in row:
                            walk(cell, card, sec, None)
        elif isinstance(x, list):
            for e in x:
                walk(e, card, section, key)

    for c in data.get("cards", []) or []:
        walk(c.get("contents"), c.get("title") or "", "", None)
    return out


def text_of(el):
    if el is None:
        return ""
    return clean(" ".join(t for t in el.itertext()))


def parse_tei(path):
    r = {}
    try:
        root = ET.parse(path).getroot()
    except Exception as e:  # noqa
        return {"tei_error": str(e)}
    ms = root.find(f".//{T}msDesc")
    ident = root.find(f".//{T}msIdentifier")
    if ident is not None:
        g = lambda tag: clean(ident.findtext(f"{T}{tag}"))
        r["country"] = g("country")
        r["region"] = g("region")
        r["settlement"] = g("settlement")
        r["institution"] = g("institution")
        inst = ident.find(f"{T}institution")
        r["isil"] = inst.get("key") if inst is not None else ""
        r["collection"] = g("collection")
        r["segnatura"] = g("idno")
        alt = ident.find(f"{T}altIdentifier/{T}idno")
        r["cnms"] = clean(alt.text) if alt is not None else ""
    dates = []
    for od in root.iter(f"{T}origDate"):
        typ = od.get("type") or ""
        if typ == "anno":
            continue
        dates.append({"type": typ, "evidence": od.get("evidence"), "from": od.get("from"),
                      "to": od.get("to"), "when": od.get("when"), "text": text_of(od)})
    r["dates"] = dates
    r["date_formulations"] = [text_of(d) for d in root.iter(f"{T}desc")
                              if d.get("type") == "formulazione-datazione" and text_of(d)]
    # authority entities (places/persons/orgs) referenced by @ref="#id"
    ents = {}
    XID = "{http://www.w3.org/XML/1998/namespace}id"
    for tag in ("place", "person", "org"):
        for e in root.iter(f"{T}{tag}"):
            if e.get(XID):
                nm = e.find(f".//{T}name")
                ents[e.get(XID)] = text_of(nm) if nm is not None else text_of(e)[:120]
    roles = {}
    for nm in root.iter(f"{T}name"):
        role, ref = nm.get("role"), (nm.get("ref") or "").lstrip("#")
        if role and ref:
            roles.setdefault(role, [])
            v = ents.get(ref, ref)
            if v not in roles[role]:
                roles[role].append(v)
    r["names_by_role"] = roles
    # production place = 'luogo di copia' (Manus) + any TEI origPlace
    r["places"] = list(dict.fromkeys(
        roles.get("luogo di copia", []) +
        [f"{x} (presunto)" for x in roles.get("luogo di copia, presunto", [])] + roles.get("luogo", []) +
        [text_of(p) for p in root.iter(f"{T}origPlace") if text_of(p)]))
    r["materials"] = sorted({text_of(m.find(f"{T}term")) for m in root.iter(f"{T}material")
                             if m.find(f"{T}term") is not None and text_of(m.find(f"{T}term"))})
    r["materials_support"] = sorted({text_of(m.find(f"{T}term")) for m in root.iter(f"{T}material")
                                     if m.get("type") == "corpo" and m.find(f"{T}term") is not None
                                     and text_of(m.find(f"{T}term"))})
    deco = root.findall(f".//{T}decoDesc")
    r["tei_decoDesc_text"] = " || ".join(text_of(d) for d in deco)
    # decoNote with content only
    notes = []
    for d in deco:
        for dn in d.iter(f"{T}decoNote"):
            tx = text_of(dn)
            if tx:
                notes.append(f"[{dn.get('type')}/{dn.get('subtype')}] {tx}")
    r["tei_decoNotes"] = notes
    r["facsimile_urls"] = [g.get("url") for g in root.iter(f"{T}graphic") if g.get("url")]
    r["tei_ptr_urls"] = [p.get("target") for p in root.iter(f"{T}ptr") if p.get("target")]
    r["tei_ref_urls"] = [p.get("target") for p in root.iter(f"{T}ref")
                         if (p.get("target") or "").startswith("http")]
    secs = {}
    for name in ("msContents", "physDesc", "history", "additional", "msPart"):
        els = root.findall(f".//{T}{name}")
        if els:
            secs[name] = " || ".join(text_of(e) for e in els)
    r["tei_sections"] = secs
    r["n_msPart"] = len(root.findall(f".//{T}msPart"))
    r["tei_fulltext"] = text_of(ms if ms is not None else root)
    return r


def main():
    tgt = json.load(open(os.path.join(OUT, "target_ids.json")))
    ids = tgt["ids"]
    deco_list = set(json.load(open(os.path.join(OUT, "deco_ids.json")))["ids"]) \
        if os.path.exists(os.path.join(OUT, "deco_ids.json")) else set()
    main_list = set(json.load(open(os.path.join(OUT, "main_ids.json")))["ids"]) \
        if os.path.exists(os.path.join(OUT, "main_ids.json")) else set()
    summaries = load_pickle(os.path.join(CKPT, "summaries.pkl"), {})
    envp = os.path.join(OUT, "envelope_ids.json")
    env_ranges = json.load(open(envp))["ranges"] if os.path.exists(envp) else {}
    ck = os.path.join(CKPT, "extract.pkl")
    st = load_pickle(ck, {"records": {}})
    for n, bid in enumerate(ids):
        old = st["records"].get(bid)
        if old and old.get("json_ok") and old.get("tei_ok"):
            continue
        er = env_ranges.get(bid, [])
        ov = [r for r in er if r[0] <= 1450 and r[1] >= 1400]
        rec_scope = {"scope_basis": "server_date_query" if bid in main_list else "envelope_overlap_TEI",
                     "envelope_overlapping_ranges": ov,
                     "narrowest_overlapping_span_years": (min(r[1] - r[0] + 1 for r in ov) if ov else None)}
        rec = {"id": bid, "in_server_date_query": bid in main_list, **rec_scope,
               "envelope_added": bid not in main_list,
               "facet_decorato": bid in deco_list,
               "summary": summaries.get(bid)}
        pj = os.path.join(RAW, "detail_json", f"{bid}.json")
        if os.path.exists(pj):
            try:
                d = json.load(open(pj, encoding="utf-8"))["data"]
                rec["title_shelfmark"] = clean(d.get("title"))
                rec["subtitle"] = clean(d.get("subtitle"))
                trip = flatten_json(d)
                rec["json_fields"] = trip
                rec["json_links"] = sorted({u for u in re.findall(r"https?://[^\"\\\s<>)]+",
                                                                   json.dumps(d))})
                for l in (d.get("links") or {}).get("top", []) or []:
                    if l.get("linkType") == "permalink":
                        rec["permalink"] = l.get("href")
                rec["json_decoration"] = [t for t in trip if t[1] in
                                          ("Decorazione", "Stemmi", "Illustrazioni")]
                rec["json_ok"] = True
            except Exception as e:  # noqa
                rec["json_ok"] = False
                rec["json_error"] = str(e)
        else:
            rec["json_ok"] = False
        pt = os.path.join(RAW, "tei", f"{bid}.xml")
        if os.path.exists(pt):
            rec.update(parse_tei(pt))
            rec["tei_ok"] = "tei_error" not in rec
        else:
            rec["tei_ok"] = False
        jt = " | ".join(f"{t[1]} > {t[2]}: {t[3]}" for t in rec.get("json_fields", []))
        rec["search_text"] = jt + " ||| " + rec.get("tei_fulltext", "")
        rec["decoration_text"] = " | ".join(
            [f"{t[1]} > {t[2]}: {t[3]}" for t in rec.get("json_decoration", [])]
            + ([rec["tei_decoDesc_text"]] if rec.get("tei_decoDesc_text") else []))
        rec["has_decoration_flag"] = bool(rec["facet_decorato"] or re.search(
            r"\bDecorato\b", jt) or rec.get("tei_decoNotes"))
        rec["detail_page"] = f"https://manus.iccu.sbn.it/risultati-ricerca-manoscritti/-/manus-search/detail/{bid}"
        rec["tei_url"] = f"https://mol.iccu.sbn.it/rest/schedacatalografica/xmltei/{bid}"
        links = set(rec.get("facsimile_urls", [])) | set(rec.get("json_links", []))
        img = set(rec.get("facsimile_urls", []))
        for t in rec.get("json_fields", []):
            if t[0] == "Risorse digitali" and str(t[4]).startswith("http"):
                img.add(t[4])
        rec["digital_image_links"] = sorted(img)
        rec["digital_links"] = sorted(u for u in links if not re.search(
            r"anagrafe\.iccu|/cnmd/|xmltei|manus\.iccu\.sbn\.it/c/", u))
        st["records"][bid] = rec
        if n % 500 == 0:
            save_pickle(ck, st)
            log(f"extract: {n}/{len(ids)}")
    save_pickle(ck, st)
    recs = [st["records"][i] for i in ids]
    slim = lambda r: {k: v for k, v in r.items() if k not in ("search_text",)}
    atomic_write_text(os.path.join(OUT, "corpus_complete.json"),
                      json.dumps([slim(r) for r in recs], ensure_ascii=False))
    deco = [slim(r) for r in recs if r["has_decoration_flag"]]
    atomic_write_text(os.path.join(OUT, "corpus_decorated.json"), json.dumps(deco, ensure_ascii=False))
    with open(os.path.join(OUT, "missing_fields.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        cols = ["id", "json_ok", "tei_ok", "title_shelfmark", "dates", "places", "materials",
                "decoration_text", "digital_image_links", "digital_links", "permalink"]
        w.writerow(cols)
        for r in recs:
            w.writerow([r["id"]] + [bool(r.get(c)) for c in cols[1:]])
    log(f"extract: DONE records={len(recs)} decorated_subset={len(deco)} "
        f"json_ok={sum(r['json_ok'] for r in recs)} tei_ok={sum(r['tei_ok'] for r in recs)}")


if __name__ == "__main__":
    main()
