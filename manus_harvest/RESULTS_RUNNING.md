# Manus Online 1400–1450 harvest: running results file

## RETRACTED FINDINGS
(none yet)

## Calibration tracker
| Finding | Session date | P(survives 60d) | Status |
|---|---|---|---|
| No Manus 1400–1450 description records red cheek dabs | 2026-11-30 | 85% | provisional (quarantine: needs re-derivation in a later session) |
| 839922 catalogued with red-inked mouths in pen drawing | 2026-11-30 | 70% | provisional; needs image |
| Server-returned set fully retrieved (9,980) | 2026-11-30 | 95% | provisional |
| Overlap set complete (608) | 2026-11-30 | 75% | provisional |

---

## 2026-11-30: PRE-REGISTRATION (written before running the keyword search)

**Question:** does the Manus Online catalogue text for c. 1400–1450 manuscripts *describe*
discrete red pigment dabs on cheeks and/or separately coloured lips on faces in pen
drawings?

**What the search can and cannot show:**
- A match counts only if the catalogue text puts a cheek or lip term (guance/gote/pomelli/zigomi/labbra; FR joues/lèvres; DE Wangen/Lippen; EN cheeks/lips) within a proximity window (±12 tokens) of a red, colour or pigment term. A pigment term alone (minio, cinabro, rosso) is NOT a match for the target feature; it is logged in a separate "pigment-only" tier.
- **CONFIRM (catalogue-level):** ≥1 record whose description explicitly puts red on the cheeks or lips of figures. This means the convention is *catalogued* for that record. It does not give a prevalence.
- **FALSIFY (catalogue-level):** 0 proximity matches in the full corpus. This falsifies only the claim that *Manus catalogue text records the feature*. It does NOT show that the feature is absent from the manuscripts. Catalogue silence is not visual absence (Manus decoration fields are structured around initials, friezes and gold, and rarely describe faces).
- No prevalence or rate claim will be made from counts of catalogue matches.

## 2026-11-30: API reverse-engineering (descriptive)
- Search: `POST https://manus.iccu.sbn.it/o/manus-api/titles-search-post`, form-urlencoded (not JSON: JSON gives HTTP 415).
  Date params `filter:31:Anno_manoscritto:4:4=1400` (≥) and `filter:31:Anno_manoscritto:2:4=1450` (≤); `page`, `page-size` (20/30/40/50 accepted; 100 and 500 silently fall back to 20).
- Server Solr translation (returned in the `query` field):
  `((datada_isort:[* TO 1450] AND datada_isort:[1400 TO *]) OR (dataa_isort:[* TO 1450] AND dataa_isort:[1400 TO *]))`
  → **this misses records whose date range encloses the whole window** (datada < 1400 AND dataa > 1450, e.g. "secc. XIV–XV"). These are harvested separately via the `le1450` query and the summary dates.
