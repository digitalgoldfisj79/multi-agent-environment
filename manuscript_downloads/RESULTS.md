# Manuscript facsimile downloads — running results file

## RETRACTED / CORRECTED STATEMENTS
- Request listed **Erfurt CA 8° 89** as "Digital facsimile not located". CORRECTED (2026-12-05): UB Erfurt's own list
  `umfang_digitalisierung.pdf` (Stand 15.01.2026, line "951 Dep. Erf., CA 8° 89") links it to
  https://dhb.thulb.uni-jena.de/receive/ufb_cbu_00023344 . The facsimile exists; it was NOT downloaded (see below).
- Request listed **Florence Magl. XI.121** as "Public manifest not located". CORRECTED: BNCF uploaded a full scan to
  Internet Archive on 2025-02-07, item `magl.-xi.-121` (uploaded by BNCF, collection BNCF,
  licence CC BY-NC-SA 4.0). Downloaded.

## Status table (final, 2026-12-05)

UPDATE 2026-12-05: user reports Erfurt CA 8° 89 downloaded via Codex from the manifest JSON (not verified by Claude: no file seen).
Tübingen re-tested 2026-12-05: opendigi still unreachable from container (www.ub.uni-tuebingen.de reachable, HTTP 200).

Delivery: private Hugging Face bucket https://huggingface.co/buckets/Digitalgoldfish79/astro-mss-facsimiles
(listing verified with hf_fs after upload). Vatican and Florence zips also exist in the session container (ephemeral).

