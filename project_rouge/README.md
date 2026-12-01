# PROJECT ROUGE: European manuscript image harvest, 1201–1500 (acquisition pilot)

Purpose: build a reproducible, geographically balanced image corpus for a later, independently audited test
of the hypothesis that discrete red cheek pigmentation was widespread in 13th-century European illustration
and persisted disproportionately in German-speaking traditions in 1301–1500.
**This phase stops after the acquisition pilot and coverage audit. No pigmentation coding, no classifier,
no geographical conclusion.** See `RESULTS_RUNNING.md` (pre-registration, access decisions, retractions).

## Layout
```
RESULTS_RUNNING.md          ledger: inventory, pre-registration, access decisions, pilot protocol, results
README.md                   this file
SHA256_MANIFEST.txt         hash of every file
scripts/
  rcommon.py                per-host rate-limited HTTP, backoff, atomic writes, pickle checkpoints
  normalize.py              date parser (fr/de/en/numeric) + region mapper + localisation confidence (self-tests)
  a01_probe_endpoints.py    Phase A endpoint probe (raw responses saved)
  a02_download_files.py     resumable bulk file downloader (BnF dumps, segmented sample)
  a03_oai_harvest.py        generic OAI-PMH harvester (KB Byvanck; quarantined, see ledger)
  a04_hsp_harvest.py        Handschriftenportal API harvest (decorated; IIIF; digitisation index)
  a05_robots_audit.py       robots.txt audit for every host
  manus/                    verified Manus Online scripts, re-used for 1201–1500 (hard-links earlier files)
  b01_build_register.py     unified register (Parquet + CSV), all original fields preserved
  b02_hsp_digimap.py        HSP manuscript -> IIIF manifest map
  c01_pilot_acquire.py      stratified IIIF image pilot with provenance
  c02_blind_contact_sheets.py  blinded HTML contact sheets (+ separate key)
  d01_coverage_report.py    provider coverage / failure / pilot-cell report
  d02_package.py            SHA256 manifest (+ optional zip)
raw/<provider>/             original responses, dumps, robots files, schemas/docs (.meta.json sidecars)
checkpoints/*.pkl           atomic recovery checkpoints (re-run any script to resume)
register/unified_register.{parquet,csv}
out/                        endpoint probe, robots audit, provider coverage, failures, pilot cell report
pilot/images/<REGION>/<PERIOD>/<register_id>/   images + manifests/annotation lists
pilot/provenance.jsonl      one line per image: manifest, canvas, region, size, sha256, rights, request URL
pilot/sampling_frame_counts.csv
pilot/blinding/contact_sheet_NN.html + images/<CODE>.jpg (blind copies)
pilot/blinding/KEY_DO_NOT_SHARE.json            code -> provenance (keep away from coders)
logs/execution.log, logs/failed_requests.jsonl
```

## Register fields
`register_id, source, source_record_id, production_unit_id, decoration_campaign_id, holding_institution,
holding_settlement, shelfmark, dedup_key, date_text, earliest, latest, date_rule, date_parse_ok, period_strict,
periods_overlap, origin_text, region, region_rule, localisation_confidence, substrate, illustration_technique,
genre, artist_attribution, decorated, iiif_manifest, iiif_canvas_ids, annotated_regions_available,
image_rights, metadata_rights, retrieval_status, access_flags, original_fields (JSON), dup_group, is_primary`.
Region = production origin only (never repository). Unparseable dates and places stay NULL/UNKNOWN.

## Reproduce (order)
```
python -I scripts/a01_probe_endpoints.py && python -I scripts/a05_robots_audit.py
python -I scripts/a02_download_files.py bnf_mandragore docs/bnf_mandragore_links.txt
python -I scripts/a02_download_files.py bnf_segmented docs/bnf_segmented_links.txt
python -I scripts/a04_hsp_harvest.py
bash scripts/manus/run_manus_1201_1500.sh
python -I scripts/b02_hsp_digimap.py && python -I scripts/b01_build_register.py
python -I scripts/c01_pilot_acquire.py && python -I scripts/c02_blind_contact_sheets.py
python -I scripts/d01_coverage_report.py && python -I scripts/d02_package.py
```
Requires: requests, pandas, pyarrow, openpyxl, Pillow, tabulate. BnF ListeEntites sheets are cached as
`checkpoints/mdg_*.pkl` by the one-off loader recorded in the ledger.
