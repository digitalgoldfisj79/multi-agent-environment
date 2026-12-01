# PROJECT ROUGE: running results and controlling retractions

## RETRACTED / CONTROLLING CORRECTIONS (read first)
### A. Imported from the prior Project Rouge ledger (Supabase `public.handoff_docs`, 50 docs, read in full 2026-12-01; copy in `docs/supabase_prior_ledger/`)
- **Narrow Bodensee/Konstanz specificity of red lips/cheeks: FALSIFIED (Oct 2026).** Do not revive.
- **Frankfurt Ms germ. qu. 6: WITHDRAWN** after user reinspection (`voynich_rouge_four_comparators_connections_20261130`).
- Withdrawn B labels: Vienna 3072, Heidelberg Cpg 148, Munich Cgm 3974 (later 16th-c cheek red), St Gallen VadSlg 352/1–2 (strict positive withdrawn); Bonn S712 negation bug ("ohne … Wangen- und Lippenrot" is NOT a positive).
- VMS f72v1 terminal cross DISPUTED; all exact P+A+X crown joint-match claims withdrawn. Pal.lat.1994: only *Sol* (f5v) is B-like, so the illustrator-wide B signature is withdrawn. Bellifortis branch parked.
- Schopf-workshop-wide B hypothesis deprioritised (Freiburg Hs 331 non-B; Basel A II 4 f61v C/D; Stamm 1983 / Saurma-Jeltsch reproductions no dots).
- User C/D/non-B: Liège Wittert 3 (C), Zürich C5 (~C), Chantilly 348 (D), Besançon 1360 (D), Stuttgart HB XI 28 (C/D), Heidelberg Cpg 794 (D), Salzburg M II 180 (D), Munich Clm 28141 (D), Bern 801 (little B), the Tyrol four (non-B), Augsburg 2 Cod 154 (no), Donaueschingen 117 (no), K2790 (mixed B/D).
- Prior bounding numbers: **the metric does not resolve** any October comparison (all <2 null SD; e.g. strict Upper Rhine +6.49 pp, null SD 3.61, 1.80 SD).
- BnF/Arsenal full BAM text scan (97,206 XML): no explicit European 1400–1450 Type B description.
- Retained user-B discovery set (NOT a prevalence sample): Heidelberg Cpg 359, Vienna Cod. 2953 II, Karlsruhe St Georgen 81, Trier Hs 852/1311 II; early EggyK positives Karlsruhe St Peter perg. 122, Stuttgart Cod. brev. 125, St Gallen Cod. Sang. 402; literature: Wettingen Bibles / Oetenbach master (Freuler 2026).
- **Rubric (prior, adopted here):** A none · **B compact localised cheek dab** (irregular/elongated allowed) · C directional strokes · D diffuse wash · E hatching · F full tint · U unresolved; lips scored separately.
### B. Corrections to this ledger
- **2026-12-01: the pilot frame is NOT matched on technique, support or genre.** The prior frozen design requires matching (pen drawing + selective colour vs opaque painting; paper vs parchment; genre). The pilot mixes Mandragore painted miniatures, Bodleian slides and HSP random pages. **The pilot is a feasibility/access test only and must be redrawn (or post-stratified on independently coded technique/support) before any H1/H2 test.**
- 2026-12-01: pilot independence check. None of the 240 pilot manuscripts is in the prior discovery or negative panels (regex check against 27 shelfmarks).
- 2026-12-01: `register_id` was not unique (17 rows / 9 ids: Bodleian multi-item files, one Mandragore campaign under 2 shelfmarks). Fixed with a stable shelfmark-hash suffix.
- **2026-12-01 (round 3): PILOT IMAGE LOSS BY FILENAME COLLISION. Corrects the "579 images" statement in the PILOT RESULT section.** `c01_pilot_acquire.py` saved Mandragore images as `f<n>_<region>.jpg`. Each Mandragore decoration unit has its own ark and most are `f1`, so units of one manuscript overwrote each other. **47 pilot records (17 Mandragore manuscripts, cells FRA/GER/IBE/LOW/BRI) pointed to only 17 files, so 30 images were lost on disk.** `provenance.jsonl` kept the correct per-download sha256 (which is how the loss was detected). Every blind copy, contact sheet and region zip delivered before 22:44 UTC showed the wrong (duplicate) picture for 30 codes. Repair (`scripts/c04_fix_mandragore_collisions.py`; log `pilot/provenance_corrections.jsonl`): all 47 re-fetched from the recorded request URL to unique ark-named files. **36 are byte-identical to the original download.** 11 are `recovered_reencoded`: same URL, region and pixel dimensions, but different bytes. The server is now self-consistent (two re-fetches give identical sha256 and pixels), but its output changed since the first download. The original bytes of those 11 cannot be recovered, and their HMAC codes are kept as identifiers. Naming is fixed in c01. All 578 codes now map to 578 distinct files, and there are no duplicate coding copies. Also lost by the same collision: per-unit `annotationList.json` files (the region used is still recorded per image in provenance). Any earlier delivered image zip is superseded.
- 2026-12-01 (round 3): **the blinding is not robust to a coder who consults the public repository.** `provenance.jsonl` (public since round 1) records each original's pixel dimensions and cell path, and a coding copy's size is a deterministic downscale of those dimensions. A deliberate cross-reference can therefore recover the cell for many codes. The blinding protects only against inadvertent exposure, so coders must be told not to open the repository during coding. Originals (`pilot/images/`) stay unpublished until `pilot/blinding/CODING_CLOSED` exists, because publishing them would make the key recoverable by simple hashing.
- 2026-12-01 (user instruction): **robots.txt exclusions lifted** ("Ignore robots"). KB Byvanck un-quarantined. BVMM/Arca/IRHT API and BNE open data re-opened at conservative rates. **Not done:** defeating Gallica's Cloudflare challenge, or disguising traffic to get past ÖNB/e-codices connection blocks (active access controls).

