# topic_index.json — Schema v8

Pubblicato su branch `context`. Consumato da `data-explorer`, `lab-dashboard` e agenti MCP.
Il contratto machine-readable è in
`src/agent_context_builder/schemas/topic_index.schema.json`; questo documento è la guida umana.

v8 allinea il catalogo al **registry v2** dei repo: `published` derivato dalle pagine
Explorer, `partitions`/`last_run` per dataset, `clean_rows` = somma delle partizioni,
`checks` a livello root. La navigazione (domains, repo cards, reverse index) è quella di v7.

## `schema_version` resta 8

L'aggiunta di `sources`/`sources_generated_at` e `usage` è **additiva e non bumpa la
versione**, di proposito. I consumer leggono `schema_version` e ignorano i campi che
non conoscono; un bump non annunciato non rompe un consumatore in modo visibile, gli
toglie i dati in silenzio. Si bumpa solo per un cambio di forma dei campi esistenti
(`datasets`, `repos`, `by_slug`), non per un blocco nuovo.

`sources` e `usage` **non sono in `required`**: un v8 prodotto prima di #108/#109
resta valido; il build li scrive sempre, ma il contratto non li impone ai lettori.

## `sources` — stato osservato delle fonti (additivo)

Mappa `source_id → stato`, letta da `sources_dashboard.json` di source-observatory.
Blocco **opzionale nello schema** (additivo): il build lo scrive sempre, ma un v8
prodotto prima di #108 resta valido.
Serve a rispondere alle domande di explorer e MCP senza andare su SO: la fonte è
viva (`verdict`, `freshness_hours`), quanto è stata verificata
(`coverage_probed_pct`, `groups_probed`/`groups_total`), da dove si accede
(`protocol`, `base_url`), cosa dipende da lei (`usage[source_id].n_datasets`), quanto è
vecchio l'inventario (`last_inventory`).

