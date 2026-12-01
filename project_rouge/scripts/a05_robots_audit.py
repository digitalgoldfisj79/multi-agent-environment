"""Phase A: robots.txt / automated-access audit for every host the acquisition plan touches.

Policy applied (conservative): a path is NOT harvested if robots.txt disallows it for
'*', for 'ClaudeBot'/'Claude-User'/'anthropic-ai', or for our own UA token. Raw robots files saved.
Output: out/robots_audit.csv
"""
import csv
import os
import sys
import urllib.robotparser as rp

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcommon import OUT, UA, fetch, log, save_raw

# host -> sample paths that the plan would request
HOSTS = {
    "api.bnf.fr": ["/fr/dumps-mandragore"],
    "transfert.bnf.fr": ["/link/x"],
    "mandragore.bnf.fr": ["/iiif/ark:/12148/btv1b10523282n/f15/info.json", "/ark:/12148/x/manifest.json"],
    "gallica.bnf.fr": ["/iiif/ark:/12148/x/manifest.json"],
    "initiale.irht.cnrs.fr": ["/en/"],
    "bvmm.irht.cnrs.fr": ["/iiif/1/manifest"],
    "arca.irht.cnrs.fr": ["/iiif/11960/manifest"],
    "api.irht.cnrs.fr": ["/"],
    "services.kb.nl": ["/mdo/oai"],
    "manuscripts.kb.nl": ["/show/images/x"],
    "iiif.biblissima.fr": ["/collections/search"],
    "medieval.bodleian.ox.ac.uk": ["/catalog/x"],
    "iiif.bodleian.ox.ac.uk": ["/iiif/manifest/x.json", "/iiif/image/x/full/600,/0/default.jpg"],
    "www.e-codices.unifr.ch": ["/metadata/iiif/collection.json", "/loris/x/full/600,/0/default.jpg"],
    "api.onb.ac.at": ["/"],
    "digi.vatlib.it": ["/iiif/MSS_Pal.lat.1370/manifest.json", "/iiifimage/MSS_x/full/600,/0/default.jpg"],
    "datosabiertos.bne.es": ["/"],
    "bdh-rd.bne.es": ["/"],
    "handschriftenportal.de": ["/api/kods/search", "/api/digitizeds/search"],
    "manus.iccu.sbn.it": ["/o/manus-api/titles-search-post"],
    "mol.iccu.sbn.it": ["/rest/schedacatalografica/xmltei/1"],
    "docs.google.com": ["/spreadsheets/d/x/export"],
}
AGENTS = ["*", "ClaudeBot", "Claude-User", "anthropic-ai", UA.split("/")[0]]


def main():
    rows = []
    for host, paths in HOSTS.items():
        url = f"https://{host}/robots.txt"
        r, _, err = fetch(url, max_tries=2, timeout=40)
        status = getattr(r, "status_code", None)
        txt = r.text if (r is not None and status == 200 and "html" not in r.headers.get("Content-Type", "")) else ""
        if r is not None:
            save_raw("robots", f"{host}.robots.txt", r, url)
        p = rp.RobotFileParser()
        p.parse(txt.splitlines())
        for path in paths:
            verdict = {a: (p.can_fetch(a, path) if txt else None) for a in AGENTS}
            blocked = [a for a, v in verdict.items() if v is False]
            rows.append({"host": host, "path": path, "robots_status": status, "robots_error": err,
                         "has_robots": bool(txt), "blocked_for": ";".join(blocked),
                         "decision": ("EXCLUDE (robots disallow)" if blocked else
                                      ("allowed" if txt else "no robots.txt (treated as allowed, conservative rate)"))})
            log(f"robots {host}{path}: {rows[-1]['decision']} {rows[-1]['blocked_for']}")
    with open(os.path.join(OUT, "robots_audit.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
