"""Phase D: provider-specific coverage, completeness and failure report.

Outputs: out/provider_coverage.csv, out/provider_coverage.md, out/failures_by_provider.csv,
         out/pilot_cell_report.csv
Numbers are computed from checkpoints/register; providers not harvested are listed with the reason.
"""
import json
import os
import sys
from collections import Counter

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcommon import CKPT, LOGS, OUT, load_pickle, log

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NOT_HARVESTED = {
    "irht_initiale": "Initiale site DOWN during session ('Service temporairement indisponible'); BVMM/Arca robots overridden by user; Arca API harvested (see arca row)",
    "onb": "UNREACHABLE: every connection reset at egress tunnel (api/iiif/www/digital.onb.ac.at); cause UNVERIFIED",
    "vatican": "QUALIFIED ONLY: IIIF manifests reachable (robots allow); manifests carry shelfmark/date/language but no production place; no bulk metadata API identified; images 'Copyright BAV'",
    "bne": "BLOCKED: CKAN API reachable (robots overridden) but all download/digital hosts (www.bne.es, bdh-rd, bnedigital, bdh, datos) return Cloudflare 403 challenges; not circumvented. Dataset URLs in docs/bne_links.txt",
    "biblissima": "QUALIFIED ONLY: HTML search UI (iiif.biblissima.fr/collections/search); no documented bulk/JSON API found; aggregator, so used only for dedup awareness",
    "e-codices": "BLOCKED DURING SESSION: probes OK then empty replies host-wide (rechecked round 2); not circumvented",
    "gallica": "Cloudflare challenge (HTTP 403); not circumvented; Mandragore images taken from mandragore.bnf.fr IIIF instead",
}


def lists_stats():
    out = {}
    for name in ("hsp_illuminated", "hsp_illuminated_iiif", "hsp_digitizeds_all"):
        st = load_pickle(os.path.join(CKPT, f"{name}.pkl"))
        if st:
            out[name] = {"numFound": st.get("numFound"), "pages": len(st["pages"]), "rows": st.get("rows"),
                         "unique": st.get("unique")}
    for name in ("oai_kb_byvanck_BYVANCK_dcx", "oai_kb_byvanck_ByvanckB_dcx"):
        st = load_pickle(os.path.join(CKPT, f"{name}.pkl"))
        if st:
            out[name] = {"pages": st["pages"], "ids": len(st["ids"]), "unique": len(set(st["ids"])),
                         "deleted": st["deleted"], "complete": st["done"]}
    for name in ("files_bnf_mandragore", "files_bnf_segmented"):
        st = load_pickle(os.path.join(CKPT, f"{name}.pkl"))
        if st:
            out[name] = {"files": len(st), "ok": sum(v.get("status") == "ok" for v in st.values())}
    mp = os.path.join(ROOT, "raw", "manus_1201_1500", "data", "checkpoints")
    for q in ("main", "deco", "le1450"):
        st = load_pickle(os.path.join(mp, f"lists_{q}.pkl"))
        if st:
            out[f"manus_1201_1500_{q}"] = {"reported_total": st.get("total"), "pages_ok": len(st["pages"]),
                                           "n_pages": st.get("n_pages"), "unique": st.get("unique_ids"),
                                           "failed_pages": st.get("failed")}
    return out