**`freshness_hours` è l'età dell'osservazione, non la freschezza del dato.** È
`now - last_inventory`, cioè le ore dall'ultimo inventario **riuscito** per quella
fonte (in SO: `last_successful_fetch = captured_at` delle righe, poi
`max()` in `report.py`; quando l'inventario fallisce le righe conservano il
timestamp dell'ultimo successo). Non usa la data di aggiornamento dichiarata dal
portale. Esempio reale: `openbdap` ha `freshness_hours: 77.9` con `last_inventory:
2026-11-30`, ed è il motivo del verdict `STALE`; `aci` ha `0.1` perché è stata
inventariata nel run corrente.

**`null` ha tre cause diverse**, e il contratto non le distingue: (1) fonte
radar-only, senza inventario (`inps`); (2) inventario presente ma età del dato non
dichiarata dalla fonte — in SO è `freshness_basis: "run_time"` e il verdict porta
il trigger `freshness_unknown` (`docs/runbook.md`); (3) inventario vuoto, nessuna
riga da datare. Un `null` non significa «fonte mai inventariata»: `freshness_basis`
non è esposto, quindi per distinguere serve il report per fonte di SO.

**`base_url`, `portal_url` e i campi licenza sono pubblicati da SO.** Servono alla
scheda fonte: link alla fonte, link alla licenza, etichetta leggibile.

- `base_url` è l'**endpoint usato per l'accesso/probe** (per le fonti CKAN è
  `.../api/3/action/package_list?limit=1`): serve a un agente, non a un umano.
- `portal_url` è l'**URL umano** della fonte, derivato da SO con `_human_url()`:
  `html_portal.area_pages[0]`, altrimenti `base_url`, normalizzati (via
  `/api/3/action/`, via `/api/`, via query string → origine del sito). Sul registry
  reale: 19/41 radice del portale CKAN, 2 origine (`inps`, `mef_finanze`), 3 da
  `area_pages`, 17 identici a `base_url` — 24/41 diversi. È questo che va linkato
  in una scheda.
- `license` + `license_status` + `license_title` + `license_url` +
  `license_attribution`: `license` è l'identificatore (`cc-by-4.0`, `iodl-2.0`,
  `eu-reuse-2011-833`, …), gli altri sono l'etichetta leggibile, la pagina della
  licenza e il testo di citazione quando la fonte lo richiede.
  `license_status` vale `declared` (una licenza unica), `mixed` (la fonte ne
  dichiara più d'una) o `unknown` (non dichiarata / non verificabile).
- `licenses[]`: presente **solo** per `mixed`, con una voce per licenza
  (`id`, `title`, `url`, `items`) ordinata per numero di item. Con
  `license_status: "mixed"` il campo `license` è `null`: non esiste un valore
  unico, e sceglierne uno sarebbe una nostra decisione, non della fonte.

**`license: null` va letto sempre insieme a `license_status`:**

| `license_status` | `license` | `licenses` | Significato |
|---|---|---|---|
| `declared` | id | assente | una sola licenza: titolo e URL sono valorizzati |
| `mixed` | `null` | ≥ 2 voci | la fonte dichiara più licenze: nessun valore unico esiste |
| `unknown` | `null` | assente | non dichiarata, oppure non verificabile |

`license: null` non significa mai «pubblico dominio» né «senza licenza». Con
`unknown` la licenza non è dichiarata a monte o non è verificabile; con `mixed`
la fonte dichiara più licenze, elencate in `licenses[]`, e non esiste un valore
unico. La scheda deve dire «non dichiarata a monte» per `unknown` e «licenze
diverse» per `mixed`.

Le metriche interne di SO (`avg_readiness`, `verdict_score`, `csv_count`,
`reachable`, `publisher`, `source_kind`, `observation_mode`, ...) **non** entrano
nel contratto: restano in `sources_dashboard.json` / nel report per fonte.
`source_kind`/`observation_mode` si aggiungeranno quando la riga dashboard di SO
li pubblicherà (oggi li ha solo il report). Se manca il dashboard, `sources` è `{}` e
`sources_generated_at` è `null` — il resto del topic_index resta valido.

## `usage` — aggregato d'uso calcolato da ACB (additivo)

Mappa `source_id → {n_datasets, n_published, tracked}`.
Blocco **opzionale nello schema** (additivo): il build lo scrive sempre, ma un v8
prodotto prima di #109 resta valido.

- `n_datasets`: numero di dataset in `datasets[source_id]`.
- `n_published`: quanti hanno `published: true`.
- `tracked`: `true` se la fonte ha una scheda in `sources` (metadati SO);
  `false` per i `source_id` del catalogo non presenti nel registry SO.

È calcolato da ACB dai propri `datasets`. **Non** viene letto da
`sources_dashboard.datasets_in_use` di SO: quel campo è stato rimosso dal contratto
per evitare il ciclo ACB → SO → ACB. Chi vuole il conteggio usa `usage`; chi vuole
la lista usa `datasets[source_id]`.

Copre tutti i `source_id` del catalogo e le fonti di `sources` anche senza dataset
(`n_datasets: 0`): `tracked` rende esplicito il buco (41 fonti note su 78 `source_id`
al 2026-12-04).

`tracked` riflette `sources` (la riga del dashboard SO), non `sources_registry.yaml`:
una fonte presente nel registry ma senza riga dashboard resta `tracked: false`
finché SO non la pubblica. Al 2026-12-04 `eurostat` è in questo caso (58 dataset).

## `marts` — vista di query dei mart (additivo)

Mappa `slug (dataset__table) → {dataset, table, layout, primary_key?, location?}`.
Blocco **opzionale nello schema** (additivo): un v8 senza `marts` è un artefatto
vecchio; `{}` significa nessun mart noto.

- `location`: già risolta da `lab-connectors` alla parse del registry v2 (sintesi
  del contratto `gcs`); i consumer non ricostruiscono path.
- `primary_key`: il **grano** dichiarato nel registry (lista di colonne), proiettato
  così com'è e **omesso se vuoto** (dichiarato su 977/1.254 registry locali al
  2026-12-15). Nessun rename in `grain`.
- `table`: uguale al suffisso dello slug dopo `__` (0 mismatch su 1.254 mart),
  esposto per evitare lo split a ogni consumer.
- `year` **non è esposto**: nel registry esiste solo per `layout="year"` (mart
  mono-anno) e non è l'anno di copertura; chi serve `snapshot_year` lo deriva dal
  path (`location`), come già fa dcl-mcp.
- `checks` include la reconciliation con `mart_refs` (`mart_ref_orphan`,
  `mart_without_dataset`, `mart_without_location`, `mart_slug_duplicate`), sempre
  come warning.

