"""Phase A step 1: reachability and endpoint probe for every provider.

Each entry is (provider, label, url). URLs are the documentation pages given by the user plus
CANDIDATE machine endpoints (OAI-PMH / SRU / IIIF / REST) that are only treated as verified if the probe
returns a parseable response. Raw bodies and headers are saved to raw/<provider>/probe/.
Result table -> out/endpoint_probe.csv. Checkpoint -> checkpoints/probe.pkl.
"""
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcommon import CKPT, OUT, fetch, load_pickle, log, save_pickle, save_raw

PROBES = [
    # 1 BnF Mandragore dumps
    ("bnf_mandragore", "doc_dumps", "https://api.bnf.fr/fr/dumps-mandragore"),
    ("bnf_mandragore", "robots", "https://api.bnf.fr/robots.txt"),
    ("bnf_mandragore", "mandragore_site", "https://mandragore.bnf.fr/"),
    ("bnf_mandragore", "gallica_iiif_sample", "https://gallica.bnf.fr/iiif/ark:/12148/btv1b8451636s/manifest.json"),
    ("bnf_mandragore", "gallica_robots", "https://gallica.bnf.fr/robots.txt"),
    # 2 BnF segmented sample
    ("bnf_segmented", "doc_segmented", "https://api.bnf.fr/fr/mandragore-echantillon-segmente-2019"),
    # 3 IRHT Initiale / BVMM
    ("irht", "initiale_home", "https://initiale.irht.cnrs.fr/en/"),
    ("irht", "initiale_robots", "https://initiale.irht.cnrs.fr/robots.txt"),
    ("irht", "bvmm_home", "https://bvmm.irht.cnrs.fr/"),
    ("irht", "bvmm_robots", "https://bvmm.irht.cnrs.fr/robots.txt"),
    # 4 KB Byvanck
    ("kb_byvanck", "doc_dataset", "https://www.kb.nl/en/research-find/datasets/middeleeuwse-verluchte-handschriften-dataset"),
    ("kb_byvanck", "oai_identify_candidate", "http://services.kb.nl/mdo/oai?verb=Identify"),
    ("kb_byvanck", "oai_sets_candidate", "http://services.kb.nl/mdo/oai?verb=ListSets"),
    ("kb_byvanck", "sru_explain_candidate", "http://jsru.kb.nl/sru/sru?version=1.2&operation=explain"),
    # 5 Biblissima
    ("biblissima", "collections", "https://iiif.biblissima.fr/collections/"),
    ("biblissima", "collection_json_candidate", "https://iiif.biblissima.fr/collections/collection.json"),
    ("biblissima", "portal", "https://portail.biblissima.fr/"),
    # 6 Bodleian
    ("bodleian", "github_edr", "https://github.com/digital-scholarship-oxford/enabling-digital-research/"),
    ("bodleian", "github_medieval_mss_candidate", "https://github.com/bodleian/medieval-mss"),
    ("bodleian", "medieval_catalogue", "https://medieval.bodleian.ox.ac.uk/"),
    ("bodleian", "iiif_sample_candidate", "https://iiif.bodleian.ox.ac.uk/iiif/manifest/e32a277e-91e2-4a6d-8ba6-cc4bad230410.json"),
    # 7 e-codices
    ("ecodices", "home", "https://www.e-codices.ch/"),
    ("ecodices", "robots", "https://www.e-codices.unifr.ch/robots.txt"),
    ("ecodices", "oai_identify_candidate", "https://www.e-codices.unifr.ch/oai/oai.php?verb=Identify"),
    ("ecodices", "iiif_collection_candidate", "https://www.e-codices.unifr.ch/metadata/iiif/collection.json"),
    # 8 ONB
    ("onb", "api_home", "https://api.onb.ac.at/"),
    ("onb", "iiif_sample_candidate", "https://iiif.onb.ac.at/presentation/ONB/AL00180027/manifest/"),
    # 9 Vatican
    ("vatican", "home", "https://digi.vatlib.it/"),
    ("vatican", "robots", "https://digi.vatlib.it/robots.txt"),
    ("vatican", "iiif_sample_candidate", "https://digi.vatlib.it/iiif/MSS_Pal.lat.1370/manifest.json"),
    # 10 BNE
    ("bne", "datos_home", "https://datosabiertos.bne.es/"),
    ("bne", "datos_robots", "https://datosabiertos.bne.es/robots.txt"),
    ("bne", "bdh_home", "https://bdh.bne.es/"),
    # 11 Handschriftenportal
    ("hsp", "home", "https://handschriftenportal.de/"),
    ("hsp", "robots", "https://handschriftenportal.de/robots.txt"),
    ("hsp", "oai_candidate", "https://handschriftenportal.de/oai?verb=Identify"),
    ("hsp", "api_search_candidate", "https://handschriftenportal.de/api/search"),
    # 12 Manus (verified 2026-11-30)
    ("manus", "home", "https://manus.iccu.sbn.it/"),
]


def summarise(r):
    if r is None:
        return "", ""
    ct = r.headers.get("Content-Type", "")
    t = r.text[:3000] if "text" in ct or "json" in ct or "xml" in ct else ""
    title = re.search(r"<title[^>]*>(.*?)</title>", t, re.S | re.I)
    return ct, (re.sub(r"\s+", " ", title.group(1)).strip()[:120] if title else t[:120].replace("\n", " "))


def main():
    ck = os.path.join(CKPT, "probe.pkl")
    st = load_pickle(ck, {})
    for prov, label, url in PROBES:
        k = (prov, label)
        if k in st and st[k].get("status") == 200:
            continue
        r, tries, err = fetch(url, max_tries=3, timeout=60, context=label)
        meta = save_raw(prov, f"probe/{label}.body", r, url) if r is not None else {}
        ct, summ = summarise(r)
        st[k] = {"provider": prov, "label": label, "url": url, "status": getattr(r, "status_code", None),
                 "error": err, "content_type": ct, "bytes": meta.get("bytes"), "final_url": meta.get("final_url"),
                 "summary": summ}
        save_pickle(ck, st)
        log(f"probe {prov}/{label}: {st[k]['status']} {err or ''} {ct[:30]} {st[k]['bytes']}")
    with open(os.path.join(OUT, "endpoint_probe.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(next(iter(st.values())).keys()))
        w.writeheader()
        for k in [(p, l) for p, l, _ in PROBES]:
            w.writerow(st[k])


if __name__ == "__main__":
    main()
