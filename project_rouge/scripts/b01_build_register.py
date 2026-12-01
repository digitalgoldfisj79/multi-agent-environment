"""Phase B: unified manuscript register (Parquet + CSV).

One row per production unit (or, for Mandragore, per decoration campaign = 'unité de création',
because a manuscript may carry campaigns of different date/place). All source fields are preserved
verbatim in `original_fields` (JSON). Region is assigned ONLY from production-origin evidence,
never from the repository location. Unparseable dates/places stay NULL/UNKNOWN (no guessing).

Adapters: mandragore (BnF ListeEntites + EAD dao), hsp (Handschriftenportal search payloads),
bodleian (medieval-mss TEI, msPart-aware), manus (1201-1500 extraction pickle), kb_byvanck (dcx,
QUARANTINED: robots conflict), eggyk (zodiac-selected candidate list; selection-biased).
Checkpoint per adapter: checkpoints/register_<source>.pkl
"""
import glob
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normalize import loc_confidence, overlapping_periods, parse_date, period_of, region_of
from rcommon import CKPT, RAW, load_pickle, log, save_pickle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, "register")
os.makedirs(REG, exist_ok=True)

COLS = ["register_id", "source", "source_record_id", "production_unit_id", "decoration_campaign_id",
        "holding_institution", "holding_settlement", "shelfmark", "dedup_key",
        "date_text", "earliest", "latest", "date_rule", "date_parse_ok", "period_strict", "periods_overlap",
        "origin_text", "region", "region_rule", "localisation_confidence",
        "substrate", "illustration_technique", "genre", "artist_attribution", "decorated",
        "iiif_manifest", "iiif_canvas_ids", "annotated_regions_available", "image_rights", "metadata_rights",
        "retrieval_status", "access_flags", "original_fields"]


def norm_key(settlement, shelf):
    from normalize import _strip
    alias = {"munich": "munchen", "vienna": "wien", "vienne": "wien", "cologne": "koln", "koeln": "koln",
             "rome": "roma", "citta del vaticano": "vatican", "vatican city": "vatican", "the hague": "denhaag",
             "la haye": "denhaag", "den haag": "denhaag", "florence": "firenze", "venice": "venezia",
             "milan": "milano", "naples": "napoli", "turin": "torino", "brussels": "bruxelles"}
    settlement = _strip(settlement or "").lower().strip()
    settlement = alias.get(settlement, settlement)
    shelf = _strip(shelf or "")
    s = re.sub(r"[^a-z0-9]", "", settlement)
    # strip only generic designators; fonds prefixes (cgm/clm/cpg, latin/français…) are kept (fix 2026-12-01)
    k = re.sub(r"\b(ms|mss|cod|codex|hs|n\.?)\b", "", (shelf or "").lower())
    k = re.sub(r"[^a-z0-9]", "", k)
    return f"{s}|{k}" if k else None


def row(**kw):
    d = {c: None for c in COLS}
    d.update(kw)
    dt = parse_date(d.get("date_text")) if d.get("earliest") is None else {
        "earliest": d["earliest"], "latest": d["latest"], "date_rule": d.get("date_rule") or "attributes",
        "date_parse_ok": True}
    d.update({k: dt[k] for k in ("earliest", "latest", "date_rule", "date_parse_ok")})
    d["period_strict"] = period_of(d["earliest"], d["latest"])
    d["periods_overlap"] = ";".join(overlapping_periods(d["earliest"], d["latest"]))
    if d.get("region") is None:
        r = region_of(d.get("origin_text"))
        d["region"], d["region_rule"] = r["region"], r["region_rule"]
    d["localisation_confidence"] = loc_confidence(d.get("origin_text"), d["region"])
    d["dedup_key"] = norm_key(d.get("holding_settlement"), d.get("shelfmark"))
    if not isinstance(d.get("original_fields"), str):
        d["original_fields"] = json.dumps(d.get("original_fields"), ensure_ascii=False, default=str)
    return d


