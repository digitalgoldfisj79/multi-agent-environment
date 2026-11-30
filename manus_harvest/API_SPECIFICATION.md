# Manus Online (ICCU): recovered API specification

Recovered on 2026-11-30 from the public frontend. Sources: the `data-form-config` JSON on
`/web/manus/risultati-ricerca-manoscritti`, the `data-infinite-scroll` configs on the
results page `/risultati-ricerca-manoscritti/-/manus-search/results`, and the bundled
`/o/iccu-sbn-theme/js/main-5870515352.js` (the `$.infiniteScroll.render` function).
Platform header: `Liferay Community Edition Portal 7.4.1 CE GA2`.
`robots.txt`: `User-Agent: * / Disallow:` (nothing disallowed).

## 1. Search: `POST https://manus.iccu.sbn.it/o/manus-api/titles-search-post`
- Body: **`application/x-www-form-urlencoded`** (jQuery default). A JSON body returns **HTTP 415**.
- The public advanced form (POST to `/risultati-ricerca-manoscritti/-/manus-search/results`)
  renders a page whose infinite-scroll widget re-sends the same field names to this endpoint.

| Parameter | Meaning |
|---|---|
| `filter:31:Anno_manoscritto:4:4` | "Datazione manoscritto da" (relation 4 = ≥) |
| `filter:31:Anno_manoscritto:2:4` | "Datazione manoscritto a" (relation 2 = ≤) |
| `caratteristiche_s` | facet: `decorato`, `musicato`, `palinsesto`, `peciato`, `tracce liminari` |
| `materia_s` | `Cartaceo`, `Membranaceo`, `Misto`, `Altro supporto` |
| `monocampo` | free text → Solr `any_t:<term>` |
| `page` | 1-based page number (`pageParam:"page"` in JS) |
| `page-size` | 20 (default), 30, 40, 50. Other values (100, 500) silently fall back to 20 |
| also | `filter:2031:Anno_decorazione:{4,2}:4`, `filter:6031:Anno_legatura:...`, `risorse_digitali_s`, `item:54:Lingua`, `item:7008:nome_luogo_t`, … (see `logs/adv_form_raw.txt`) |

Example payload (main harvest):
```
filter:31:Anno_manoscritto:2:4=1450&filter:31:Anno_manoscritto:4:4=1400&page=1&page-size=50
```
```bash
curl -X POST https://manus.iccu.sbn.it/o/manus-api/titles-search-post \
  --data-urlencode "filter:31:Anno_manoscritto:2:4=1450" \
  --data-urlencode "filter:31:Anno_manoscritto:4:4=1400" \
  --data-urlencode "page=1" --data-urlencode "page-size=50"
```
Response: `{"status":"success","data":{"params":…,"pagination":{"total":<n_pages>,"current":<p>,"max":4},
"total":<n_records>,"query":"<url-encoded Solr query>","results":[{"id","bid","cnmd","href","snippet",
"title":{"text":<shelfmark>,"info":<material; date>},"infos":[…],"images":[…]}]}}`
(`pagination.max` is only the width of the on-screen pager.)

### Date semantics (important)
The returned Solr query for da=1400, a=1450 is
```
((datada_isort:[* TO 1450] AND datada_isort:[1400 TO *]) OR (dataa_isort:[* TO 1450] AND dataa_isort:[1400 TO *]))
```
i.e. a record is returned if its **start year or its end year** falls in 1400–1450.
A manuscript dated e.g. 1350–1499 ("secc. XIV–XV") has neither bound in the window and is **not
returned**, although it overlaps the window. Single-bound searches:
`a=1450` only → `datada ≤1450 OR dataa ≤1450`; `da=1400` only → `datada ≥1400 OR dataa ≥1400`.
Relation codes 1, 3, 5 are ignored by the server (query becomes `*:*`).
The harvest therefore adds an "envelope" pass (see `scripts/02_select_targets.py`).

### Sort / pagination stability
No sort option is exposed for this search (`titles-search-top-filters-post` returns only page-size
options). Completeness is checked by counting unique ids against `total` and by a final re-sweep.

## 2. Other search-side endpoints (same form params)
`titles-search-facets-post`, `titles-search-list-facets-post` (+`name`), `titles-search-chart-post`,
`titles-search-timelines-post`, `titles-search-top-filters-post`, `title-search-infos-post`.
`GET /o/manus-api/select?param=<facet>` lists facet values.

## 3. Full record
- **JSON** (what the detail page renders): `GET https://manus.iccu.sbn.it/o/manus-api/title?id=<bid>`
  → `data.{id,title,subtitle,links,cards[],img}`; `cards` = "Scheda di dettaglio" (table rows: Identificatore,
  Dimensioni, Fascicolazione, …, **Decorazione**, Stemmi, Legatura, Storia del manoscritto, …),
  "Bibliografia", "Risorse digitali", "Info catalogazione", "Dove trovarlo".
- **TEI P5 XML** (linked as "XML" on every record): `GET https://mol.iccu.sbn.it/rest/schedacatalografica/xmltei/<bid>`
  → `msIdentifier`, `history/origin/origDate[@from,@to,@evidence]`, `physDesc/decoDesc/decoNote[@type,@subtype]`,
  `facsimile/graphic[@url]`, etc.
- Human page: `https://manus.iccu.sbn.it/risultati-ricerca-manoscritti/-/manus-search/detail/<bid>`
- Permalink: `https://manus.iccu.sbn.it/cnmd/<CNMD>`

## 4. Rate limiting
No `Retry-After` or rate-limit headers were observed. The harvester runs at most 3–4 concurrent
requests with 0.3–0.5 s spacing per worker, and backs off exponentially on 429/5xx, honouring `Retry-After` if present.
