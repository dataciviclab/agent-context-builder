"""Data-explorer fetcher — public dataset pages + editorial themes.

The public analysis/dataset pages live in ``data-explorer``:

- ``catalog/editorial-manifest.json`` — contratto editoriale versionato
  (pagine, schede, temi) generato da ``scripts/build_editorial_manifest.py``.
  Una sola fetch sostituisce le 51 letture dei file sotto.
- ``src/dataset/*.md`` — dataset pages with YAML frontmatter
  (``title``, ``description``, ``dataset_slug``, ``source``, ``period``,
  ``data_driven``). Discovered via file listing (no manual registry).
- ``catalog/cards/*.yml`` — schede dataset: una pagina pubblica per dataset
  (``/schede/{slug}``). Ogni card dichiara ``dataset:`` come prima chiave.
- ``catalog/themes.json`` — editorial themes mapping ``categories[]`` to
  domain slugs. Single source of truth for the Lab navigation domains.

Il manifest è la via primaria; i file restano come fallback finché data-explorer
non lo pubblica su ``main`` (fase 2 di dataciviclab/data-explorer#338). Se il
manifest manca o non è valido, il fetcher usa i file e registra un warning in
``manifest_warning()``, che il renderer mette in ``checks``.

Replaces the removed ``dataciviclab/analisi/`` directory.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from ..github import GitHubCollector
from ..signals import Analysis

_EXPLORER_REPO = "data-explorer"
_MANIFEST_PATH = "catalog/editorial-manifest.json"
_MANIFEST_SCHEMA_VERSION = 1
_DATASET_DIR = "src/dataset"
_CARDS_DIR = "catalog/cards"
_THEMES_PATH = "catalog/themes.json"
_PAGE_SUFFIX = ".md"
_CARD_SUFFIX = ".yml"


@dataclass
class ExplorerTheme:
    """Editorial theme from data-explorer catalog/themes.json."""

    slug: str
    name: str
    description: str = ""
    icon: str = ""
    categories: list[str] = field(default_factory=list)


class ExplorerFetcher:
    """Fetch data-explorer pages and themes via GitHub raw/contents."""

    def __init__(self, collector: GitHubCollector):
        self.collector = collector
        self._analyses: list[Analysis] | None = None
        self._themes: list[ExplorerTheme] | None = None
        self._schede: set[str] | None = None
        self._manifest: dict[str, Any] | None = None
        self._manifest_checked = False
        self._manifest_warning: str | None = None

    def manifest_warning(self) -> str | None:
        """Warning sul contratto editoriale, o ``None`` se il manifest è usato.

        Il renderer lo aggiunge a ``checks``: un artifact vecchio o assente non
        deve degradare in silenzio la navigazione.
        """
        self._load_manifest()
        return self._manifest_warning

    def _load_manifest(self) -> dict[str, Any] | None:
        """Carica ``catalog/editorial-manifest.json`` (una sola fetch).

        Ritorna ``None`` se assente o non valido: i metodi ``fetch_*`` cadono
        allora sui file, e ``manifest_warning()`` spiega perché.
        """
        if self._manifest_checked:
            return self._manifest
        self._manifest_checked = True

        raw = self.collector.get_raw_file(_EXPLORER_REPO, _MANIFEST_PATH)
        if not isinstance(raw, str):
            self._manifest_warning = (
                "editorial-manifest assente in data-explorer: fallback su "
                "src/dataset/, catalog/cards/ e catalog/themes.json"
            )
            return None
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            self._manifest_warning = "editorial-manifest non è JSON valido: fallback sui file"
            return None

        problem = _manifest_problem(data)
        if problem:
            self._manifest_warning = f"editorial-manifest non valido ({problem}): fallback sui file"
            return None

        self._manifest = data
        return data

    def fetch_analyses(self) -> list[Analysis]:
        """Parse dataset pages from ``data-explorer/src/dataset/*.md``.

        Each page becomes an :class:`Analysis` linked to its dataset via
        frontmatter ``dataset_slug``. Pages without a slug are skipped.
        """
        if self._analyses is not None:
            return self._analyses

        manifest = self._load_manifest()
        if manifest is not None:
            self._analyses = [_analysis_from_page(page) for page in manifest["pages"]]
            return self._analyses

        files = self.collector.list_files(_EXPLORER_REPO, _DATASET_DIR, suffix=_PAGE_SUFFIX)
        analyses: list[Analysis] = []
        if files:
            for filename in files:
                if filename.startswith("TEMPLATE"):
                    continue
                slug = (
                    filename[: -len(_PAGE_SUFFIX)] if filename.endswith(_PAGE_SUFFIX) else filename
                )
                raw = self.collector.get_raw_file(_EXPLORER_REPO, f"{_DATASET_DIR}/{filename}")
                if raw is None:
                    analyses.append(
                        Analysis(
                            slug=slug,
                            name=slug,
                            datasets=[slug.replace("-", "_")],
                            path=f"{_DATASET_DIR}/{filename}",
                            status="published",
                        )
                    )
                    continue

                frontmatter = _parse_frontmatter(raw)
                datasets = _resolve_datasets(frontmatter, slug)
                if not datasets:
                    continue
                name = frontmatter.get("title") or slug
                status = _resolve_status(frontmatter)
                analyses.append(
                    Analysis(
                        slug=slug,
                        name=name,
                        datasets=datasets,
                        path=f"{_DATASET_DIR}/{filename}",
                        status=status,
                        description=frontmatter.get("description", ""),
                        source=frontmatter.get("source", ""),
                        period=frontmatter.get("period"),
                    )
                )

        self._analyses = analyses
        return analyses

    def fetch_schede(self) -> set[str]:
        """Slug dei dataset con una scheda pubblica (``catalog/cards/*.yml``).

        Le schede sono la seconda superficie pubblica di data-explorer
        (``/schede/{slug}``): un dataset può essere pubblicato senza una
        pagina ``src/dataset/`` (es. ``istat_pil_territoriale``). Il contratto
        letto qui è la chiave ``dataset:`` della card.
        """
        if self._schede is not None:
            return self._schede

        manifest = self._load_manifest()
        if manifest is not None:
            self._schede = {str(card["dataset"]) for card in manifest["cards"]}
            return self._schede

        files = self.collector.list_files(_EXPLORER_REPO, _CARDS_DIR, suffix=_CARD_SUFFIX)
        schede: set[str] = set()
        for filename in files or []:
            raw = self.collector.get_raw_file(_EXPLORER_REPO, f"{_CARDS_DIR}/{filename}")
            if not raw:
                continue
            slug = _card_dataset(raw)
            if slug:
                schede.add(slug)
        self._schede = schede
        return schede

    def fetch_themes(self) -> list[ExplorerTheme]:
        """Parse ``catalog/themes.json`` from data-explorer."""
        if self._themes is not None:
            return self._themes

        manifest = self._load_manifest()
        if manifest is not None:
            self._themes = _themes_from_items(manifest["themes"])
            return self._themes

        raw = self.collector.get_raw_file(_EXPLORER_REPO, _THEMES_PATH)
        themes = _parse_themes(raw) if raw else []
        self._themes = themes
        return themes


def _manifest_problem(data: Any) -> str | None:
    """Validazione difensiva del manifest: ``None`` se usabile.

    Non è un JSON Schema completo: ACB non riscarica lo schema di DE (sarebbe
    un secondo contratto). Controlla solo ciò che usa.
    """
    if not isinstance(data, dict):
        return "root non è un oggetto"
    if data.get("schema_version") != _MANIFEST_SCHEMA_VERSION:
        return f"schema_version {data.get('schema_version')!r} non supportata"
    for key in ("themes", "cards", "pages"):
        if not isinstance(data.get(key), list):
            return f"`{key}` non è una lista"
    for page in data["pages"]:
        if not isinstance(page, dict) or not page.get("slug"):
            return "pagina senza slug"
        datasets = page.get("datasets")
        if not isinstance(datasets, list) or any(not isinstance(d, str) for d in datasets):
            return f"pagina {page['slug']} senza lista `datasets`"
    for card in data["cards"]:
        if not isinstance(card, dict) or not card.get("dataset"):
            return "scheda senza `dataset`"
    for theme in data["themes"]:
        if not isinstance(theme, dict) or not theme.get("slug"):
            return "tema senza slug"
    return None


def _analysis_from_page(page: dict[str, Any]) -> Analysis:
    """``Analysis`` da una pagina del manifest editoriale."""
    slug = str(page["slug"])
    url_slug = str(page.get("url_slug") or slug)
    return Analysis(
        slug=slug,
        name=str(page.get("title") or slug),
        datasets=[str(ds) for ds in page["datasets"]],
        path=f"{_DATASET_DIR}/{url_slug}{_PAGE_SUFFIX}" if url_slug else "",
        status=str(page.get("status") or "active"),
        description=str(page.get("description") or ""),
        source=str(page.get("source") or ""),
        period=page.get("period") or None,
    )


def _themes_from_items(items: list[Any]) -> list[ExplorerTheme]:
    """``ExplorerTheme`` da una lista di dict (manifest o ``themes.json``)."""
    themes: list[ExplorerTheme] = []
    for item in items:
        if not isinstance(item, dict) or not item.get("slug"):
            continue
        themes.append(
            ExplorerTheme(
                slug=str(item["slug"]),
                name=str(item.get("name") or item["slug"]),
                description=str(item.get("description") or ""),
                icon=str(item.get("icon") or ""),
                categories=[str(c) for c in (item.get("categories") or [])],
            )
        )
    return themes


def _card_dataset(raw: str) -> str:
    """Slug del dataset da una card: ``dataset:`` a livello top (dovunque).

    Il produttore (``build_cards.py``) e il validatore dell'Explorer leggono il
    file con ``yaml.safe_load``: la posizione della chiave non conta. Qui si
    accetta ``dataset:`` su qualunque riga non indentata (le chiavi annidate
    sotto ``blocks:`` sono indentate), così una card con ``title:`` prima di
    ``dataset:`` non diventa invisibile.
    """
    for line in raw.splitlines():
        if line.startswith("dataset:"):
            key, _, value = line.partition(":")
            if key.strip() == "dataset":
                return _strip_yaml_quotes(value.strip())
    return ""


def _parse_frontmatter(raw: str) -> dict[str, Any]:
    """Parse simple YAML-like frontmatter (key: value per line)."""
    result: dict[str, Any] = {}
    lines = raw.splitlines()
    in_frontmatter = False
    for line in lines:
        stripped = line.strip()
        if stripped == "---":
            if not in_frontmatter:
                in_frontmatter = True
                continue
            break
        if not in_frontmatter or ":" not in stripped:
            continue
        key, _, value = stripped.partition(":")
        result[key.strip()] = _strip_yaml_quotes(value.strip())
    return result


def _strip_yaml_quotes(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def _resolve_datasets(frontmatter: dict[str, Any], slug: str) -> list[str]:
    explicit = frontmatter.get("dataset_slug")
    if explicit:
        return [str(explicit)]
    return [slug.replace("-", "_")]


def _resolve_status(frontmatter: dict[str, Any]) -> str:
    status = frontmatter.get("status")
    if status:
        return str(status)
    data_driven = str(frontmatter.get("data_driven", "")).lower()
    return "published" if data_driven == "true" else "active"


def _parse_themes(raw: str) -> list[ExplorerTheme]:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    themes_raw = data.get("temi") or data.get("themes") or []
    return _themes_from_items(themes_raw)
