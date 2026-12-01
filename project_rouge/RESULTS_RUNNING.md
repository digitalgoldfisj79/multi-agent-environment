# PROJECT ROUGE: running results and controlling retractions

## RETRACTED / CONTROLLING CORRECTIONS (read first)
- (none yet in this ledger)
- NOTE: earlier Project Rouge ledgers could not be recovered (see Inventory). Any retraction recorded in them is
  NOT reflected here. The user must supply those ledgers before anything here is treated as cumulative.

## Calibration tracker
| Finding | Date | P(survives 60d) | Status |
|---|---|---|---|
| All 24 cells fillable to 10 MSS with IIIF images (frozen protocol) | 2026-12-01 | 90% | provisional |
| Pilot frame usable for H1/H2 without provider balancing | 2026-12-01 | 15% | provisional; likely to fail |
| Region assignment ≥90% correct (high/medium confidence) | 2026-12-01 | 70% | provisional; mapper unaudited |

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
- **24/24 cells reached 10/10 manuscripts** (240 manuscripts, 579 images; 578 distinct blind codes because one image is byte-identical across 2 records). Attempts per cell 10–16. Frame sizes: 11 (IBE 1401–1450) to 325 (FRA 1201–1300).
- Resolution: 571 ok (≥1500 px long side), 4 marginal, 4 insufficient (kept; never negatives). Median long side 2000 px.
- Selection route: 206 Mandragore figurative decoration units (full page; regions only for the 2019 segmented sample); 32 Bodleian catalogue-cited figurative folios; **341 hash-ordered pages with no catalogue locus (HSP and Bodleian fallback). Many of these are probably text pages without faces (UNVERIFIED; face yield is the first thing blinded coders must measure).**
- **Provider confound per cell (must be addressed before any inference):** IBE is dominated by Mandragore (31/40 MSS; IBE 1201–1300 = 10/10 Mandragore). BRI is mostly Bodleian. HSP contributes 0–4 per cell. Colour calibration differs by provider.
- Skips (55): 26 no eligible figurative page in the metadata; 18 non-image responses from HSP partner servers; 12 manifests not JSON; 6 robots.txt disallow (enforced at runtime); 5 connection/proxy errors. All in `logs/failed_requests.jsonl`.
- **Withheld from the public repository** (rights/blinding): `pilot/images/`, `pilot/blinding/` (sheets, blind copies, key), `raw/eggyk/` (third-party spreadsheet with embedded images). SHA256 in `docs/withheld_files_sha256.txt`; delivered to the user directly.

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
