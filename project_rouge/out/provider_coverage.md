# Provider coverage report (generated)

## Register coverage by provider

| provider           |   register_rows |   primary_rows |   cross_source_duplicate_rows |   date_parsed_pct |   date_min |   date_max |   in_1201_1500_overlap_pct |   strict_period_pct |   origin_text_pct |   region_known_pct |   illustration_meta_pct |   decorated_pct |   iiif_pct |   annotated_regions_pct | image_rights                                                                        | metadata_rights                                             | access_flags                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
|:-------------------|----------------:|---------------:|------------------------------:|------------------:|-----------:|-----------:|---------------------------:|--------------------:|------------------:|-------------------:|------------------------:|----------------:|-----------:|------------------------:|:------------------------------------------------------------------------------------|:------------------------------------------------------------|:--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| bodleian           |           14387 |          14387 |                             9 |              97.1 |       -400 |       2000 |                       72.2 |                22.7 |              73.3 |               72.1 |                    38.7 |            37.9 |       30.7 |                     0   | Bodleian: CC BY-NC 4.0 for most Digital Bodleian images (UNVERIFIED per item)       | Bodleian medieval-mss: CC BY 4.0 (repo licence; UNVERIFIED) | {"no_iiif": 9965, "iiif_digitised": 4422}                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| eggyk              |            1323 |           1162 |                           161 |              76.9 |        300 |       1985 |                       65.8 |                45.4 |              77.1 |               75.1 |                     0   |           100   |        0   |                     0   | unknown (links to holding libraries)                                                | EggyK community spreadsheet (terms unknown)                 | {"SELECTION-BIASED: zodiac-imagery search frame; candidate list only": 1323}                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| hsp                |           15509 |          15505 |                           151 |              99.8 |        301 |       2000 |                       65.2 |                48.2 |              78.9 |               64.6 |                     0   |           100   |       38.1 |                     0   | per holding library (see manifest)                                                  | HSP (CC BY-SA per portal terms; UNVERIFIED for API)         | {"no_iiif": 9591, "iiif_digitised": 5918}                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| kb_byvanck         |             402 |            402 |                            12 |             100   |        750 |       1601 |                       90.5 |                67.4 |             100   |               92.5 |                     0   |           100   |        0   |                   100   | Public Domain Mark (ByvanckB images, per KB)                                        | CC0 (per KB)                                                | {"QUARANTINED: services.kb.nl robots.txt Disallow / (harvest preceded audit)": 402}                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| mandragore         |            8091 |           8091 |                             0 |              87.6 |          1 |       2045 |                       42   |                30.1 |             100   |               93.3 |                   100   |           100   |       63.1 |                    63.1 | Gallica conditions d'utilisation (non-commercial reuse free; commercial on request) | Licence ouverte de l'État (Etalab)                          | {"images via mandragore.bnf.fr IIIF (gallica.bnf.fr behind Cloudflare challenge: not used)": 8091}                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| manus              |           18165 |          18156 |                            11 |              99.9 |         22 |       2212 |                       99.6 |                58.5 |               4.4 |                2.3 |                    59.7 |            59.6 |        0   |                     0   | per holding library (Internet Culturale / library viewers; mostly not IIIF)         | ICCU Manus Online (terms UNVERIFIED)                        | {"no_image_link": 13474, "image_links:https://img1.wsimg.com/blobby/go/62ddb4dd-dbf7-4b84-8619-519f3481eaea/downloads/Chiappini%20Reliquie%20letterarie%20capestranensi%20Pa.pdf?ver=1571393960795 https://img1.wsimg.com/blobby/go/62ddb4dd-dbf7-4b84-8619-519f3481eaea/downloads/Chiappini%2520Reliquie%2520letterarie%2520capestranensi%2520Pa.pdf%3Fver%3D1571393960795": 24, "image_links:chrome-extension://oemmndcbldboiebfnladdacbdfmadadm/http://media.xdams.org/dm_0/asbo/asboAnagrafe/VII_651%2520Frammenti%2520di%2520manoscritti.pdf": 15} |
| irht_initiale_bvmm |               0 |            nan |                           nan |             nan   |        nan |        nan |                      nan   |               nan   |             nan   |              nan   |                   nan   |           nan   |      nan   |                   nan   | nan                                                                                 | nan                                                         | EXCLUDED: bvmm/arca robots.txt Disallow for ClaudeBot; Arca API excluded to respect owner intent; Initiale has no API                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| onb                |               0 |            nan |                           nan |             nan   |        nan |        nan |                      nan   |               nan   |             nan   |              nan   |                   nan   |           nan   |      nan   |                   nan   | nan                                                                                 | nan                                                         | UNREACHABLE: every connection reset at egress tunnel (api/iiif/www/digital.onb.ac.at); cause UNVERIFIED                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| vatican            |               0 |            nan |                           nan |             nan   |        nan |        nan |                      nan   |               nan   |             nan   |              nan   |                   nan   |           nan   |      nan   |                   nan   | nan                                                                                 | nan                                                         | QUALIFIED ONLY: IIIF manifests reachable (robots allow); manifests carry shelfmark/date/language but no production place; no bulk metadata API identified; images 'Copyright BAV'                                                                                                                                                                                                                                                                                                                                                                       |
| bne                |               0 |            nan |                           nan |             nan   |        nan |        nan |                      nan   |               nan   |             nan   |              nan   |                   nan   |           nan   |      nan   |                   nan   | nan                                                                                 | nan                                                         | EXCLUDED: datosabiertos.bne.es robots Disallow /; bdh.bne.es returned 403                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| biblissima         |               0 |            nan |                           nan |             nan   |        nan |        nan |                      nan   |               nan   |             nan   |              nan   |                   nan   |           nan   |      nan   |                   nan   | nan                                                                                 | nan                                                         | QUALIFIED ONLY: HTML search UI (iiif.biblissima.fr/collections/search); no documented bulk/JSON API found; aggregator, so used only for dedup awareness                                                                                                                                                                                                                                                                                                                                                                                                 |
| e-codices          |               0 |            nan |                           nan |             nan   |        nan |        nan |                      nan   |               nan   |             nan   |              nan   |                   nan   |           nan   |      nan   |                   nan   | nan                                                                                 | nan                                                         | BLOCKED DURING SESSION: probes OK (OAI Identify, IIIF collection of 100 sub-collections) then empty replies host-wide incl. robots.txt                                                                                                                                                                                                                                                                                                                                                                                                                  |
| gallica            |               0 |            nan |                           nan |             nan   |        nan |        nan |                      nan   |               nan   |             nan   |              nan   |                   nan   |           nan   |      nan   |                   nan   | nan                                                                                 | nan                                                         | Cloudflare challenge (HTTP 403); not circumvented; Mandragore images taken from mandragore.bnf.fr IIIF instead                                                                                                                                                                                                                                                                                                                                                                                                                                          |