| MS | Source used | Content | Status | Bucket file (bytes) | SHA-256 (bucket copy) |
|---|---|---|---|---|---|
| Vatican, BAV, Pal.lat.1446 | IIIF v2 https://digi.vatlib.it/iiif/MSS_Pal.lat.1446/manifest.json, size `full` | 278/278 JPEG, 0 failed, 0 truncated | DONE | Vatican_BAV_Pal_lat_1446.zip (441,535,940) | 8e55050108d5f83250e751a2555b2da9faebaf62fe1aedd91019d0ca6b740b96 |
| Vienna, ÖNB, Cod. 5327 | IIIF v3 https://api.onb.ac.at/iiif/presentation/v3/manifest/10027927, size `max` | 398/398 JPEG, 0 failed, 0 truncated | DONE | Vienna_ONB_Cod5327.zip (174,439,663) | c4586d0611375fd5726d7c4c3413ce7f4fac3f3c19c83e51442adbdf57ae1e8a |
| Vienna, ÖNB, Cod. 5442 (parallel witness) | IIIF v3 https://api.onb.ac.at/iiif/presentation/v3/manifest/100273CE, size `max` | 514/514 JPEG, 0 failed, 0 truncated | DONE | Vienna_ONB_Cod5442.zip (723,476,623) | 25aaea6fa84216cd47572728eb4d3f16813b67d42ac9b202d580ed7ae98f1c1f |
| Florence, BNCF, Magl. XI.121 | Internet Archive `magl.-xi.-121`, original PDF (MD5 2640b1e9f9cd6de1936593950a556727 = IA's published MD5) | PDF; ~633 page objects (regex count, approximate); IA JP2 zip has 634 entries | DONE | Florence_BNCF_Magl_XI_121.zip (769,058,769; PDF + IA metadata + page numbers) | 31e2cd6a10b36b1c337380449a78c823b2f6f982fa5b8f229b66c0abef2e0ab6 |
| Tübingen, UB, Md 2 | opendigi.ub.uni-tuebingen.de | manifest only (656 canvases, Wayback snapshot 2026-06-08) | FAILED: host unreachable from container (reset) and from HF sandbox (TCP timeout); Wayback holds only 9 images at 800 px | Tuebingen_Md2_PARTIAL/ | — |
| Erfurt, UB, Dep. Erf. CA 8° 89 | DHB ufb_cbu_00023344 / manifest https://dhb.thulb.uni-jena.de/api/iiif/presentation/v2/ufb_derivate_00016593/manifest (user-supplied copy saved; 252 canvases; image files named CA-8-00089_0001…0252.tif, which ties the derivate to CA 8° 89) | 252 canvases | NOT DOWNLOADED BY CLAUDE: manifest AND image URLs all 302 → /rep-pow-challenge from container and HF sandbox. Handed over `scripts/erfurt_browser_download.js` for the user to run in their own browser session (tested in Node with mocked fetch: valid zip, 252 entries, failures retried+logged) | — | — |
| Prague, NK ČR, XI C 2 | manuscripta.cz NK_XI_C_2 | — | NO DIGITISATION FOUND (manuscripta.cz: no digital copy; Europeana API: no NK ČR hit) | — | — |
| Cambridge, Trinity College, O.2.40 (James 1144; added on request, user-supplied manifest) | IIIF v2 https://mss-cat.trin.cam.ac.uk/Manuscript/O.2.40/manifest.json, size `full`; image server on port 8183 (unreachable from container, fetched in HF sandbox). Licence CC BY-NC 4.0 | 185/185 JPEG, 0 failed, 0 truncated (1516.3 MB images) | DONE | Cambridge_Trinity_O.2.40.zip (1,516,544,452) | d6af0e391ddcb1c446b1308862470fc9dbcb040c13d3268da47f3569367017dc |

User-supplied manifest (sha256 75a31327…) vs live manifest (sha256 6090f98f…): identical image-service list
(sha256 of the 185 joined service IDs = e956aa8a… for both); the only difference is `?utm_source=chatgpt.com`
appended to the user copy's own @id (154,404 vs 154,381 bytes). 9 of 185 service IDs contain literal spaces; the
downloader now percent-encodes them.

Local container copy of Florence zip (also contains IA's derived JP2 zip): 1,052,033,150 bytes.
ONB image size: ONB info.json lists 1358×1887 as the largest size for Cod. 5327 p.1 — this is ONB's public maximum, not a choice made here.

## P(survives 60d) — factual claims only
- "Facsimiles above are complete per their manifests" (counts checked vs. manifest canvases): P = 95%.
- "Erfurt CA 8° 89 is digitised at DHB ufb_cbu_00023344" (from UB Erfurt PDF, not opened in a viewer): P = 85%.
- "Prague XI C 2 has no public digitisation": P = 60% (only 2 sources checked; Manuscriptorium UI not searchable from here).
- "Tübingen Md 2 unreachable" is a statement about this session's network paths, not about the site: P(site is up for EU users) is high.

## Identity checks (shelfmark confirmed from the manifest metadata itself)
- ONB 10027927: "Shelfmark number: Cod. 5327 HAN MAG", IDNR AC13959859, 187 Bll., Schwaben, 1400, Fugger provenance.
- ONB 100273CE: "Shelfmark number: Cod. 5442 HAN MAG", IDNR AC13958575, 252 Bll., Östliches Mitteldeutschland, 1441, Schöner provenance.
- BAV manifest label "Pal.lat.1446", date 1360-1475.
- IA item description: "Scrittura d'Astronomia, Astrologia, Geometria e Sfera ... (Firenze, BNCF, Magliabechiano XI.121)".

## Method notes
- `scripts/iiif_dl.py`: resumable (atomic .part → rename, skips existing files), logs every canvas to download_log.json.
- `scripts/run_all.py`: driver used in the HF sandbox; each MS zipped atomically (ZIP_STORED; JPEGs are not recompressed).
- ONB and Tübingen hosts reset connections from this container (egress tunnel closed); ONB served normally from an HF sandbox.
- To fetch Tübingen Md 2 yourself (from a machine that can reach opendigi): 
  `python3 scripts/iiif_dl.py <manifest.json> Md2_images --size full` using the manifest URL
  https://opendigi.ub.uni-tuebingen.de/opendigi/Md2/manifest (or the Wayback copy in the bucket).
- Erfurt CA 8° 89: open https://dhb.thulb.uni-jena.de/receive/ufb_cbu_00023344 in a normal browser (passes the
  challenge), then use the viewer's PDF/download option.