## Struttura

```json
{
  "schema_version": 8,
  "generated_at": "2026-10-07T04:40:00",
  "repos": {
    "rifiuti-urbani": {
      "description": "...",
      "url": "https://github.com/dataciviclab/rifiuti-urbani",
      "role": "dati",
      "domain": "territorio-ambiente",
      "n_datasets": 16,
      "n_published": 4,
      "sources": ["ispra"]
    }
  },
  "sources": {
    "anac": {
      "name": "ANAC — Open Data",
      "protocol": "ckan",
      "base_url": "https://dati.anticorruzione.it/opendata/api/3/action/package_list?limit=1",
      "portal_url": "https://dati.anticorruzione.it/opendata",
      "license": null,
      "license_status": "mixed",
      "license_title": null,
      "license_url": null,
      "license_attribution": null,
      "licenses": [
        {"id": "cc-by-sa-4.0", "title": "Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)",
         "url": "https://creativecommons.org/licenses/by-sa/4.0/", "items": 61},
        {"id": "cc-by-4.0", "title": "Creative Commons Attribution 4.0 International (CC BY 4.0)",
         "url": "https://creativecommons.org/licenses/by/4.0/", "items": 9}
      ],
      "verdict": "STABLE",
      "freshness_hours": 17.0,
      "coverage_probed_pct": 97.9,
      "coverage_status": "partial",
      "groups_probed": 47,
      "groups_total": 48,
      "last_inventory": "2026-12-03T17:56:10+00:00"
    },
    "agcm": {
      "name": "AGCM — Open Data",
      "protocol": "ckan",
      "base_url": "https://dati.agcm.it/api/3/action/package_list?limit=1",
      "portal_url": "https://dati.agcm.it",
      "license": "cc-by-4.0",
      "license_status": "declared",
      "license_title": "Creative Commons Attribution 4.0 International (CC BY 4.0)",
      "license_url": "https://creativecommons.org/licenses/by/4.0/",
      "license_attribution": null,
      "verdict": "INVENTORY_CHANGED",
      "freshness_hours": 0.1,
      "coverage_probed_pct": 0.5,
      "coverage_status": "partial",
      "groups_probed": 5,
      "groups_total": 1086,
      "last_inventory": "2026-12-03T19:46:19+00:00"
    }
  },
  "sources_generated_at": "2026-12-03T19:53:34+00:00",
  "usage": {
    "anac": {"n_datasets": 15, "n_published": 2, "tracked": true},
    "ade": {"n_datasets": 1, "n_published": 0, "tracked": false}
  },
  "datasets": {
    "ispra": [
      {
        "slug": "ispra_ru_base",
        "url_slug": "ispra-ru-base",
        "name": "Rifiuti Urbani",
        "description": "...",
        "source": "ISPRA",
        "source_id": "ispra",
        "period": {"start": 2006, "end": 2024},
        "published": true,
        "tags": ["ambiente"],
        "category": "ambiente",
        "registry_source": "rifiuti-urbani",
        "partitions": {"2023": 1200, "2024": 1234},
        "last_run": {"at": "2026-11-17T17:01:24Z", "year": 2024, "status": "SUCCESS"},
        "clean_rows": 2434,
        "location": {"type": "gcs", "path": "gs://...", "multi_file": true},
        "columns": [{"name": "anno", "type": "INTEGER", "role": "dimension", "semantic_type": "", "description": "..."}]
      }
    ]
  },
  "domains": [
    {
      "slug": "territorio-ambiente",
      "name": "Territorio e ambiente",
      "description": "...",
      "icon": "🌍",
      "categories": ["ambiente", "energia", "trasporti"],
      "repos": ["rifiuti-urbani"],
      "datasets": ["ispra_ru_base"],
      "dataset_count": 1
    }
  ],
  "explorer_themes": [
    {"slug": "territorio-ambiente", "name": "Territorio e ambiente", "datasets": ["ispra_ru_base"]}
  ],
  "operational_topics": {
    "pipeline": {"summary": "...", "repos": ["toolkit"], "next": "..."}
  },
  "analyses": [
    {
      "slug": "rifiuti-urbani",
      "name": "Rifiuti urbani",
      "datasets": ["ispra_ru_base"],
      "status": "published",
      "description": "...",
      "source": "ISPRA",
      "period": "2020-2024"
    }
  ],
  "analyses_by_dataset": {"ispra_ru_base": ["rifiuti-urbani"]},
  "checks": [],
  "by_repo": {"rifiuti-urbani": ["ispra_ru_base"]},
  "by_domain": {"territorio-ambiente": ["ispra_ru_base"]},
  "by_slug": {
    "ispra_ru_base": {
      "name": "Rifiuti Urbani",
      "published": true,
      "source_id": "ispra",
      "registry_source": "rifiuti-urbani",
      "domain": "territorio-ambiente",
      "category": "ambiente"
    }
  }
}
```