# ------------------------------------------------------------------ Mandragore
def ad_mandragore():
    cd = pd.read_pickle(os.path.join(CKPT, "mdg_CD.pkl"))
    ud = pd.read_pickle(os.path.join(CKPT, "mdg_UD.pkl"))
    te = pd.read_pickle(os.path.join(CKPT, "mdg_TE.pkl"))
    ud["btv"] = ud["Reproduction"].astype(str).str.extract(r"(ark:/12148/btv1b[0-9a-z]+)")[0]
    ud["canvas_f"] = ud["Reproduction"].astype(str).str.extract(r"/f(\d+)")[0]
    g = ud.groupby("CD")
    te_titles = te.groupby("Cote Mandragore")["Intitulé"].apply(lambda s: " | ".join(map(str, s.unique()[:5])))
    rows = []
    for _, c in cd.iterrows():
        cid, cote = c["ID CD"], c["Cote Mandragore"]
        u = g.get_group(cid) if cid in g.groups else ud.iloc[0:0]
        btvs = [b for b in u["btv"].dropna().unique()]
        canv = sorted({f"{b}/f{f}" for b, f in zip(u["btv"], u["canvas_f"]) if isinstance(b, str) and isinstance(f, str)})
        top_subj = u["Sujet"].value_counts().head(8).to_dict()
        inst = "Bibliothèque de l'Arsenal" if str(cote).startswith("Arsenal") else "Bibliothèque nationale de France"
        rows.append(row(
            register_id=f"mandragore:{cid}", source="mandragore", source_record_id=cid,
            production_unit_id=f"BnF:{cote}", decoration_campaign_id=cid,
            holding_institution=inst, holding_settlement="Paris", shelfmark=str(cote),
            date_text=c["Date"], origin_text=c["Lieu"], artist_attribution=c["Artiste"],
            genre=te_titles.get(cote), illustration_technique=json.dumps(top_subj, ensure_ascii=False),
            decorated=True, iiif_manifest=";".join(f"https://mandragore.bnf.fr/{b}/manifest.json" for b in btvs) or None,
            iiif_canvas_ids=";".join(canv[:400]) or None, annotated_regions_available=bool(canv),
            image_rights="Gallica conditions d'utilisation (non-commercial reuse free; commercial on request)",
            metadata_rights="Licence ouverte de l'État (Etalab)", retrieval_status="metadata",
            access_flags="images via mandragore.bnf.fr IIIF (gallica.bnf.fr behind Cloudflare challenge: not used)",
            original_fields={k: str(v) for k, v in c.items()} | {"n_decoration_units": int(len(u))}))
    return rows


# ------------------------------------------------------------------ HSP
def ad_hsp():
    iiif = load_pickle(os.path.join(CKPT, "hsp_illuminated_iiif.pkl"))
    iiif_ids = {i for p in iiif["pages"].values() for i in p}
    digimap = load_pickle(os.path.join(CKPT, "hsp_digitizeds_map.pkl"), {})
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, "hsp", "search", "illuminated", "*.json"))):
        for p in json.load(open(f))["payload"]:
            dtxt = "; ".join(p.get("orig-date-lang-display") or [])
            rows.append(row(
                register_id=f"hsp:{p['id']}", source="hsp", source_record_id=p["id"],
                production_unit_id=p.get("group-id"), holding_institution=p.get("repository-display"),
                holding_settlement=p.get("settlement-display"), shelfmark=p.get("idno-display"),
                date_text=(p.get("orig-date-lang-display") or [None])[0], origin_text=p.get("orig-place-display"),
                substrate=p.get("material-display"), genre=p.get("title-display"), decorated=True,
                iiif_manifest=(";".join(digimap[p["id"]]) if p["id"] in digimap else
                               ("unresolved (iiif facet set, no manifest in digitizeds index)" if p["id"] in iiif_ids else None)),
                annotated_regions_available=False, image_rights="per holding library (see manifest)",
                metadata_rights="HSP (CC BY-SA per portal terms; UNVERIFIED for API)",
                retrieval_status="metadata", access_flags=("iiif_digitised" if p["id"] in iiif_ids else "no_iiif"),
                original_fields=p | {"all_date_strings": dtxt}))
    return rows


# ------------------------------------------------------------------ Bodleian
T = "{http://www.tei-c.org/ns/1.0}"


def _txt(e):
    return re.sub(r"\s+", " ", "".join(e.itertext())).strip() if e is not None else None