## Calibration tracker
| Finding | Date | P(survives 60d) | Status |
|---|---|---|---|
| All 24 cells fillable to 10 MSS with IIIF images (frozen protocol) | 2026-12-01 | 90% | provisional |
| Pilot frame usable for H1/H2 without provider balancing | 2026-12-01 | 15% | provisional; likely to fail |
| Region assignment ≥90% correct (high/medium confidence) | 2026-12-01 | 70% | provisional; mapper unaudited |
| 47/47 collided Mandragore images restored to intended region (36 byte-exact, 11 re-encoded) | 2026-12-01 | 90% | provisional |
| c05 agreement statistics correct (κ, α) | 2026-12-01 | 95% | provisional; self-tested only |

---

## 2026-12-01: Inventory of prior artefacts (descriptive)
| Artefact | Status | Location / note |
|---|---|---|
| Manus Online 1400–1450 harvest | **FOUND** | `../manus_harvest/` (10,588 records, raw JSON+TEI, scripts, verified API) |
| EggyK zodiac spreadsheet | **FOUND (re-exported 2026-12-01)** | `raw/eggyk/` XLSX (381.5 MB incl. 387 MB media, sha256 38545c67…), 15 tabs exported to CSV |
| BnF Arsenal / Manuscrits XML dumps | **NOT FOUND** | not in multi-agent-environment (any branch), Voynich, Voynich-images, Research-agent, Google Drive. Voynichdecomp could not be attached (permission refused); its default branch has no code-search hits |
| Dutch MMDC JSON export | **NOT FOUND** | same search |
| ManuComp records | **NOT FOUND** | same search |
| Project Rouge research ledgers | **NOT FOUND** | same search. **Retractions in them are unknown to this ledger.** |
Consequence: BnF/KB data are re-acquired from the public providers (same upstream data). This is not a repeat of a
download available to this session.

## 2026-12-01: PRE-REGISTRATION (written before any image is acquired or classified)
Hypothesis under eventual test (NOT tested in this project phase):
H1 discrete red cheek pigmentation was widespread in 13th-c. European manuscript illustration;
H2 it persisted disproportionately in German-speaking traditions in 1301–1500.

Proposed operationalisation (MUST be audited and frozen before any classification; the thresholds are proposals):
- Unit = manuscript production unit with ≥1 codable face (face ≥ ~80 px inter-ocular-to-chin height; whole cheek visible).
- Feature = a discrete red/pink spot on the cheek, separable from the general flesh tint. "Not codable" is a
  separate class; inaccessible or low-resolution images are NEVER negatives.
