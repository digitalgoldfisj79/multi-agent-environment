# MANUS_ONLINE_1400_1450_COMPLETE

Harvest of the Manus Online (ICCU) manuscript catalogue for manuscripts dated 1400–1450
(including date ranges that overlap the window), with full descriptions, a decoration
subset, and a multilingual search for facial-pigmentation terminology (red dabs on
cheeks, coloured lips). Executed 2026-11-30.

See `RESULTS_RUNNING.md` for results, pre-registration, coverage and caveats, and
`API_SPECIFICATION.md` for the reverse-engineered API.

## Getting the data (Git LFS)
`MANUS_ONLINE_1400_1450_COMPLETE.zip` (228.5 MB) and everything under `data/raw/` (27,521 files, 1.4 GB)
are stored with Git LFS. Install git-lfs before cloning, or run `git lfs pull` after cloning.
Use `git lfs pull --include="manus_harvest/MANUS_ONLINE_1400_1450_COMPLETE.zip"` to fetch only the zip.
Pickle checkpoints and the large derived outputs (`corpus_complete.json`, `corpus_decorated.json`,
`pigmentation_matches.csv`, `pigmentation_pigment_only_T4.csv`) are not in git. They are inside the zip.

## Layout
```
API_SPECIFICATION.md            recovered endpoints, payloads, date semantics
RESULTS_RUNNING.md              pre-registration, results log, retractions, calibration
scripts/                        complete retrieval + analysis pipeline (run in order)
  common.py                     HTTP retry/backoff, atomic writes, pickle checkpoints
  01_harvest_lists.py           all result pages: main / deco / le1450
  01b_server_keyword_queries.py server full-text (any_t) cross-check, dated + whole catalogue
  02_select_targets.py          target ids; 'envelope' mode adds overlapping-range records
  03_harvest_details.py         JSON detail + TEI XML per record (--tei-only for screening)
  04_extract.py                 flattened corpus, decoration subset, missing-field table
  05_search_pigmentation.py     IT/FR/DE/EN regex + ±12-token proximity search
  05b_classify_hits.py          rule-based pre-classification of T1/T3 hits
  05c_visual_inspection_frame.py figurative/pen-drawing records with image links
  06_coverage_and_package.py    re-sweep, coverage stats, SHA256 manifest, zip
  07_positive_controls.py       positive control on out-of-window records
  08_manual_verdicts.py         reading verdicts for every T1/T3 hit (Claude, not human-verified)
  run_finalize_chain.sh
data/raw/lists/<query>/page_NNNN.json   raw search responses (every page)
data/raw/detail_json/<bid>.json         raw full-record JSON (manus-api/title)
data/raw/tei/<bid>.xml                  raw TEI P5 (mol.iccu.sbn.it xmltei)
data/raw/server_keyword/                raw server keyword-search responses
data/raw/positive_controls/             raw control records
data/checkpoints/*.pkl                  atomic recovery checkpoints (resume = re-run)
data/logs/execution.log                 timestamped execution log
data/logs/failed_requests.jsonl         every unsuccessful request (absent = none)
data/out/corpus_complete.json           all records (flattened + all JSON fields + TEI text)
data/out/corpus_decorated.json          decoration subset
data/out/pigmentation_matches.csv       T1–T3 matches with context + complete description
data/out/pigmentation_pigment_only_T4.csv
data/out/pigmentation_record_summary.csv
data/out/pigmentation_term_counts.csv
data/out/pigmentation_hits_classified.csv   T1/T3 hits per record, category + reading verdict
data/out/server_keyword_crosscheck.csv
data/out/positive_controls.csv
data/out/visual_inspection_frame.csv
data/out/coverage_statistics.json, resweep.json, missing_fields.csv
SHA256_MANIFEST.txt
```

## Reproduce
```
pip install requests
python -I scripts/01_harvest_lists.py
python -I scripts/01b_server_keyword_queries.py
python -I scripts/02_select_targets.py initial
python -I scripts/03_harvest_details.py --tei-only --targets data/out/screen_ids.json --ckpt screen_tei.pkl
python -I scripts/02_select_targets.py envelope
python -I scripts/03_harvest_details.py
python -I scripts/04_extract.py && python -I scripts/05_search_pigmentation.py
python -I scripts/05b_classify_hits.py && python -I scripts/05c_visual_inspection_frame.py
python -I scripts/07_positive_controls.py
python -I scripts/08_manual_verdicts.py
python -I scripts/06_coverage_and_package.py --resweep --coverage --package
```
Every step is resumable from its pickle checkpoint.

## Interpretation limits
- Catalogue silence ≠ visual absence. Manus decoration fields are structured around initials,
  friezes, gold/blue and drawings; faces are rarely described.
- Search tiers are lexical. T1 (face term near a colour term) needs manual reading; T4
  (pigment words alone, e.g. minio, cinabro) is not evidence for facial pigmentation.