def ad_bodleian():
    rows = []
    files = glob.glob(os.path.join(RAW, "bodleian", "git", "medieval-mss", "collections", "*", "*.xml"))
    for fpath in sorted(files):
        try:
            root = ET.parse(fpath).getroot()
        except ET.ParseError:
            continue
        ms = root.find(f".//{T}msDesc")
        if ms is None:
            continue
        ident = ms.find(f"{T}msIdentifier")
        shelf = _txt(ident.find(f"{T}idno")) if ident is not None else None
        msid = ms.get("{http://www.w3.org/XML/1998/namespace}id")
        uuids = re.findall(r"digital\.bodleian\.ox\.ac\.uk/objects/([0-9a-f-]{36})", ET.tostring(ms, encoding="unicode"))
        manifest = ";".join(f"https://iiif.bodleian.ox.ac.uk/iiif/manifest/{u}.json" for u in dict.fromkeys(uuids)) or None
        parts = ms.findall(f"{T}msPart")
        units = [(p, p.get("{http://www.w3.org/XML/1998/namespace}id") or f"part{i+1}") for i, p in enumerate(parts)
                 if p.find(f".//{T}origin") is not None] or [(ms, "whole")]
        for el, pid in units:
            od = el.find(f".//{T}origin/{T}origDate")
            op = el.find(f".//{T}origin/{T}origPlace")
            e = l = None
            if od is not None:
                for a, b in (("notBefore", "notAfter"), ("from", "to"), ("when", "when")):
                    if od.get(a) or od.get(b):
                        try:
                            e = int(re.match(r"-?\d+", od.get(a) or od.get(b)).group(0))
                            l = int(re.match(r"-?\d+", od.get(b) or od.get(a)).group(0))
                        except (AttributeError, TypeError):
                            pass
                        break
            deco = el.findall(f".//{T}decoNote")
            dtypes = sorted({d.get("type") or "" for d in deco})
            decorated = any(t not in ("none", "unfilled", "") for t in dtypes) or any(
                re.search(r"miniat|histori|drawing|illustr|figur", _txt(d) or "", re.I) for d in deco)
            supp = el.find(f".//{T}supportDesc")
            rows.append(row(
                register_id=f"bodleian:{msid}:{pid}", source="bodleian", source_record_id=msid,
                production_unit_id=f"{msid}:{pid}", holding_institution="Bodleian Library",
                holding_settlement="Oxford", shelfmark=shelf,
                date_text=_txt(od), earliest=e, latest=l if e is not None else None,
                date_rule=("tei_attributes" if e is not None else None),
                origin_text=_txt(op), substrate=(supp.get("material") if supp is not None else None),
                illustration_technique=";".join(dtypes) or None, genre=_txt(el.find(f".//{T}msItem/{T}title")),
                decorated=decorated, iiif_manifest=manifest, annotated_regions_available=False,
                image_rights="Bodleian: CC BY-NC 4.0 for most Digital Bodleian images (UNVERIFIED per item)",
                metadata_rights="Bodleian medieval-mss: CC BY 4.0 (repo licence; UNVERIFIED)",
                retrieval_status="metadata", access_flags=("iiif_digitised" if manifest else "no_iiif"),
                original_fields={"file": os.path.relpath(fpath, RAW), "origDate_attrs": dict(od.attrib) if od is not None else None,
                                 "origDate_text": _txt(od), "origPlace": _txt(op), "decoNote_types": dtypes,
                                 "decoNote_text": " | ".join(filter(None, (_txt(d) for d in deco)))[:2000],
                                 "cert": od.get("cert") if od is not None else None}))
    return rows


