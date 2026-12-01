"""Phase C: stratified image-acquisition pilot (protocol frozen in RESULTS_RUNNING.md, 2026-12-01).

6 regions x 4 periods, <=10 manuscripts per cell, <=3 images per manuscript, selection by metadata
only (never by image content). Every image: provenance JSON line (pilot/provenance.jsonl) with source,
register id, shelfmark, manifest, canvas id + label, region xywh, request URL, size, sha256, rights text.
Per-host robots.txt is checked at runtime; hosts excluded in Phase A are never contacted.
Checkpoint after every manuscript: checkpoints/pilot.pkl. Re-running resumes.
"""
import hashlib
import io
import json
import os
import re
import sys
import urllib.robotparser as rp
from urllib.parse import urlparse

import pandas as pd
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rcommon
from rcommon import CKPT, RAW, atomic_write_bytes, fetch, load_pickle, log, log_failure, now, save_pickle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PILOT = os.path.join(ROOT, "pilot")
IMG = os.path.join(PILOT, "images")
os.makedirs(IMG, exist_ok=True)
SEED = "ROUGE-PILOT-2026-12-01|"
REGIONS = ["GER", "FRA", "LOW", "ITA", "IBE", "BRI"]
PERIODS = ["1201-1300", "1301-1400", "1401-1450", "1451-1500"]
PER_CELL, MAX_ATTEMPTS, PER_MS = 10, 30, 3
SIZE = "!2000,2000"
EXCLUDED_HOSTS = ("gallica.bnf.fr", "bvmm.irht.cnrs.fr", "arca.irht.cnrs.fr", "api.irht.cnrs.fr",
                  "services.kb.nl", "datosabiertos.bne.es")
rcommon.HOST_DELAY.update({"mandragore.bnf.fr": 1.5, "iiif.bodleian.ox.ac.uk": 1.0, "default": 1.5})

NONFIG = re.compile(r"^(lettre (ornee|ornée|filigranee|filigranée|champie|armoriee|armoriée|zoomorphe|"
                    r"anthropomorphe|cadelee|cadelée)|encadrement|decor marginal|décor marginal|bandeau|"
                    r"bout-de-ligne|table|schema|schéma|signature de cahier|indication|croix|flore|"
                    r"non identifie|non identifié|pyle|pylè|rebus|rébus|bible, nouveau testament, canons|"
                    r"art militaire|astronomie|carte|plan|armoiries|ex-libris|monogramme)", re.I)
FIGTXT = re.compile(r"miniatur|historiat|drawing|figur|portrait|scene|christ|virgin|saint|\bman\b|\bwoman\b|"
                    r"\bmen\b|king|queen|author|evangelist|angel|bust|head", re.I)
BINDING = re.compile(r"cover|binding|spine|einband|ruckendeckel|rückendeckel|vorderdeckel|spiegel|flyleaf|"
                     r"endleaf|guard|colour ?chart|color ?chart|farbkeil|ruler|front|back|reliure|plat", re.I)


def h(x):
    return hashlib.sha256((SEED + x).encode()).hexdigest()


# ------------------------------------------------------------------ robots cache
_robots = {}


def allowed(url):
    host = urlparse(url).netloc
    if any(host.endswith(x) for x in EXCLUDED_HOSTS):
        return False, "excluded_host_phaseA"
    if host not in _robots:
        r, _, _ = fetch(f"https://{host}/robots.txt", max_tries=2, timeout=30)
        p = rp.RobotFileParser()
        txt = r.text if (r is not None and r.status_code == 200 and "html" not in r.headers.get("Content-Type", "")) else ""
        p.parse(txt.splitlines())
        _robots[host] = (p, bool(txt))
        if r is not None:
            rcommon.save_raw("robots", f"{host}.robots.txt", r, f"https://{host}/robots.txt")
    p, has = _robots[host]
    if not has:
        return True, "no_robots"
    path = urlparse(url).path or "/"
    for ag in ("*", "ClaudeBot", "Claude-User", "anthropic-ai"):
        if not p.can_fetch(ag, path):
            return False, f"robots_disallow:{ag}"
    return True, "robots_allow"