## Pagination / completeness checks

```
{
 "hsp_illuminated": {
  "numFound": 15509,
  "pages": 156,
  "rows": 15509,
  "unique": 15509
 },
 "hsp_illuminated_iiif": {
  "numFound": 5918,
  "pages": 60,
  "rows": 5918,
  "unique": 5918
 },
 "hsp_digitizeds_all": {
  "numFound": 39218,
  "pages": 393,
  "rows": 39218,
  "unique": 39218
 },
 "oai_kb_byvanck_BYVANCK_dcx": {
  "pages": 14,
  "ids": 685,
  "unique": 685,
  "deleted": 283,
  "complete": true
 },
 "oai_kb_byvanck_ByvanckB_dcx": {
  "pages": 433,
  "ids": 21637,
  "unique": 21637,
  "deleted": 10699,
  "complete": true
 },
 "files_bnf_mandragore": {
  "files": 4,
  "ok": 4
 },
 "files_bnf_segmented": {
  "files": 41,
  "ok": 41
 },
 "manus_1201_1500_main": {
  "reported_total": 18075,
  "pages_ok": 362,
  "n_pages": 362,
  "unique": 18075,
  "failed_pages": []
 },
 "manus_1201_1500_deco": {
  "reported_total": 10773,
  "pages_ok": 216,
  "n_pages": 216,
  "unique": 10773,
  "failed_pages": []
 },
 "manus_1201_1500_le1450": {
  "reported_total": 20347,
  "pages_ok": 407,
  "n_pages": 407,
  "unique": 20347,
  "failed_pages": []
 }
}
```

## Failed requests by provider/step

{
 "kb_byvanck": 2,
 "pilot": 55
}

## Pilot cells