# ------------------------------------------------------------------ Manus
def ad_manus():
    pk = os.path.join(RAW, "manus_1201_1500", "data", "checkpoints", "extract.pkl")
    src = "1201-1500"
    if not os.path.exists(pk):
        pk = os.path.join(ROOT, "..", "manus_harvest", "data", "checkpoints", "extract.pkl")
        src = "1400-1450 (extension not yet complete)"
    recs = load_pickle(pk, {"records": {}})["records"]
    rows = []
    for bid, r in recs.items():
        ds = [d for d in r.get("dates", []) if d.get("type") not in ("decorazione",) and (d.get("from") or d.get("when"))]
        e = l = None
        if ds:
            try:
                e = min(int(re.match(r"\d+", d.get("from") or d.get("when")).group(0)) for d in ds)
                l = max(int(re.match(r"\d+", d.get("to") or d.get("from") or d.get("when")).group(0)) for d in ds)
            except (AttributeError, TypeError):
                e = l = None
        places = r.get("places") or []
        rows.append(row(
            register_id=f"manus:{bid}", source="manus", source_record_id=bid,
            production_unit_id=f"manus:{bid}", holding_institution=r.get("institution"),
            holding_settlement=r.get("settlement"), shelfmark=r.get("segnatura") or r.get("title_shelfmark"),
            date_text="; ".join(f"{d.get('from') or d.get('when')}-{d.get('to') or ''}" for d in ds) or None,
            earliest=e, latest=l if e is not None else None, date_rule="tei_origDate" if e is not None else None,
            origin_text=" | ".join(places) or None,
            region=(None if places else "UNKNOWN"), region_rule=(None if places else "no luogo di copia (repository NOT used)"),
            substrate="; ".join(r.get("materials_support", [])) or None,
            illustration_technique=(r.get("decoration_text") or "")[:500] or None,
            artist_attribution="; ".join(sum((v for k, v in (r.get("names_by_role") or {}).items()
                                              if re.search(r"illustr|miniat", k)), [])) or None,
            decorated=bool(r.get("has_decoration_flag")),
            iiif_manifest=None, annotated_regions_available=False,
            image_rights="per holding library (Internet Culturale / library viewers; mostly not IIIF)",
            metadata_rights="ICCU Manus Online (terms UNVERIFIED)", retrieval_status="metadata",
            access_flags=("image_links:" + " ".join(r.get("digital_image_links", [])[:3])) if r.get("digital_image_links") else "no_image_link",
            original_fields={"manus_source": src, "title": r.get("title_shelfmark"), "scope": r.get("scope_basis"),
                             "places": places, "dates": r.get("dates")}))
    return rows