- Total for 1400–1450 on 2026-11-30: **9,979** (the user's 2026-09-30 harvest: 9,937; +42; UNVERIFIED whether the difference is new records or changed dates).
- Decorated subset (`caratteristiche_s=decorato`): **5,582**.
- Full record: `GET /o/manus-api/title?id=<bid>` (JSON cards); TEI: `GET https://mol.iccu.sbn.it/rest/schedacatalografica/xmltei/<bid>`.

## 2026-11-30: List harvest (descriptive)
| Query | Server total | Pages ok | Rows | Unique ids | Failed pages |
|---|---|---|---|---|---|
| main (1400–1450) | 9,979 | 200/200 | 9,980 | 9,980 | 0 |
| deco (main + decorato) | 5,583 | 112/112 | 5,583 | 5,583 | 0 |
| le1450 (any bound ≤1450) | 15,934 | 319/319 | 15,934 | 15,934 | 0 |
- main: 9,980 unique vs reported 9,979 → the catalogue changed during the harvest (deco also went 5,582 → 5,583 between probe and harvest). A final re-sweep is scheduled.
- deco ⊂ main (0 decorated ids outside main).
- 5,954 ids in le1450 \ main → TEI-screened for date ranges enclosing 1400–1450.

## 2026-11-30: Server-index cross-check + positive control (descriptive)
- Server full-text (`monocampo` → Solr `any_t`) restricted to 1400–1450: **0** records for guance, guancia, gote, gota, zigomi, labbra, rossore, arrossate/i/o, vermiglione, carnagione, acquerellatura, and all FR/DE/EN cheek/lip terms. Non-zero: labbro 3, pomello 1, incarnato 8, incarnati 5, tocchi 104, macchie 44, puntini 20, cinabro 25, minio 24, coloritura 3, lumeggiature 1, volto 44, viso 35, "disegno a penna" 130 (multi-word = AND of tokens, not a phrase). Full table: `data/out/server_keyword_crosscheck.csv`.
- Whole catalogue (no date filter): guance 6, guancia 6, labbra 26, rossore 29, pomelli 18, carnagione 3 → the terms exist in Manus, mostly in post-1500 letters/texts.
- **Positive control:** 94 out-of-window records containing those terms were fetched and run through the local search. The server keyword is present in the local text in 98/98 rows. Record **1495410** (BNCF Landau Finaly, 1251–1275, Bolognese illumination) reads *"i tratti somatici soprattutto dei volti segnati da solchi profondi d'azzurro e i pomelli arrossati"* and is detected as T1+T3. → The local search can detect the target feature when a cataloguer writes it.
- T1 precision is low: most whole-catalogue T1 hits are incipits, letters, saints' names (S. Rossore), binding "labbro". T1 hits in the corpus must be manually classified.

## 2026-11-30: Envelope (overlapping-date) screen (descriptive)
- 5,954 records in `le1450 \ main` TEI-screened, with 0 TEI fetch failures.
- Rule: in scope if ANY manuscript-date range [from,to] in the TEI (excluding decoration/binding dates) satisfies from ≤ 1450 AND to ≥ 1400. Years only in child `<origDate type="anno">` are used as a fallback (first pass missed these: 115 "undated" → 0 after the fix).
- **608 records overlap 1400–1450 but are not returned by the server's date query.** They are added to the corpus with `scope_basis = envelope_overlap_TEI`.
  - Most are pure enclosures, e.g. 1301–1500 (the most common single pattern).
  - 113 (first-pass count) have a TEI bound *inside* the window but were still not returned (e.g. bid 1372210, record-level 1301–1400). Cause UNVERIFIED: the server's `datada/dataa` index probably differs from the TEI, or part-level dates are not indexed.
  - Some ranges are very broad (e.g. 1201–1700, 1326–1900). `narrowest_overlapping_span_years` is exported for filtering.
- Corpus size = 9,980 (server query) + 608 (overlap) = **10,588** records.

## 2026-11-30: COMPLETE CORPUS (descriptive)
- **10,588 records**: 9,980 from the server date query + 608 overlap records. JSON detail 10,588/10,588 and TEI 10,588/10,588. **0 failed requests** logged across all steps.
- Re-sweep of the main query after the detail pass: 9,980 ids, identical set (0 lost, 0 new).
- Decorated: 5,583 by server facet (`caratteristiche_s=decorato`). 5,880 by facet OR JSON "Decorato" OR TEI decoNote text (the extra 297 are mostly overlap records, which the facet query did not cover).
- Support material (TEI material[@type=corpo]): Membranaceo 5,558; Cartaceo 3,963; Misto 578; none recorded 670.
- Field presence: shelfmark/institution/segnatura/permalink/dates 100%. **Production place ("luogo di copia"): 352/10,588 (3.3%). Manus rarely records it.** Digital image links: 2,416/10,588 (22.8%). Decoration text: 5,882/10,588.

## 2026-11-30: PIGMENTATION SEARCH: OUTCOME vs PRE-REGISTRATION
Lexical tiers, record counts (10,588 records searched; JSON fields + TEI full text):
| Tier | Records |
|---|---|
| T1 face term ±12 tokens of red/colour term | 38 |
| T2 face term alone | 439 |
| T3 red-dab phrase (tocchi/macchie/punti/pennellate di rosso …) | 60 |
| T4 pigment term only (minio, cinabro, colore …) | 3,213 |
All 100 T1/T3 record-category rows and all T2 cheek/lip/flesh rows were read (verdicts in `pigmentation_hits_classified.csv`, script 08; Claude reading, not human-verified).

**Result:** 0 records describe discrete red dabs on cheeks, and 0 describe separately coloured lips as such. **Under the pre-registered criterion, catalogue-level CONFIRM is not met. The catalogue-level FALSIFY condition ("0 proximity matches") is formally not met either**, because 38 T1 records exist. On reading, none is the target. Correct statement: *no Manus Online description in the 1400–1450 corpus records the target feature.* This says nothing about whether the manuscripts show it (catalogue silence ≠ absence).
- Cheek/lip vocabulary in-window is almost entirely non-facial: *labbro/labbri* = binding-board edges (≥60 records), *incarnato* = Verbum incarnatum, *Lippen* = the author Lippens. The single "guancia" hit is iconographic (Sardanapalus with a cushion on his cheek).
- "Tocchi di rosso/rossi" (≈44 records) = red stroking of majuscules (a rubrication convention). "Macchie rossastre" = stains.
- **Six ADJACENT records** (facial/mouth colouring described, not the target as specified):
  | bid | Shelfmark | Date | Text |
  |---|---|---|---|
  | 839922 | Napoli BN, XIII.D.76 (Petrarca, Rime), paper | 1390–1490 (overlap record) | pen drawing c.147v, two nude figures; "le bocche … ricoperti di inchiostro rosso, come rivoli di sangue". No images |
  | 846256 | Milano Braidense, Gerli 46 | 1401–1500 | "distacchi nelle miniature specialmente al rosa dei visi" |
  | 595666 | Roma BNC, Vitt.Em.973 | 1301–1400 | tempera miniatures, "rosso e rosa per gli incarnati" |
  | 829476 | Brescia Queriniana, B.VI.8 | 1301–1400 | "un viso tracciato in rosso di fattura piuttosto rozza" |
  | 1457735 | Roma Casanatense, Ms.804 | 1201–1400 | "volto in inchiostro nero e rosso" in initial D |
  | 600850 | Roma BNC, Vitt.Em.1331 | 1401–1450 | red filigree terminals shaped as human faces |
- Search validity: the positive control (out-of-window 1495410, "pomelli arrossati") is detected. The server-index cross-check agrees: 0 in-window hits for guance/gote/zigomi/labbra/rossore.
- Visual-inspection frame (NOT a finding): 1,284 records with figurative/drawing decoration text; 507 mention pen technique; 157 of those have digital image links (`visual_inspection_frame.csv`).

**P(survives 60d)**
- "Manus 1400–1450 catalogue text contains no explicit description of red cheek dabs": **85%**. Risks: phrasing outside my vocabulary, e.g. "gote colorite" split across fields, or terms in the decoration-date part of composite records.
- "839922 shows red applied to mouths in a pen drawing": **70%** that the catalogue description is accurate. Whether it is a facial-pigmentation convention rather than blood: UNTESTED; needs the image.
- Harvest completeness (all 9,980 server-returned ids retrieved): **95%**. Overlap completeness (608): **75%**. It depends on the TEI date parsing and on le1450 capturing every overlap record. Records with no indexed date at all can never be captured by any date query.