| region   | period    |   frame_size |   manuscripts_ok |   attempts |   skipped |   images |   img_ok_res |   img_marginal |   img_insufficient | skip_reasons                                                                            |
|:---------|:----------|-------------:|-----------------:|-----------:|----------:|---------:|-------------:|---------------:|-------------------:|:----------------------------------------------------------------------------------------|
| GER      | 1201-1300 |          156 |               10 |         10 |         0 |       30 |           30 |              0 |                  0 | []                                                                                      |
| GER      | 1301-1400 |          217 |               10 |         13 |         3 |       30 |           30 |              0 |                  0 | [["not_image", 3], ["robots_disallow", 1], ["no_eligible_page_in_metadata", 1]]         |
| GER      | 1401-1450 |          154 |               10 |         11 |         1 |       24 |           24 |              0 |                  0 | [["ConnectionError", 1]]                                                                |
| GER      | 1451-1500 |          320 |               10 |         12 |         2 |       28 |           28 |              0 |                  0 | [["no_eligible_page_in_metadata", 1], ["ProxyError", 1]]                                |
| FRA      | 1201-1300 |          325 |               10 |         12 |         2 |       24 |           21 |              0 |                  3 | [["robots_disallow", 2]]                                                                |
| FRA      | 1301-1400 |          279 |               10 |         13 |         3 |       26 |           26 |              0 |                  0 | [["not_image", 3], ["manifest_not_json", 1], ["no_eligible_page_in_metadata", 1]]       |
| FRA      | 1401-1450 |          166 |               10 |         10 |         0 |       27 |           27 |              0 |                  0 | []                                                                                      |
| FRA      | 1451-1500 |          282 |               10 |         12 |         2 |       26 |           26 |              0 |                  0 | [["no_eligible_page_in_metadata", 1], ["robots_disallow", 1]]                           |
| LOW      | 1201-1300 |           18 |               10 |         10 |         0 |       24 |           24 |              0 |                  0 | []                                                                                      |
| LOW      | 1301-1400 |           45 |               10 |         11 |         1 |       28 |           28 |              0 |                  0 | [["not_image", 3]]                                                                      |
| LOW      | 1401-1450 |           22 |               10 |         14 |         4 |       28 |           28 |              0 |                  0 | [["not_image", 3], ["no_eligible_page_in_metadata", 2], ["ProxyError", 1]]              |
| LOW      | 1451-1500 |           79 |               10 |         10 |         0 |       27 |           27 |              0 |                  0 | []                                                                                      |
| ITA      | 1201-1300 |          146 |               10 |         16 |         6 |       27 |           27 |              0 |                  0 | [["manifest_not_json", 3], ["not_image", 3], ["no_eligible_page_in_metadata", 2]]       |
| ITA      | 1301-1400 |          188 |               10 |         13 |         3 |       20 |           19 |              1 |                  0 | [["not_image", 3], ["manifest_not_json", 2]]                                            |
| ITA      | 1401-1450 |           96 |               10 |         12 |         2 |       18 |           18 |              0 |                  0 | [["ConnectionError", 2]]                                                                |
| ITA      | 1451-1500 |          214 |               10 |         11 |         1 |       25 |           25 |              0 |                  0 | [["no_eligible_page_in_metadata", 1]]                                                   |
| IBE      | 1201-1300 |           21 |               10 |         14 |         4 |       22 |           22 |              0 |                  0 | [["no_eligible_page_in_metadata", 4]]                                                   |
| IBE      | 1301-1400 |           30 |               10 |         13 |         3 |       19 |           19 |              0 |                  0 | [["no_eligible_page_in_metadata", 3]]                                                   |
| IBE      | 1401-1450 |           11 |               10 |         11 |         1 |       17 |           17 |              0 |                  0 | [["no_eligible_page_in_metadata", 1]]                                                   |
| IBE      | 1451-1500 |           22 |               10 |         14 |         4 |       22 |           22 |              0 |                  0 | [["no_eligible_page_in_metadata", 4]]                                                   |
| BRI      | 1201-1300 |           97 |               10 |         15 |         5 |       24 |           21 |              3 |                  0 | [["manifest_not_json", 3], ["robots_disallow", 1], ["no_eligible_page_in_metadata", 1]] |
| BRI      | 1301-1400 |          119 |               10 |         16 |         6 |       23 |           23 |              0 |                  0 | [["manifest_not_json", 3], ["no_eligible_page_in_metadata", 2], ["robots_disallow", 1]] |
| BRI      | 1401-1450 |           54 |               10 |         11 |         1 |       19 |           18 |              0 |                  1 | [["no_eligible_page_in_metadata", 1]]                                                   |
| BRI      | 1451-1500 |           33 |               10 |         11 |         1 |       21 |           21 |              0 |                  0 | [["no_eligible_page_in_metadata", 1]]                                                   |