"""Data-explorer fetcher — public dataset pages, dataset sheets and themes.

Fonte unica: ``catalog/editorial-manifest.json`` di ``data-explorer``, il
contratto editoriale versionato (pagine, schede e temi) generato da
``scripts/build_editorial_manifest.py``. Una sola fetch sostituisce le letture
dei file legacy di data-explorer.

Il manifest è obbligatorio: se manca o non è valido il fetcher solleva
``ExplorerManifestError`` con il motivo, e la build fallisce invece di
degradare in silenzio. Un secondo tentativo copre gli errori di rete
transitori (il backoff HTTP resta in ``lab-connectors``).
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
# Un retry per errori di rete transitori: 2 tentativi totali.
_MANIFEST_FETCH_ATTEMPTS = 2


@dataclass
class ExplorerTheme:
    """Editorial theme from the data-explorer editorial manifest."""

    slug: str
    name: str
    description: str = ""
    icon: str = ""
    categories: list[str] = field(default_factory=list)


class ExplorerManifestError(RuntimeError):
    """Manifest editoriale di data-explorer assente o non valido."""


class ExplorerFetcher:
    """Fetch data-explorer pages, sheets and themes from the editorial manifest."""

    def __init__(self, collector: GitHubCollector):
        self.collector = collector
        self._analyses: list[Analysis] | None = None
        self._themes: list[ExplorerTheme] | None = None
        self._schede: set[str] | None = None
        self._manifest: dict[str, Any] | None = None
        self._manifest_error: str | None = None

    def _load_manifest(self) -> dict[str, Any]:
        """Carica ``catalog/editorial-manifest.json`` (una sola fetch).

        Solleva ``ExplorerManifestError`` se il manifest è assente o non valido:
        non esiste una lettura alternativa dei file.
        """
        if self._manifest is not None:
            return self._manifest
        if self._manifest_error is not None:
            raise ExplorerManifestError(self._manifest_error)

        key = f"{_EXPLORER_REPO}:{_MANIFEST_PATH}"
        raw: str | None = None
        for attempt in range(_MANIFEST_FETCH_ATTEMPTS):
            raw = self.collector.get_raw_file(_EXPLORER_REPO, _MANIFEST_PATH)
            if raw is not None:
                if attempt:
                    errors = getattr(self.collector, "fetch_errors", None)
                    if isinstance(errors, dict):
                        errors.pop(key, None)
                break

        if raw is None:
            errors = getattr(self.collector, "fetch_errors", None)
            detail = errors.get(key) if isinstance(errors, dict) else None
            message = (
                f"editorial-manifest assente in {_EXPLORER_REPO}: "
                f"{_MANIFEST_PATH} non leggibile" + (f" ({detail})" if detail else "")
            )
            self._manifest_error = message
            raise ExplorerManifestError(message)

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            message = (
                f"editorial-manifest non è JSON valido in {_EXPLORER_REPO} "
                f"({_MANIFEST_PATH}): {exc.msg} (riga {exc.lineno})"
            )
            self._manifest_error = message
            raise ExplorerManifestError(message) from exc

        problem = _manifest_problem(data)
        if problem:
            message = (
                f"editorial-manifest non valido in {_EXPLORER_REPO} ({_MANIFEST_PATH}): {problem}"
            )
            self._manifest_error = message
            raise ExplorerManifestError(message)

        self._manifest = data
        return data

    def fetch_analyses(self) -> list[Analysis]:
        """Pagine pubbliche dal manifest editoriale (lista ``pages``)."""
        if self._analyses is not None:
            return self._analyses
        manifest = self._load_manifest()
        self._analyses = [_analysis_from_page(page) for page in manifest["pages"]]
        return self._analyses

    def fetch_schede(self) -> set[str]:
        """Slug dei dataset con una scheda pubblica (lista ``cards`` del manifest)."""
        if self._schede is not None:
            return self._schede
        manifest = self._load_manifest()
        self._schede = {str(card["dataset"]) for card in manifest["cards"]}
        return self._schede

    def fetch_themes(self) -> list[ExplorerTheme]:
        """Temi editoriali dal manifest editoriale (lista ``themes``)."""
        if self._themes is not None:
            return self._themes
        manifest = self._load_manifest()
        self._themes = _themes_from_items(manifest["themes"])
        return self._themes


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
        path=f"src/dataset/{url_slug}.md" if url_slug else "",
        status=str(page.get("status") or "active"),
        description=str(page.get("description") or ""),
        source=str(page.get("source") or ""),
        period=page.get("period") or None,
    )


def _themes_from_items(items: list[Any]) -> list[ExplorerTheme]:
    """``ExplorerTheme`` da una lista di dict (manifest editoriale)."""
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
