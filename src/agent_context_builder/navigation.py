"""Navigation graph builders for topic_index.json (schema v8).

Pure functions: no I/O. Input is the flat dataset list + themes + repo info;
output are the navigation sections consumed by dashboards and by the
dcl-mcp server (query-side: search/lab_map/explore — migrated to
dataciviclab/dcl-mcp with the MCP server).

Hierarchy:

    domain (editorial theme)
      └── repo (ownership unit)
            └── source (external origin)
                  └── dataset (artifact)
                        └── analysis / signal
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from lab_connectors.registry.models import Mart

from .sources.explorer import ExplorerTheme

# Repo roles (AGENTS.md §2 map). Everything else defaults to "dati".
REPO_ROLES: dict[str, str] = {
    "toolkit": "infra",
    "lab-connectors": "infra",
    "dataset-incubator": "infra",
    "agent-context-builder": "infra",
    "lab-ops": "infra",
    "lab-dashboard": "infra",
    "source-observatory": "osservatorio",
    "data-explorer": "editoriale",
    "dataciviclab": "editoriale",
}

_DEFAULT_ROLE = "dati"


def category_to_domain(themes: list[ExplorerTheme]) -> dict[str, str]:
    """Map dataset ``category`` → domain slug from editorial themes."""
    mapping: dict[str, str] = {}
    for theme in themes:
        for cat in theme.categories:
            mapping[cat] = theme.slug
    return mapping


def dataset_domain(category: str | None, cat_map: dict[str, str]) -> str | None:
    if not category:
        return None
    return cat_map.get(category)


def build_domains(
    themes: list[ExplorerTheme],
    flat_datasets: list[dict[str, Any]],
    cat_map: dict[str, str],
) -> list[dict[str, Any]]:
    """Build domains[] with linked repos and dataset counts."""
    ds_by_domain: dict[str, list[str]] = defaultdict(list)
    repos_by_domain: dict[str, set[str]] = defaultdict(set)
    seen_by_domain: dict[str, set[str]] = defaultdict(set)
    for ds in flat_datasets:
        domain = dataset_domain(ds.get("category"), cat_map)
        if not domain:
            continue
        slug = ds["slug"]
        if slug not in seen_by_domain[domain]:
            seen_by_domain[domain].add(slug)
            ds_by_domain[domain].append(slug)
        repo = ds.get("registry_source") or ""
        if repo:
            repos_by_domain[domain].add(repo)

    domains: list[dict[str, Any]] = []
    for theme in themes:
        domains.append(
            {
                "slug": theme.slug,
                "name": theme.name,
                "description": theme.description,
                "icon": theme.icon,
                "categories": theme.categories,
                "repos": sorted(repos_by_domain.get(theme.slug, [])),
                "datasets": sorted(ds_by_domain.get(theme.slug, [])),
                "dataset_count": len(ds_by_domain.get(theme.slug, [])),
            }
        )
    return domains


def build_explorer_themes(
    themes: list[ExplorerTheme],
    flat_datasets: list[dict[str, Any]],
    cat_map: dict[str, str],
) -> list[dict[str, Any]]:
    """Compact themes for lab-dashboard Grafo (slug, name, datasets)."""
    ds_by_domain: dict[str, list[str]] = defaultdict(list)
    seen_by_domain: dict[str, set[str]] = defaultdict(set)
    for ds in flat_datasets:
        domain = dataset_domain(ds.get("category"), cat_map)
        if not domain:
            continue
        slug = ds["slug"]
        if slug not in seen_by_domain[domain]:
            seen_by_domain[domain].add(slug)
            ds_by_domain[domain].append(slug)
    result: list[dict[str, Any]] = []
    for theme in themes:
        result.append(
            {
                "slug": theme.slug,
                "name": theme.name,
                "datasets": sorted(ds_by_domain.get(theme.slug, [])),
            }
        )
    return result


def build_repo_cards(
    repos_info: dict[str, Any],
    flat_datasets: list[dict[str, Any]],
    cat_map: dict[str, str],
    config_repos: list[str] | None = None,
) -> dict[str, dict[str, Any]]:
    """Enrich repos section: role, domain, counts, sources."""
    by_repo: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for ds in flat_datasets:
        repo = ds.get("registry_source") or ""
        if repo:
            by_repo[repo].append(ds)

    names: list[str] = []
    seen: set[str] = set()
    for name in list(config_repos or []) + list(repos_info.keys()) + list(by_repo.keys()):
        if name and name not in seen:
            seen.add(name)
            names.append(name)

    cards: dict[str, dict[str, Any]] = {}
    for name in names:
        info = repos_info.get(name)
        description = ""
        url = ""
        if info is not None:
            description = getattr(info, "description", "") or ""
            url = getattr(info, "url", "") or ""

        datasets = by_repo.get(name, [])
        n_published = sum(1 for d in datasets if d.get("published"))
        sources = sorted({d.get("source_id") or d.get("source") or "" for d in datasets} - {""})

        domain_counts: Counter[str] = Counter()
        for d in datasets:
            domain = dataset_domain(d.get("category"), cat_map)
            if domain:
                domain_counts[domain] += 1
        primary_domain = domain_counts.most_common(1)[0][0] if domain_counts else None

        cards[name] = {
            "description": description,
            "url": url,
            "role": REPO_ROLES.get(name, _DEFAULT_ROLE),
            "domain": primary_domain,
            "n_datasets": len(datasets),
            "n_published": n_published,
            "sources": sources,
        }
    return cards


def build_reverse_indexes(
    flat_datasets: list[dict[str, Any]],
    cat_map: dict[str, str],
) -> dict[str, Any]:
    """Precomputed lookups: by_repo, by_domain, by_slug."""
    by_repo: dict[str, list[str]] = defaultdict(list)
    by_domain: dict[str, list[str]] = defaultdict(list)
    seen_repo: dict[str, set[str]] = defaultdict(set)
    seen_domain: dict[str, set[str]] = defaultdict(set)
    by_slug: dict[str, dict[str, Any]] = {}

    for ds in flat_datasets:
        slug = ds["slug"]
        repo = ds.get("registry_source") or ""
        if repo and slug not in seen_repo[repo]:
            seen_repo[repo].add(slug)
            by_repo[repo].append(slug)
        domain = dataset_domain(ds.get("category"), cat_map)
        if domain and slug not in seen_domain[domain]:
            seen_domain[domain].add(slug)
            by_domain[domain].append(slug)
        by_slug[slug] = {
            "name": ds.get("name") or slug,
            "published": bool(ds.get("published")),
            "source_id": ds.get("source_id") or ds.get("source"),
            "registry_source": repo,
            "domain": domain,
            "category": ds.get("category"),
            # Discovery fields — kept in the projection so search works even
            # when only by_slug is present (backward-compatible additive).
            "tags": ds.get("tags"),
            "description": ds.get("description"),
        }

    return {
        "by_repo": {k: sorted(v) for k, v in sorted(by_repo.items())},
        "by_domain": {k: sorted(v) for k, v in sorted(by_domain.items())},
        "by_slug": by_slug,
    }


def build_marts_index(marts: list[Mart]) -> dict[str, dict[str, Any]]:
    """Vista di query dei mart: slug → dataset, table, layout, location e primary_key.

    La ``location`` è già risolta da ``lab_connectors`` alla parse del
    registry v2 (sintesi del contratto ``gcs``): qui non si ricostruisce
    nessun path. ``layout`` documenta come il mart è partizionato, ma i
    consumer non devono interpretarlo (niente parsing dei path).

    ``primary_key`` è il grano dichiarato nel registry: si proietta solo se
    presente. ``year`` resta fuori: nel registry esiste solo per
    ``layout="year"`` e vale per i mart mono-anno (non è un anno di
    copertura); chi serve ``snapshot_year`` lo deriva dal path.
    """
    index: dict[str, dict[str, Any]] = {}
    for mart in marts:
        if not mart.slug or mart.slug in index:
            continue
        table = mart.table or (mart.slug.split("__", 1)[1] if "__" in mart.slug else "")
        entry: dict[str, Any] = {"dataset": mart.dataset, "layout": mart.layout}
        if table:
            entry["table"] = table
        if mart.primary_key:
            entry["primary_key"] = [str(column) for column in mart.primary_key]
        if mart.location.path:
            entry["location"] = {
                "type": mart.location.type,
                "path": mart.location.path,
                "multi_file": mart.location.multi_file,
            }
        index[mart.slug] = entry
    return index


def marts_checks(
    datasets: list[Any],
    marts: list[Mart],
    slug_to_repo: dict[str, str],
) -> list[dict[str, Any]]:
    """Reconciliation ``mart_refs`` ↔ ``marts``: warning, mai errore fatale.

    Un ``mart_refs`` orfano o un mart senza dataset sono difetti di registry:
    il consumer non deve scoprirli a query time. Arrivano in ``checks`` con
    il repo di provenienza.
    """
    dataset_slugs = {ds.slug for ds in datasets}
    seen: dict[str, str] = {}
    checks: list[dict[str, Any]] = []

    for mart in marts:
        if not mart.slug:
            continue
        repo = slug_to_repo.get(mart.dataset, "")
        if mart.slug in seen:
            checks.append(
                {
                    "id": "mart_slug_duplicate",
                    "status": "warn",
                    "detail": (
                        f"il mart «{mart.slug}» è dichiarato in più repo "
                        f"({seen[mart.slug]}, {repo}): vince il primo in ordine di catalogo"
                    ),
                    "action": "consolida il mart in un repo o rinominalo",
                    "repo": seen[mart.slug],
                    "also_in": repo,
                }
            )
            continue
        seen[mart.slug] = repo
        if mart.dataset and mart.dataset not in dataset_slugs:
            checks.append(
                {
                    "id": "mart_without_dataset",
                    "status": "warn",
                    "detail": (
                        f"il mart «{mart.slug}» punta al dataset «{mart.dataset}», "
                        "assente dal catalogo"
                    ),
                    "action": "aggiungi il dataset al registry o rimuovi il mart",
                    "repo": repo,
                }
            )
        if not mart.location.path:
            checks.append(
                {
                    "id": "mart_without_location",
                    "status": "warn",
                    "detail": f"il mart «{mart.slug}» non ha una location GCS",
                    "action": "dichiara il contratto gcs del repo o ripubblica il mart",
                    "repo": repo,
                }
            )

    for ds in datasets:
        for ref in ds.mart_refs or []:
            if ref in seen:
                continue
            checks.append(
                {
                    "id": "mart_ref_orphan",
                    "status": "warn",
                    "detail": f"«{ds.slug}» dichiara il mart «{ref}», assente dal registry",
                    "action": "allinea mart_refs al registry o pubblica il mart",
                    "repo": slug_to_repo.get(ds.slug, ""),
                }
            )
    return checks


def build_usage(
    datasets_by_source: dict[str, list[dict[str, Any]]],
    tracked_sources: set[str],
) -> dict[str, dict[str, Any]]:
    """Aggregato d'uso per fonte, calcolato dal catalogo ACB.

    ``n_datasets`` conta le entry in ``datasets_by_source``; ``n_published``
    quelle con ``published``; ``tracked`` dice se la fonte ha una scheda in
    ``sources`` (metadati source-observatory). Non si legge da SO: il conteggio
    e' locale al catalogo e non deve tornare indietro dal dashboard SO.
    """
    usage: dict[str, dict[str, Any]] = {}
    for source_id in sorted(set(datasets_by_source) | tracked_sources):
        entries = datasets_by_source.get(source_id) or []
        usage[source_id] = {
            "n_datasets": len(entries),
            "n_published": sum(1 for ds in entries if ds.get("published")),
            "tracked": source_id in tracked_sources,
        }
    return usage