## Gerarchia di navigazione

```
domain (tema editoriale da data-explorer/catalog/themes.json)
  └── repo (unità ownership — registry_source)
        └── source (fonte esterna — source_id)
              └── dataset (artefatto)
                    └── analysis / signal
```

## Campi v8

| Campo | Tipo | Descrizione |
|---|---|---|
| `schema_version` | int | Sempre `8` |
| `repos.*.role` | string | `dati` \| `infra` \| `editoriale` \| `osservatorio` |
| `repos.*.domain` | string\|null | Domain primario (categoria più frequente dei suoi dataset) |
| `repos.*.n_datasets` | int | Conteggio dataset del repo |
| `repos.*.n_published` | int | Conteggio dataset con pagina Explorer (`published`) |
| `repos.*.sources` | list[string] | source_id distinti |
| `domains[]` | list | Temi editoriali con repos/datasets collegati |
| `explorer_themes[]` | list | Temi compatti per lab-dashboard Grafo (`slug`, `name`, `datasets`) |
| `analyses[]` | list | Pagine pubbliche da `data-explorer/src/dataset/*.md` |
| `by_repo` | object | slug repo → dataset slugs |
| `by_domain` | object | slug domain → dataset slugs |
| `by_slug` | object | dataset slug → card di navigazione |
| `sources_generated_at` | string\|null | `generated_at` di `sources_dashboard.json`; `null` se il dashboard manca |
| `usage` | object | `source_id → {n_datasets, n_published, tracked}`; aggregato ACB, non letto da SO |
| `usage.*.tracked` | bool | la fonte ha una scheda in `sources` (metadati SO) |
| `marts.*` | object | `dataset`, `table`, `layout`, `primary_key` (se dichiarato), `location` (risolta da LC); vista di query, non il registry |
| `checks[]` | list | Anomalie di struttura dai registry (`repo`, `id`, `status`, `detail`, `action`) più i check cross-repo; vuoto = tutto a posto. `duplicate_slug` segnala uno slug definito in 2+ repo: `by_slug` ne tiene uno solo, gli altri non sono raggiungibili |
| `datasets.*.published` | bool | Il dataset ha una pagina Explorer (`analyses_by_dataset`), non un campo editoriale del repo |
| `datasets.*.partitions` | object | Partizione pubblicata → righe clean (assente per mart-only / non rieseguiti) |
| `datasets.*.last_run` | object | `{at, year, status}` dell'esecuzione più recente su tutte le partizioni |
| `datasets.*.clean_rows` | int | Somma delle righe clean delle partizioni |

## Backward compatibility

- `datasets` resta **raggruppato per source_id** con gli stessi campi di v7 (`registry_source`, `location`, `columns`, …) — `location` continua a essere materializzata per i consumer. `stage` non c'è più: usare `published`.
- I repo non ancora migrati a registry v2 restano letti: `last_run` e `clean_rows` arrivano dai `signals` v1.
- `repos` mantiene `description` e `url`; i campi nuovi sono aggiuntivi.
- `sources` non contiene più `datasets_in_use`: usare `usage` o contare `datasets[source_id]`.
- `usage` è additivo e non richiede un bump di `schema_version`.
- `explorer_themes` è il formato atteso da `lab-dashboard/pages/08_Grafo.py`.

## Fonti upstream

| Sezione | Fonte |
|---|---|
| `datasets`, `repos` (base) | `registry/registry.json` di ogni repo config |
| `domains`, `explorer_themes` | `data-explorer/catalog/themes.json` |
| `analyses` | `data-explorer/src/dataset/*.md` (frontmatter YAML) |
| `role` repo | mapping statico in `navigation.py` (AGENTS.md §2) |