# ------------------------------------------------------------------ IIIF helpers
def canvases(man):
    out = []
    if man.get("sequences"):
        for c in man["sequences"][0].get("canvases", []):
            try:
                res = c["images"][0]["resource"]
                svc = res.get("service") or {}
                svc = svc[0] if isinstance(svc, list) else svc
                out.append({"id": c.get("@id"), "label": _lab(c.get("label")), "w": c.get("width"), "h": c.get("height"),
                            "service": (svc.get("@id") or svc.get("id") or "").rstrip("/"),
                            "profile": str(svc.get("profile") or svc.get("@context") or ""),
                            "image_url": res.get("@id")})
            except (KeyError, IndexError, TypeError):
                continue
    elif man.get("items"):
        for c in man["items"]:
            try:
                body = c["items"][0]["items"][0]["body"]
                svc = body.get("service") or [{}]
                svc = svc[0] if isinstance(svc, list) else svc
                out.append({"id": c.get("id"), "label": _lab(c.get("label")), "w": c.get("width"), "h": c.get("height"),
                            "service": (svc.get("@id") or svc.get("id") or "").rstrip("/"),
                            "profile": str(svc.get("type") or svc.get("profile") or ""), "image_url": body.get("id")})
            except (KeyError, IndexError, TypeError):
                continue
    return out


def _lab(l):
    if isinstance(l, dict):
        v = next(iter(l.values()), [""])
        return v[0] if isinstance(v, list) and v else str(v)
    if isinstance(l, list):
        return str(l[0]) if l else ""
    return str(l or "")


def rights_of(man):
    keys = ("license", "rights", "attribution", "requiredStatement")
    return json.dumps({k: man.get(k) for k in keys if man.get(k)}, ensure_ascii=False)[:1500]


def image_request(cv, region="full"):
    """Ordered list of request URLs: !2000,2000 first, then size-syntax fallbacks (amendment 2026-12-01:
    some servers return HTTP 500 for the !w,h form). Selection of the page/region is unchanged."""
    svc = cv["service"]
    v1 = "/1/" in cv["profile"] or "image-api/1" in cv["profile"] or "stanford" in cv["profile"]
    v3 = "ImageService3" in cv["profile"] or "/3/" in cv["profile"]
    q = "native" if v1 else "default"
    if svc:
        sizes = [SIZE, "2000,", ("max" if v3 else "full")]
        return [f"{svc}/{region}/{sz}/0/{q}.jpg" for sz in sizes]
    return [cv["image_url"]] if cv.get("image_url") else []