def main():
    df = pd.read_parquet(os.path.join(ROOT, "register", "local_only", "unified_register_with_eggyk.parquet"))
    rows = []
    for src, g in df.groupby("source"):
        e = g["earliest"].dropna()
        rows.append({
            "provider": src, "register_rows": len(g), "primary_rows": int(g.is_primary.sum()),
            "cross_source_duplicate_rows": int(g.dup_group.notna().sum()),
            "date_parsed_pct": round(100 * g.date_parse_ok.fillna(False).mean(), 1),
            "date_min": int(e.min()) if len(e) else None, "date_max": int(g["latest"].dropna().max()) if len(e) else None,
            "in_1201_1500_overlap_pct": round(100 * (g.periods_overlap.fillna("") != "").mean(), 1),
            "strict_period_pct": round(100 * g.period_strict.notna().mean(), 1),
            "origin_text_pct": round(100 * g.origin_text.notna().mean(), 1),
            "region_known_pct": round(100 * (~g.region.isin(["UNKNOWN"])).mean(), 1),
            "region_counts": json.dumps(g.region.value_counts().to_dict()),
            "loc_conf_counts": json.dumps(g.localisation_confidence.value_counts().to_dict()),
            "illustration_meta_pct": round(100 * g.illustration_technique.notna().mean(), 1),
            "decorated_pct": round(100 * g.decorated.fillna(False).mean(), 1),
            "iiif_pct": round(100 * g.iiif_manifest.fillna("").str.startswith("http").mean(), 1),
            "annotated_regions_pct": round(100 * g.annotated_regions_available.fillna(False).mean(), 1),
            "image_rights": g.image_rights.dropna().iloc[0] if g.image_rights.notna().any() else None,
            "metadata_rights": g.metadata_rights.dropna().iloc[0] if g.metadata_rights.notna().any() else None,
            "access_flags": json.dumps(g.access_flags.value_counts().head(3).to_dict(), ensure_ascii=False),
        })
    for k, v in NOT_HARVESTED.items():
        rows.append({"provider": k, "register_rows": 0, "access_flags": v})
    cov = pd.DataFrame(rows)
    cov.to_csv(os.path.join(OUT, "provider_coverage.csv"), index=False)
    ls = lists_stats()
    fails = []
    fp = os.path.join(LOGS, "failed_requests.jsonl")
    if os.path.exists(fp):
        fails = [json.loads(l) for l in open(fp)]
    fc = Counter((f.get("provider") or f.get("step") or "?") for f in fails)
    pd.DataFrame([{"provider_or_step": k, "failures": v} for k, v in fc.items()]).to_csv(
        os.path.join(OUT, "failures_by_provider.csv"), index=False)
    st = load_pickle(os.path.join(CKPT, "pilot.pkl"), {"cells": {}})
    prov = [json.loads(l) for l in open(os.path.join(ROOT, "pilot", "provenance.jsonl"))] if os.path.exists(
        os.path.join(ROOT, "pilot", "provenance.jsonl")) else []
    seen, dd = set(), []
    for p in prov:
        k = (p["register_id"], p["sha256"])
        if k not in seen:
            seen.add(k)
            dd.append(p)
    prov = dd  # de-duplicated (a restart can re-log an interrupted manuscript)
    imgs = Counter()
    rescls = Counter()
    for p in prov:
        parts = p["file"].split(os.sep)
        imgs[(parts[2], parts[3])] += 1
        rescls[(parts[2], parts[3], p["resolution_class"])] += 1
    pc = []
    for cell, c in st["cells"].items():
        reg, per = cell.split("|")
        pc.append({"region": reg, "period": per, "frame_size": c.get("frame_size"), "manuscripts_ok": len(c["success"]),
                   "attempts": len(c["attempts"]), "skipped": len(c["skips"]), "images": imgs[(reg, per)],
                   "img_ok_res": rescls[(reg, per, "ok")], "img_marginal": rescls[(reg, per, "marginal")],
                   "img_insufficient": rescls[(reg, per, "insufficient")],
                   "skip_reasons": json.dumps(Counter(n.split(":")[1] if ":" in n else n for _, ns in c["skips"] for n in (ns or ["no_eligible_page_in_metadata"])).most_common(4))})
    pcd = pd.DataFrame(pc)
    pcd.to_csv(os.path.join(OUT, "pilot_cell_report.csv"), index=False)
    md = ["# Provider coverage report (generated)", "", "## Register coverage by provider", "",
          cov.drop(columns=["region_counts", "loc_conf_counts"]).to_markdown(index=False), "",
          "## Pagination / completeness checks", "", "```", json.dumps(ls, indent=1), "```", "",
          "## Failed requests by provider/step", "", json.dumps(dict(fc), indent=1), "",
          "## Pilot cells", "", pcd.to_markdown(index=False) if len(pcd) else "(pilot not run)"]
    open(os.path.join(OUT, "provider_coverage.md"), "w").write("\n".join(md))
    log(f"coverage report: {len(cov)} providers; pilot cells {len(pcd)}; failures {sum(fc.values())}")


if __name__ == "__main__":
    main()