- **H1 CONFIRM**: feature present in ≥30% of codable 1201–1300 units in ≥4 of 6 regions.
  **H1 FALSIFY**: present in <10% of codable 1201–1300 units in ≥4 of 6 regions.
- **H2 CONFIRM**: German-speaking prevalence exceeds pooled non-German prevalence by ≥15 percentage points, with a
  95% cluster-bootstrap CI excluding 0, in ≥2 of the 3 later periods (1301–1400, 1401–1450, 1451–1500).
  **H2 FALSIFY**: the difference is ≤0, or its CI includes 0 in all 3 later periods, given ≥30 codable units per
  German cell.
- Anything between these bands = "metric does not resolve".
- Classification blinded to region/period (contact sheets carry only random codes). Two independent coders; report kappa.
- Strongest confounds to pre-empt: (a) German-speaking material is over-digitised (BSB, Heidelberg, ÖNB, e-codices),
  so the frame must be balanced by cell before coding; (b) image colour calibration differs by provider (provider is
  recorded per image and is a stratification variable); (c) technique (pen drawing vs. opaque painting) differs by
  region; record it and test within technique.
**The pilot (≤10 MSS per cell) is for feasibility only and has no power for H1/H2. No geographical inference
will be drawn from it.**

## 2026-12-01: Phase A access decisions (descriptive; robots audit in `out/robots_audit.csv`, raw files in `raw/robots/`)
| Host | Finding | Decision |
|---|---|---|
| gallica.bnf.fr | Cloudflare "Attention Required" challenge (HTTP 403) on IIIF manifests; image tunnel closed | **Not used.** Not circumvented |
| mandragore.bnf.fr | own IIIF Image API + manifests + annotation lists; no robots.txt; IIIF *region* requests OK; whole-page scaled requests intermittently reset; one 200 response with 0 bytes | used, with byte/PIL validation and retry |
| bvmm.irht.cnrs.fr, arca.irht.cnrs.fr | robots.txt: `User-agent: ClaudeBot / Disallow: /` | **EXCLUDED** |
| services.kb.nl (KB OAI-PMH) | robots.txt: `User-agent: * / Disallow: /`, **but** KB's dataset page documents this OAI-PMH endpoint as the harvesting API for the CC0 Byvanck sets. **The harvest ran BEFORE the robots audit** (BYVANCK 685 ids / 283 deleted; ByvanckB 21,637 ids / 10,699 deleted) | **QUARANTINED: user decision required.** No further requests to services.kb.nl |
| datosabiertos.bne.es | robots.txt `Disallow: /` for `*` | **EXCLUDED** |
| api.onb.ac.at, iiif.onb.ac.at, www/digital.onb.ac.at | every connection reset at the egress tunnel (`ws_closed_mid_exchange`); network policy is unrestricted, so the cause is UNVERIFIED (provider-side block of the egress range?) | **not reachable**; recorded as a coverage gap |
| www.e-codices.unifr.ch | 200 on the first probes, then empty replies (curl 52) after a short burst. Possible throttling (UNVERIFIED) | back off; retry later at ≥3 s/request |
| datosabiertos.bne.es (TLS) | server omits its intermediate certificate | chain completed with the issuer's AIA-published intermediate (verification ON). Host excluded anyway by robots |
| github.com (web pages) | 400/403 to the scripted client | used `git clone` (Bodleian medieval-mss, enabling-digital-research) |
| api.irht.cnrs.fr (Arca API, OpenAPI at /doc) | no robots.txt of its own, but it serves the Arca/BVMM data whose sites disallow ClaudeBot | **EXCLUDED** (would sidestep the owner's stated intent). initiale.irht.cnrs.fr: no API found; images live on BVMM, so not usable |

## 2026-12-01: PILOT SAMPLING PROTOCOL (frozen before the draw)
- **Frame:** unified register rows with `is_primary`, `decorated`, region ∈ {GER, FRA, LOW, ITA, IBE, BRI}, `period_strict` set (the whole date range inside one period), `localisation_confidence` ∈ {high, medium} (hedged "?" / "oder" origins excluded), source ∈ {mandragore, bodleian, hsp} with a resolvable IIIF route. Manus/KB/EggyK are not in the pilot frame (no IIIF route / quarantined / selection-biased).
- **Unit:** production unit (Mandragore: one decoration campaign per shelfmark).
- **Order:** within each cell × source, rows sorted by sha256("ROUGE-PILOT-2026-12-01|" + register_id); sources taken round-robin within the cell to limit single-provider dominance. Draw until 10 manuscripts yield ≥1 valid image, or 30 attempts. Every skip is logged with its reason.
- **Page selection (independent of pigmentation; metadata only, never image content):**
  - Mandragore: decoration units of the campaign whose subject is narrative/figurative (excludes Lettre ornée/filigranée/champie, Encadrement, Décor marginal, Bandeau, Bout-de-ligne, tables, schémas, Signature de cahier, Lettre armoriée, Indication…, Croix, Flore…), hash-ordered, ≤3. IIIF region = the matching Mandragore annotation (else the largest annotation on that canvas).
  - Bodleian: folios cited in decoNote text containing figurative terms (miniature, historiated, drawing, figure, portrait, scene, Christ, Virgin, saint, man, woman…), matched to canvas labels; fallback = hash-ordered non-binding canvases; ≤3.
  - HSP: hash-ordered canvases from the holding library's manifest (excluding cover/binding/spine/flyleaf labels); ≤3. *Expected low yield of figurative pages; yield is itself a pilot metric.*
- **Resolution:** request `!2000,2000`; record actual size. Long side ≥1500 = ok; 800–1499 = marginal; <800 = insufficient. **Insufficient or failed images are never negatives.**
- **Blinding:** every image gets a random code; contact sheets show codes only, in randomised order across cells. The key is a separate file.
- **No classification or pigmentation coding is performed in this phase.**

## 2026-12-01: Pilot execution notes (descriptive)
- Mandragore annotation lists (`/f{n}/annotationList.json`) carry descriptor labels; **pixel regions (`xywh`) exist only for the 8 manuscripts of the 2019 segmented sample.** For all other Mandragore campaigns the protocol fallback applies: full canvas at `!2000,2000`. Region crops therefore come from the segmented sample only.
- Cell membership follows origin, not script or culture. Example: BnF *Hébreu 53* (Ashkenazi, origin Germany) is in GER|1201-1300. Whether Hebrew/Ashkenazi illumination counts as a "German-speaking artistic tradition" is an **audit question**. The draw was not altered (protocol frozen).
- **Protocol amendment (retrieval only, 2026-12-01 ~19:30 UTC):** after HTTP 500s from digisam.ub.uni-giessen.de for `!2000,2000`, image requests now try `!2000,2000` → `2000,` → `full`/`max`, with 2 attempts each. Page/region selection is unchanged. Manuscripts already done were not re-drawn. `size_fallback_used` is recorded per image.

## 2026-12-01: Manus Online 1201–1500 extension (descriptive)
| Query | Server total | Pages ok | Unique ids |
|---|---|---|---|
| main (1201–1500, server OR-semantics) | 18,075 | 362/362 | 18,075 |
| decorato | 10,773 | 216/216 | 10,773 |
| any bound ≤1500 | 20,347 | 407/407 | 20,347 |
- Overlap screen: 2,272 TEI-screened, **90** overlapping records added (0 TEI failures, 0 unparseable). Targets = 18,165.
- Full records: files from the 2026-11-30 1400–1450 harvest are hard-linked, not re-downloaded; the rest are fetched (in progress at the time of writing; see coverage report for final status).
- Reminder: Manus = repository in Italy, NOT Italian origin. Region is only from "luogo di copia" (~3%).

## 2026-12-01: PILOT RESULT (descriptive only; feasibility; no pigmentation coding done)
- **24/24 cells reached 10/10 manuscripts** (240 manuscripts, 579 images; 578 distinct blind codes because one image is byte-identical across 2 records) **[CORRECTED round 3: until the repair only 548 distinct image files existed on disk; 30 Mandragore images were overwritten. See corrections B]**. Attempts per cell 10–16. Frame sizes: 11 (IBE 1401–1450) to 325 (FRA 1201–1300).
- Resolution: 571 ok (≥1500 px long side), 4 marginal, 4 insufficient (kept; never negatives). Median long side 2000 px.
- Selection route: 206 Mandragore figurative decoration units (full page; regions only for the 2019 segmented sample); 32 Bodleian catalogue-cited figurative folios; **341 hash-ordered pages with no catalogue locus (HSP and Bodleian fallback). Many of these are probably text pages without faces (UNVERIFIED; face yield is the first thing blinded coders must measure).**
- **Provider confound per cell (must be addressed before any inference):** IBE is dominated by Mandragore (31/40 MSS; IBE 1201–1300 = 10/10 Mandragore). BRI is mostly Bodleian. HSP contributes 0–4 per cell. Colour calibration differs by provider.
- Skips (55): 26 no eligible figurative page in the metadata; 18 non-image responses from HSP partner servers; 12 manifests not JSON; 6 robots.txt disallow (enforced at runtime); 5 connection/proxy errors. All in `logs/failed_requests.jsonl`.
- ~~Withheld from the public repository: `pilot/images/`, `pilot/blinding/`, `raw/eggyk/`~~ **Superseded round 3b:** everything except the key, the originals (deferred until coding closes) and the EggyK XLSX is now public.

### What would make this pilot misleading (audit checklist)
1. Region = cataloguers' origin attribution. Origin attributions are partly *style-based*, so the region label may already encode style → circularity risk for a style-feature test.
2. Repository-collecting bias: BnF's Iberian/German holdings and Oxford's continental holdings are not random samples of production.
3. "decorated" flags differ by source (HSP facet, Bodleian decoNote heuristic, Mandragore by construction).
4. Random-page fallback yields few faces; Mandragore figurative pages yield more. That gives different face rates by provider, hence by region.

### Calibration
| Finding | P(survives 60d) |
|---|---|
| All 24 cells can be filled to 10 MSS with IIIF images under the frozen protocol | 90% |
| The pilot frame is geographically *usable* for H1/H2 without provider-balancing | **15%** (IBE/BRI provider dominance) |
| Register region assignments are correct for ≥90% of high/medium-confidence rows | 70% (keyword mapper not audited; MULTI/OTHER edge cases) |

## 2026-12-01: Region-mapper spot audit (descriptive; n = 70 random distinct high/medium-confidence origin strings)
- Region assignment: 0/70 clear errors; 1 arguable ("German, Lotharingia (according to Pächt and Alexander)" → GER).
- Confidence assignment: 4/70 wrong (hedges not recognised: "prob.", "vielleicht", "script of English appearance", "in part"). Hedge list extended. Register rebuilt. **0/240 pilot manuscripts change frame membership.**
- Limit: n = 70 gives a 95% upper bound of ~4% on the region-error rate (rule of three). The audit was done by the same agent that wrote the mapper (not independent).

## 2026-12-01: Hypothesis provenance (context for the audit; from the user's Voynich citation ledger)
- The red-cheek/red-lip idea appears in Voynich Ninja posts by R. Sale (thread-3903 ¶110 and ¶101, 2022; thread-4296 ¶0 and ¶2, 2024). They observe "dabs of red paint" on the VMS nymphs and a trend "primarily in 'Germanic' sources … like Hageneau, Alsace and Strasbourg", based on hand-picked examples (Manuscript Miniatures: Rosengarten zu Worms, Ortnit, an Alsatian picture bible of 1410, e-codices UB Basel A II 12).
- **Audit implications:** (1) The hypothesis was generated from selected Alsatian/German exemplars, so those manuscripts must be excluded from, or flagged in, any confirmatory sample. (2) The register's rule `alsace->GER` aligns region coding with the source of the hypothesis. An auditor should test sensitivity with Alsace coded as a separate stratum. (3) The VMS motivation creates anchoring risk; coders must stay blind to region and to the VMS context.
- No earlier Project Rouge ledger was found in that server.

## 2026-12-01: Manus 1201–1500 extension COMPLETE (descriptive)
- 18,165/18,165 records with full JSON + TEI (0 incomplete). 10,523 re-used by hard-link from the 1400–1450 harvest; 7,577 newly fetched. 10,835 decorated.
- Origin: only **413/18,165 (2.3%)** have a "luogo di copia" and so a region (ITA 370, FRA 21, LOW 9, GER 8, BRI 4, OTHER 1); 17,752 UNKNOWN. **Manus cannot populate non-Italian region cells, and its Italian cell membership rests on 370 records.** Strict-period counts (all regions): 1201–1300 1,345; 1301–1400 3,807; 1401–1450 1,723; 1451–1500 3,743.
- Final register: 57,877 rows (local, incl. EggyK 1,323); public register 56,554 rows (Manus 18,165; HSP 15,509; Bodleian 14,387; Mandragore 8,091; KB 402 quarantined).

## 2026-12-01 (round 2): ManuComp integration and register fixes (descriptive)
- ManuComp release `2026-09-14-r16` (frozen, current) exported from Supabase: 7,637 manuscripts (4 parts, ids unique; sha256 sidecars in `raw/manucomp/`). 6,181 with IIIF manifest; 3,072 strict-period in 1201–1500.
- **ManuComp `place_of_origin` contains repositories** ("Heidelberg, Universitatsbibliothek" 307, "Biblioteca Apostolica Vaticana" 87, "St Gallen, Stiftsbibliothek" 25 …). Repository-like origins are set to UNKNOWN. Region known for 1,006/7,637.
- ManuComp is **selection-biased** (admission = Voynich-adjacent curated comparanda), so it is a candidate list, not a sampling frame.
- Dedup fixes: (i) the key no longer strips fonds prefixes (Clm ≠ Cgm; a false merge was found by spot check); (ii) within a duplicate group only lower-priority *sources* are demoted, so multiple Mandragore campaigns of one manuscript all stay primary. The earlier version wrongly demoted same-source rows in 4 "eggyk+hsp+hsp" groups (minor).
- Register now 65,514 rows (local) / 64,191 public; 893 cross-source duplicate groups (mandragore+manucomp 306, hsp+manucomp 223 incl. EggyK, …).

## 2026-12-01 (round 2): re-opened providers (descriptive)
- **BNE:** the CKAN API on datosabiertos.bne.es (robots overridden) lists CC0 datasets "Biblioteca Digital. Manuscritos" and "Catálogo bibliográfico. Manuscritos" (JSON/CSV/MARCXML). **All download hosts (www.bne.es, bdh-rd, bnedigital, bdh, datos.bne.es) return Cloudflare HTTP 403 challenges.** Not circumvented. BNE unavailable this session (dataset URLs recorded in `docs/bne_links.txt` for a manual download by the user).
- **IRHT Arca API** (robots overridden): 183,553 manuscripts with images online. Facets give HOLDING country/city, not origin. Harvesting the digital-reproduction subset dated 13th–15th c. (24,259 records; facet list capped at 100 dating strings, so rarer dating strings are not covered). Many Arca reproductions are B&W microfilm, unusable for pigment.
- **IRHT Initiale:** "Service temporairement indisponible" (site down), not a block.
- **KB Byvanck:** un-quarantined (user instruction).
- **ÖNB / e-codices:** still connection-reset / empty reply. Not circumvented.

## 2026-12-01 (round 2): MATCHING-COVARIATE AUDIT: technique and support (descriptive; `scripts/b03_technique_support.py`)
- **Support** codable from metadata for most rows (HSP 99%, Bodleian 84%, Manus 91%, KB 99%). **Not** codable for Mandragore (0%), ManuComp (0%) or EggyK (0%).
- **Technique** (figurative pen drawing vs painted) is almost uncodable from metadata. The first rule (drawing terms) had poor precision: Manus "a penna" = pen-flourished initials / manicula; Bodleian `drawing` type = diagrams and initials. The refined rule (drawing term + figurative term within 80 chars, excluding initial/flourish/diagram contexts) gives pen_drawing: Bodleian 38 (+44 both), Manus 139 (+10 both). HSP 0%, Mandragore 5 rows, ManuComp 0%. Spot check after refinement: still some ambiguity (Manus "presenza di disegni" next to "iniziali figurate"). Precision UNVERIFIED by an independent coder.
- **Frame feasibility (primary, IIIF, high/medium localisation, strict period; n = 3,332):** paper manuscripts = 461, of which **GER 385**, ITA 68, BRI 16, LOW 9, FRA 5, IBE 1 (Mandragore support unknown, so FRA/IBE paper counts are under-observed, not absent). Metadata technique known for 423/3,332.
- **Consequence (controlling for the next phase):** the prior frozen design (match pen drawing + support + genre across regions) **cannot be met from catalogue metadata** with the accessible providers. A paper/pen-drawing regional comparison has essentially no non-German comparators in the accessible frame, which is a structural confound in favour of H2. Options: (1) blinded *visual* coding of technique, support and face presence as covariates before any pigment coding; (2) parchment-only matched comparison (feasible GER/FRA/ITA/BRI; not IBE; LOW thin before 1451); (3) obtain Mandragore support from the BnF BAM records (the user's prior BAM exports) and KdiH technique fields for German material.
- **No matched redraw was performed.** Any draw now would be unmatched on technique, and the brief says to stop after the pilot and audit.
- P(survives 60d): "accessible paper IIIF frame is ≥80% German" = 85% (Mandragore support unknown could add French paper MSS); "technique is not metadata-codable at scale with these providers" = 90%.

## 2026-12-01 (round 2) summary and status
- Register (local, all sources): 89,758 rows (Arca 24,244; Manus 18,165; HSP 15,509; Bodleian 14,387; Mandragore 8,091; ManuComp 7,637; EggyK 1,323; KB 402). ~~Public register omits EggyK and ManuComp~~ (superseded round 3b: public register now includes them).
- Arca harvest: 24,244/24,259 (99.94%). The API caps deep paging at 10,000; recovered by partitioning on dating, and the oversized "15e s." partition on support. 15 records unaccounted for (UNVERIFIED cause: facet-string edge cases).
- Not obtained (active blocks, not circumvented): Gallica, BNE (all hosts Cloudflare), ÖNB (connection resets), e-codices (empty replies). Initiale down.
- Prior Project Rouge ledger (Supabase) read in full and its retractions moved to the top of this file. A verbatim copy is in `docs/supabase_prior_ledger/` (public since round 3b).
- **Status of the brief:** acquisition pilot and coverage audit done; round-2 audit shows the matched design is **not yet feasible** from metadata (technique uncodable; paper frame ≈84% German). No geographical conclusion is drawn.

## 2026-12-01 (round 3): COVARIATE CODING PROTOCOL v1 (frozen before any coding; user chose option (a))
Purpose: code matching covariates from the images, blind to region/period/source, **before** any pigment coding.
- **Unit:** one blind image (code from `pilot/blinding/`; coding copy = blind copy downscaled to 1600 px long side, ICC kept, EXIF dropped; sha256 in `pilot/coding_copies/_index.json`).
- **Fields:**
  1. `faces`: none | 1 | 2-5 | 6+ | unclear
  2. `codable_face`: yes | no | unclear. *yes* = at least one face whose cheek region can be inspected without guessing at the available resolution.
  3. `technique` (of the figurative content shown): pen_uncoloured | pen_selective_colour (pen outline with local colour) | tinted_drawing (pen with overall washes) | opaque_painting | grisaille | mixed | no_figurative | not_assessable
  4. `support_visual`: parchment | paper | not_determinable
  5. `quality`: ok | blurred | low_resolution | colour_cast | partial_crop
  6. `note` (≤300 chars). **Coders must not record anything about cheek, lip or flesh colour.**
- **Coders:** ≥2 independent coders with Contributor access (not Editor). Each sees only their own codes, in their own random order (seeded by coder id). Pigment coding is a later, separate pass.
- **Agreement:** Cohen's κ per field on the images both coders completed, with the prevalence of each category. κ < 0.6 on `technique` or `codable_face` = rubric needs revision before matching.
- **Use:** frame matching on technique × support × codable_face. Images coded `no_figurative` or `codable_face = no` are excluded from pigment coding as *not codable*, never as negatives.
- Interpretation of the user's "be inclusive": every source and every unknown-support/technique record stays in the frame; covariates come from the images, not from missing metadata.

## 2026-12-01 (round 3b): coding tool live, agreement script, publication (descriptive)
- **Coding tool:** https://claude.ai/artifact/BYsRt1AB3t7eneqdeuDtqB (private until shared). 578 coding copies stored as artifact assets. The code-to-blob map (`pilot/coding_app/images.json`, `asset_map.json`) was built from the upload records, and every entry was checked by sha256 against the local file and `_index.json` (578/578 match, 578 unique URLs). The 34 superseded pre-repair blobs are unreferenced (not deleted: ~19 MB of the 1 GiB quota). DB `codes` was empty at publication. An access-rule probe at Contributor level confirmed that a write to another coder's document is refused.
- Coding copies are now reproducible with `scripts/c03_coding_copies.py` (PIL thumbnail 1600, LANCZOS, q90, ICC kept, optimize). **Determinism check:** regeneration reproduced all 578 previous files byte-for-byte before the repair.
- **Agreement script:** `scripts/c05_covariate_agreement.py`. The self-test reproduces Cohen's κ = 0.400 (2×2 textbook table) and Krippendorff's α = 0.743 (Krippendorff 2011 nominal example). A synthetic 2-coder run (100 images, 80% retained technique labels) gave κ = 0.797, close to the analytic expectation of ≈0.80. κ is reported as NaN when chance agreement is 1 (single category), never as 1.0.
  - **Operationalisation added after freezing protocol v1, before any coding:** the decision statistic is the *pooled* κ (mean over coder pairs, weighted by overlap n) for `technique` and `codable_face`, threshold 0.60. PABAK, Krippendorff's α and the bootstrap 95% CI (2,000 resamples, seed 20261201) are secondary.
  - Unblinding (`--join-key`) refuses to run until `pilot/blinding/CODING_CLOSED` exists.
- **Publication (user: "Public is fine"):**
  - Now in the public repository: the full register incl. ManuComp and EggyK rows (89,758 rows; previously 80,798), ManuComp r16 export, EggyK derived CSVs, the Supabase prior-ledger copy, blind copies, contact sheets, coding copies, the coding app files and the register checkpoints. EggyK rows remain a selection-biased candidate list: filter `source != "eggyk"` for frame analyses.
  - Not published: the blinding key (never), originals `pilot/images/` (until coding is closed; see corrections B) and the 381 MB EggyK XLSX (public source URL; derived CSVs included).
  - Downstream scripts (b03, c01, d01) already read the full register, so no analysis output changes.
- Calibration: "47/47 collided images restored to the intended canvas region" P(survives 60d) = 90% (36 exact; 11 rest on same-URL/same-dimension identity without byte proof). "c05 computes κ/α correctly" = 95% (textbook checks pass; same author wrote the tests).

## 2026-12-01 (round 3c): PROTOCOL v2_fast + PRE-REGISTRATION (written before any v2 coding; user request)
**Change (user decision):** the user will code all 578 images personally in one fast pass: `face` (yes | no | unclear), then, only on yes, `cheek_red` (dab | none | other_red | unclear). Mapping to the prior rubric: dab = B; other_red = C/D/E/F merged; none = A; unclear = U. Lips are not scored. The published tool now runs v2_fast. The v1 covariate tool is kept unpublished as `pilot/coding_app/index_v1_covariates.html`.
**Consequences, stated before coding:**
1. v2 merges the covariate pass and the pigment pass, which v1 had kept separate. Technique and support are **not** coded, so the technique × support matched comparison cannot come from this pass.
2. The coder holds the hypothesis (anchoring risk). Blinding to region, period and source still holds, subject to the repository-linkage limit in corrections B.
3. With one coder, all v2 results are **provisional single-coder results**. A second, independent coder on a random subset (target ≥150 images, so that ≈40+ images get a double "face = yes") is required for κ (`c05 --protocol v2_fast`).
4. Unit of aggregation: a manuscript counts as dab-positive if any of its images is coded dab. Manuscripts with no face = yes image are *not codable*, never negative.
**Pre-registered reading of the v2 result:**
- **No H1/H2 verdict from this pass.** It has ≤10 manuscripts per cell, provider confounds (corrections B; pilot result) and no technique matching. Any per-cell dab rate is descriptive only, whatever its value.
- **Feasibility. FEASIBLE** for a full study: ≥20 of 24 cells have ≥3 manuscripts with a face = yes image. **INFEASIBLE** (redesign the selection toward figurative pages before any pigment study): <12 of 24 cells reach that. Between = unresolved.
- **Reliability** (once a second coder exists). Pooled κ ≥ 0.60 on `cheek_red` (images both coders call face = yes) means dab is codable at 1600 px. κ < 0.60 means it is not reliably codable from these copies: revise the rubric or code from full-resolution IIIF, and do not use the single-coder dab labels.
- Expected weak spot, stated in advance: face yield on the 341 hash-ordered random pages is probably low (UNVERIFIED), so HSP-heavy cells may fail feasibility.