# ------------------------------------------------------------------ KB Byvanck (quarantined)
def ad_kb():
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, "kb_byvanck", "oai", "BYVANCK_dcx", "*.xml"))):
        t = open(f, encoding="utf-8", errors="replace").read()
        for rec in re.findall(r"<record>(.*?)</record>", t, re.S):
            if 'status="deleted"' in rec:
                continue
            g = lambda tag: (re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", rec, re.S) or [None, None])[1]
            rid = g("dcx:recordIdentifier")
            shelf = g("dc:identifier")
            spatials = [s for s in re.findall(r"<dcterms:spatial(?![^>]*code)[^>]*>(.*?)</dcterms:spatial>", rec, re.S)]
            rows.append(row(
                register_id=f"kb:{rid}", source="kb_byvanck", source_record_id=rid, production_unit_id=f"kb:{rid}",
                holding_institution=(shelf or "").split(",")[1].strip() if shelf and "," in shelf else None,
                holding_settlement=(shelf or "").split(",")[0].strip() if shelf else None,
                shelfmark=(shelf or "").split(",")[-1].strip() if shelf else None,
                date_text=g("dc:date"), origin_text="; ".join(spatials) or None, substrate=g("dcterms:medium"),
                genre=g("dc:title"), decorated=True, iiif_manifest=None, annotated_regions_available=True,
                image_rights="Public Domain Mark (ByvanckB images, per KB)", metadata_rights="CC0 (per KB)",
                retrieval_status="metadata", access_flags="robots.txt Disallow / overridden by user instruction 2026-12-01 (documented OAI-PMH API, CC0)",
                original_fields={"raw": rec[:4000]}))
    return rows


# ------------------------------------------------------------------ EggyK
def ad_eggyk():
    import csv
    p = os.path.join(RAW, "eggyk", "sheets_csv", "Imagery_Categorisation.csv")
    rows = []
    rd = list(csv.reader(open(p, encoding="utf-8")))
    hdr_i = next(i for i, r in enumerate(rd) if r and r[0].startswith("Manuscript / Source"))
    for i, r in enumerate(rd[hdr_i + 1:], start=hdr_i + 1):
        if not r or not r[0].strip():
            continue
        name, url = r[0], r[1]
        e, l = r[2], r[4]
        try:
            e = int(float(e)) if e not in ("", "-", "?") else None
            l = int(float(l)) if l not in ("", "-", "?") else e
        except ValueError:
            e = l = None
        parts = [x.strip() for x in name.split(",")]
        sett = parts[0]
        shelf_only = parts[-1] if len(parts) >= 3 else name
        rows.append(row(
            register_id=f"eggyk:row{i}", source="eggyk", source_record_id=f"row{i}", production_unit_id=f"eggyk:row{i}",
            holding_settlement=sett, holding_institution=(parts[1] if len(parts) >= 3 else None),
            shelfmark=shelf_only, date_text=f"{r[2]}-{r[4]}", earliest=e,
            latest=l if e is not None else None, date_rule="sheet_numeric" if e is not None else None,
            origin_text=" / ".join(x for x in (r[5], r[6]) if x and x != "?") or None,
            decorated=True, iiif_manifest=None, image_rights="unknown (links to holding libraries)",
            metadata_rights="EggyK community spreadsheet (terms unknown)", retrieval_status="metadata",
            access_flags="SELECTION-BIASED: zodiac-imagery search frame; candidate list only",
            original_fields={"row": r[:40], "url": url}))
    return rows


# ------------------------------------------------------------------ ManuComp (Supabase release r16)
REPO_LIKE = re.compile(r"bibliot|librar|universit|stiftsbib|staatsbib|archiv|museum|apostolica|kloster(bib)?|"
                       r"see merlon|collection|sammlung", re.I)


def ad_manucomp():
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, "manucomp", "r16_manuscripts_part*.json"))):
        for r in json.load(open(f, encoding="utf-8")):
            po = r.get("place_of_origin")
            repo_like = bool(po and REPO_LIKE.search(po))
            lib = r.get("library_held") or ""
            nm = r.get("name") or ""
            parts = [x.strip() for x in nm.split(",")]
            shelf = parts[-1] if len(parts) >= 2 else nm
            mcity = re.match(r"^(?:(?:France|Germany|Italy|Spain|Austria|Switzerland|Belgium|Netherlands|United Kingdom|"
                             r"England|Deutschland|Italia|Vatican City),\s*)?([^,.]+)[.,]", nm)
            sett = mcity.group(1).strip() if mcity else (lib.split(",")[0].strip() if lib else None)
            if re.search(r"biblioth.que nationale de france", nm, re.I):
                sett = "Paris"
            rows.append(row(
                register_id=f"manucomp:{r['manuscript_id']}", source="manucomp", source_record_id=r["manuscript_id"],
                production_unit_id=f"manucomp:{r['manuscript_id']}", holding_institution=lib or None,
                holding_settlement=sett, shelfmark=shelf,
                date_text=r.get("date_display"), earliest=r.get("date_start"),
                latest=r.get("date_end") if r.get("date_start") is not None else None,
                date_rule=("manucomp_date_start_end" if r.get("date_start") is not None else None),
                origin_text=(None if repo_like else po),
                region=("UNKNOWN" if repo_like or not po else None),
                region_rule=("place_of_origin is a repository (not used)" if repo_like else None),
                artist_attribution="; ".join(r.get("workshop_keys") or []) or None,
                genre="; ".join(r.get("topic_keys") or []) or None, decorated=None,
                iiif_manifest=r.get("iiif_manifest_url"), annotated_regions_available=False,
                image_rights="per holding library (see manifest)", metadata_rights="user's ManuComp release r16 (Supabase)",
                retrieval_status="metadata",
                access_flags="SELECTION-BIASED: Voynich-adjacent curated comparanda (ManuComp); candidate list only",
                original_fields=r))
    return rows