def get_image(urls, meta, store_dir, name):
    if isinstance(urls, str):
        urls = [urls]
    if not urls:
        return None, "no_image_url"
    ok, why = allowed(urls[0])
    if not ok:
        return None, why
    errs = []
    for url in urls:
        r, tries, err = fetch(url, max_tries=2, timeout=180, context="img")
        if r is not None and r.status_code == 200 and len(r.content) >= 2000:
            try:
                Image.open(io.BytesIO(r.content)).verify()
                break
            except Exception as e:  # noqa
                errs.append(f"not_image:{type(e).__name__}")
                continue
        errs.append(f"fetch_fail:{err or ('short ' + str(len(r.content)) + 'B' if r is not None else '')}")
    else:
        return None, "|".join(errs)
    meta = dict(meta, size_fallback_used=(url != urls[0]))
    b = r.content
    if len(b) < 2000:
        return None, f"too_small:{len(b)}B"
    try:
        im = Image.open(io.BytesIO(b))
        im.load()
    except Exception as e:  # noqa
        return None, f"not_image:{type(e).__name__}"
    w, hh = im.size
    long_side = max(w, hh)
    res = "ok" if long_side >= 1500 else ("marginal" if long_side >= 800 else "insufficient")
    path = os.path.join(store_dir, name)
    atomic_write_bytes(path, b)
    rec = dict(meta, request_url=url, final_url=r.url, width=w, height=hh, mode=im.mode, bytes=len(b),
               sha256=hashlib.sha256(b).hexdigest(), resolution_class=res, retrieved=now(),
               content_type=r.headers.get("Content-Type"), attempts=tries,
               file=os.path.relpath(path, ROOT))
    with open(os.path.join(PILOT, "provenance.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec, "ok"


# ------------------------------------------------------------------ source-specific page selection
def mdg_targets(row, ud):
    u = ud[(ud["CD"] == row.source_record_id) & ud["Reproduction"].notna()]
    u = u[~u["Sujet"].astype(str).str.strip().str.match(NONFIG)]
    u = u.assign(_h=u["ID UD"].astype(str).map(h)).sort_values("_h")
    out, seen = [], set()
    for _, x in u.iterrows():
        m = re.search(r"(ark:/12148/btv1b[0-9a-z]+)/f(\d+)", str(x["Reproduction"]))
        if not m or m.group(0) in seen:
            continue
        seen.add(m.group(0))
        out.append({"btv": m.group(1), "f": m.group(2), "ud": x["ID UD"], "sujet": str(x["Sujet"]), "folio": x["Feuillet"]})
        if len(out) >= PER_MS:
            break
    return out


def acquire_mandragore(row, ud, store):
    recs, notes = [], []
    for t in mdg_targets(row, ud):
        base = f"https://mandragore.bnf.fr/iiif/{t['btv']}/f{t['f']}"
        al_url = f"https://mandragore.bnf.fr/{t['btv']}/f{t['f']}/annotationList.json"
        region, ann_label = "full", None
        r, _, err = fetch(al_url, max_tries=3, timeout=60)
        if r is not None and r.status_code == 200:
            atomic_write_bytes(os.path.join(store, f"f{t['f']}_annotationList.json"), r.content)
            try:
                res = r.json().get("resources", [])
                cands = []
                for a in res:
                    sel = (a.get("on") or {}).get("selector", {})
                    v = (sel.get("default") or sel).get("value", "")
                    m = re.search(r"xywh=(\d+),(\d+),(\d+),(\d+)", v)
                    if m:
                        txt = re.sub(r"<[^>]+>", "", (a.get("resource") or {}).get("chars", ""))
                        x, y, w, hh = map(int, m.groups())
                        cands.append((txt, x, y, w, hh))
                match = [c for c in cands if c[0].strip().lower() == t["sujet"].strip().lower()]
                pick = (match or sorted(cands, key=lambda c: -c[3] * c[4]))[:1]
                if pick:
                    _, x, y, w, hh = pick[0]
                    region, ann_label = f"{x},{y},{w},{hh}", pick[0][0]
            except ValueError:
                notes.append("annotationList_not_json")
        cv = {"service": base, "profile": "http://iiif.io/api/image/1/context.json", "image_url": None}
        meta = {"register_id": row.register_id, "source": "mandragore", "shelfmark": row.shelfmark,
                "manifest": f"https://mandragore.bnf.fr/{t['btv']}/manifest.json", "canvas_id": f"{base}",
                "canvas_label": t["folio"], "region_xywh": region, "annotation_label": ann_label,
                "decoration_unit": t["ud"], "ud_subject": t["sujet"],
                "selection_rule": "mandragore figurative UD, hash order; region=matching annotation else largest",
                "rights": "Gallica/BnF conditions d'utilisation; metadata Licence ouverte"}
        # filename must include the ark: each Mandragore decoration unit has its own btv1b ark and most
        # are f1, so f"f{n}_..." alone collided and overwrote images (bug fixed 2026-12-01, see c04).
        btvid = t["btv"].split("/")[-1]
        rec, why = get_image(image_request(cv, region), meta, store,
                             f"{btvid}_f{t['f']}_{region.replace(',', '-')}.jpg")
        (recs.append(rec) if rec else notes.append(f"f{t['f']}:{why}"))
    return recs, notes


def fol_norm(s):
    m = re.search(r"(\d+)\s*([rv])", str(s).lower())
    return f"{int(m.group(1))}{m.group(2)}" if m else None


def acquire_iiif_manifest(row, man_url, store, cited_folios=None):
    recs, notes = [], []
    ok, why = allowed(man_url)
    if not ok:
        return [], [f"manifest:{why}"]
    r, _, err = fetch(man_url, max_tries=3, timeout=90)
    if r is None or r.status_code != 200:
        return [], [f"manifest_fail:{err}"]
    atomic_write_bytes(os.path.join(store, "manifest.json"), r.content)
    try:
        man = r.json()
    except ValueError:
        return [], ["manifest_not_json"]
    cvs = [c for c in canvases(man) if not BINDING.search(c["label"] or "")]
    if not cvs:
        return [], ["no_canvases"]
    chosen, rule = [], ""
    if cited_folios:
        bylab = {}
        for c in cvs:
            k = fol_norm(c["label"])
            if k:
                bylab.setdefault(k, c)
        hits = [bylab[f] for f in dict.fromkeys(cited_folios) if f in bylab]
        hits = sorted(hits, key=lambda c: h(row.register_id + c["id"]))
        chosen, rule = hits[:PER_MS], "catalogue-cited figurative folio"
    if not chosen:
        chosen = sorted(cvs, key=lambda c: h(row.register_id + str(c["id"])))[:PER_MS]
        rule = "hash-ordered non-binding canvas (no catalogue locus)"
    for i, c in enumerate(chosen):
        meta = {"register_id": row.register_id, "source": row.source, "shelfmark": row.shelfmark,
                "manifest": man_url, "canvas_id": c["id"], "canvas_label": c["label"], "canvas_w": c["w"],
                "canvas_h": c["h"], "region_xywh": "full", "selection_rule": rule, "rights": rights_of(man)}
        rec, why = get_image(image_request(c), meta, store, f"c{i}_{re.sub(r'[^A-Za-z0-9]+', '_', c['label'] or 'x')[:30]}.jpg")
        (recs.append(rec) if rec else notes.append(f"{c['label']}:{why}"))
    return recs, notes


def main():
    df = pd.read_parquet(os.path.join(ROOT, "register", "local_only", "unified_register_with_eggyk.parquet"))
    ud = pd.read_pickle(os.path.join(CKPT, "mdg_UD.pkl"))
    digi = load_pickle(os.path.join(CKPT, "hsp_digitizeds_map.pkl"), {})
    fr = df[df.is_primary & df.decorated.fillna(False) & df.region.isin(REGIONS) & df.period_strict.notna()
            & df.localisation_confidence.isin(["high", "medium"]) & df.source.isin(["mandragore", "bodleian", "hsp"])]
    fr = fr[(fr.source != "bodleian") | fr.iiif_manifest.notna()]
    fr = fr[(fr.source != "hsp") | fr.source_record_id.isin(digi.keys())]
    fr = fr[(fr.source != "mandragore") | fr.annotated_regions_available.fillna(False)]
    fr = fr.assign(_h=fr.register_id.map(h))
    frame_counts = fr.groupby(["region", "period_strict", "source"]).size().unstack(fill_value=0)
    frame_counts.to_csv(os.path.join(PILOT, "sampling_frame_counts.csv"))
    ck = os.path.join(CKPT, "pilot.pkl")
    st = load_pickle(ck, {"done": {}, "cells": {}})
    for reg in REGIONS:
        for per in PERIODS:
            cell = f"{reg}|{per}"
            cs = st["cells"].setdefault(cell, {"success": [], "attempts": [], "skips": []})
            sub = fr[(fr.region == reg) & (fr.period_strict == per)]
            queues = {s: list(g.sort_values("_h").itertuples()) for s, g in sub.groupby("source")}
            order, seen_units = [], set()
            while any(queues.values()):
                for s in sorted(queues):
                    if queues[s]:
                        order.append(queues[s].pop(0))
            for row in order:
                if len(cs["success"]) >= PER_CELL or len(cs["attempts"]) >= MAX_ATTEMPTS:
                    break
                if row.production_unit_id in seen_units:
                    continue
                seen_units.add(row.production_unit_id)
                if row.register_id in st["done"]:
                    continue
                store = os.path.join(IMG, reg, per, re.sub(r"[^A-Za-z0-9_.-]+", "_", row.register_id))
                os.makedirs(store, exist_ok=True)
                try:
                    if row.source == "mandragore":
                        recs, notes = acquire_mandragore(row, ud, store)
                    elif row.source == "bodleian":
                        of = json.loads(row.original_fields)
                        cited = []
                        for seg in re.split(r"\|", of.get("decoNote_text") or ""):
                            if FIGTXT.search(seg):
                                cited += [fol_norm(m) for m in re.findall(r"(?:fol|ff?)\.?\s*\d+\s*[rv]", seg, re.I)]
                        recs, notes = acquire_iiif_manifest(row, row.iiif_manifest.split(";")[0], store, [c for c in cited if c])
                    else:
                        recs, notes = acquire_iiif_manifest(row, digi[row.source_record_id][0], store)
                except Exception as e:  # noqa
                    recs, notes = [], [f"exception:{type(e).__name__}:{str(e)[:120]}"]
                st["done"][row.register_id] = {"cell": cell, "n_images": len(recs), "notes": notes}
                cs["attempts"].append(row.register_id)
                if recs:
                    cs["success"].append(row.register_id)
                else:
                    cs["skips"].append((row.register_id, notes))
                    log_failure({"step": "pilot", "register_id": row.register_id, "notes": notes})
                save_pickle(ck, st)
                log(f"pilot {cell}: {row.register_id} images={len(recs)} notes={notes[:2]} "
                    f"[{len(cs['success'])}/{PER_CELL} ok, {len(cs['attempts'])} tried]")
            cs["frame_size"] = int(len(sub))
            save_pickle(ck, st)
            log(f"pilot CELL {cell}: success {len(cs['success'])}/{PER_CELL} attempts {len(cs['attempts'])} frame {len(sub)}")


if __name__ == "__main__":
    main()