# ------------------------------------------------------------------ IRHT Arca (robots overridden by user, 2026-12-01)
def ad_arca():
    rows, seen = [], set()
    files = sorted(glob.glob(os.path.join(RAW, "irht", "api", "arca_parts", "*", "*.json")) +
                   glob.glob(os.path.join(RAW, "irht", "api", "arca_pages", "*.json")))
    for f in files:
        for r in json.load(open(f, encoding="utf-8")).get("data", []):
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            sm = r.get("shelfmark") or {}
            col = sm.get("collection") or {}
            rep = col.get("repository") or {}
            city = (rep.get("city") or {})
            mans = [x.get("manifest_url") for x in (r.get("reproductions") or []) if x.get("manifest_url")]
            ill = [i.get("name") for i in (r.get("illustrations") or [])]
            rows.append(row(
                register_id=f"arca:{r['id']}", source="arca", source_record_id=str(r["id"]),
                production_unit_id=f"arca:{r.get('ark')}", holding_institution=rep.get("name"),
                holding_settlement=city.get("name"), shelfmark=(sm.get("idno") or sm.get("identifier")),
                date_text=r.get("dating"), origin_text=None, region="UNKNOWN",
                region_rule="Arca records holding location only (repository NOT used)",
                substrate=r.get("support"), illustration_technique=";".join(ill) or None, genre=r.get("content"),
                decorated=any(i in ("iconographie", "ornement", "héraldique") for i in ill),
                iiif_manifest=";".join(mans) or None, annotated_regions_available=False,
                image_rights="per holding library / IRHT (verify per manifest)", metadata_rights="IRHT Arca API",
                retrieval_status="metadata", access_flags="robots.txt (ClaudeBot) overridden by user instruction 2026-12-01",
                original_fields=r))
    return rows


ADAPTERS = {"mandragore": ad_mandragore, "hsp": ad_hsp, "bodleian": ad_bodleian, "manus": ad_manus,
            "kb_byvanck": ad_kb, "eggyk": ad_eggyk, "manucomp": ad_manucomp, "arca": ad_arca}


def main():
    want = sys.argv[1:] or list(ADAPTERS)
    allrows = []
    for name in ADAPTERS:
        ck = os.path.join(CKPT, f"register_{name}.pkl")
        if name in want or not os.path.exists(ck):
            rows = ADAPTERS[name]()
            save_pickle(ck, rows)
            log(f"register {name}: {len(rows)} rows")
        allrows += load_pickle(ck, [])
    df = pd.DataFrame(allrows, columns=COLS)
    # make register_id unique: duplicates (same Bodleian xml:id for several items / one Mandragore campaign
    # under two shelfmarks) get a stable suffix from the shelfmark hash
    import hashlib
    dmask = df.register_id.duplicated(keep=False)
    df.loc[dmask, "register_id"] = df.loc[dmask].apply(
        lambda r: f"{r.register_id}#{hashlib.sha1(str(r.shelfmark).encode()).hexdigest()[:6]}", axis=1)
    assert df.register_id.is_unique, "register_id still not unique"
    # cross-source duplicate groups (same normalised settlement|shelfmark in >1 source)
    dup = df.dropna(subset=["dedup_key"]).groupby("dedup_key")["source"].nunique()
    multi = set(dup[dup > 1].index)
    df["dup_group"] = df["dedup_key"].where(df["dedup_key"].isin(multi))
    pri = {"bodleian": 0, "mandragore": 0, "hsp": 1, "manus": 1, "kb_byvanck": 2, "manucomp": 3, "arca": 4, "eggyk": 9}
    df["_p"] = df["source"].map(pri)
    df["is_primary"] = True
    # within a cross-source group, demote only rows whose SOURCE has lower priority than the best source
    # present; all rows of the best source stay primary (e.g. several Mandragore campaigns of one MS)
    sub = df[df["dup_group"].notna()]
    best = sub.groupby("dup_group")["_p"].transform("min")
    df.loc[sub.index[sub["_p"] > best], "is_primary"] = False
    df = df.drop(columns=["_p"])
    for c in ("earliest", "latest"):
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
    # 2026-12-01: user authorised publication ("Public is fine"), so the public register now carries all
    # sources incl. EggyK and ManuComp rows. EggyK rows are a zodiac-selected candidate list
    # (selection-biased): filter source != "eggyk" for any frame-based analysis.
    # register/local_only/ copy kept for path compatibility with earlier scripts.
    os.makedirs(os.path.join(REG, "local_only"), exist_ok=True)
    df.to_parquet(os.path.join(REG, "local_only", "unified_register_with_eggyk.parquet"), index=False)
    df.to_parquet(os.path.join(REG, "unified_register.parquet"), index=False)
    df.to_csv(os.path.join(REG, "unified_register.csv"), index=False)
    log(f"register: {len(df)} rows; sources {df['source'].value_counts().to_dict()}; "
        f"cross-source dup groups {len(multi)}; non-primary rows {int((~df['is_primary']).sum())}")


if __name__ == "__main__":
    main()
