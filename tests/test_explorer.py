"""Tests for sources/explorer.py — ExplorerFetcher (data-explorer pages + themes)."""

from __future__ import annotations

import json
from dataclasses import asdict
from unittest.mock import MagicMock

import pytest

from agent_context_builder.github import GitHubCollector
from agent_context_builder.sources.explorer import (
    ExplorerFetcher,
    _parse_frontmatter,
    _parse_themes,
    _resolve_datasets,
    _resolve_status,
)

pytestmark = pytest.mark.pure_unit


def _mock_collector(
    files: list[str] | None = None,
    raw_map: dict[str, str] | None = None,
) -> MagicMock:
    m = MagicMock(spec=GitHubCollector)
    m.list_files.return_value = files
    raw_map = raw_map or {}

    def _raw(repo, path, ref="main"):
        return raw_map.get(path)

    m.get_raw_file.side_effect = _raw
    m.fetch_errors = {}
    return m


# ── frontmatter helpers ─────────────────────────────────────────────────────


def test_parse_frontmatter_basic():
    raw = """---
title: Rifiuti urbani
description: Dati ISPRA
dataset_slug: ispra_ru_base
source: ISPRA
period: "2020-2024"
data_driven: true
---
# Page
"""
    fm = _parse_frontmatter(raw)
    assert fm["title"] == "Rifiuti urbani"
    assert fm["dataset_slug"] == "ispra_ru_base"
    assert fm["data_driven"] == "true"


def test_resolve_datasets_explicit_and_fallback():
    assert _resolve_datasets({"dataset_slug": "x_y"}, "page") == ["x_y"]
    assert _resolve_datasets({}, "my-page") == ["my_page"]


def test_resolve_status_from_frontmatter_and_data_driven():
    assert _resolve_status({"status": "active"}) == "active"
    assert _resolve_status({"data_driven": "true"}) == "published"
    assert _resolve_status({}) == "active"


def test_parse_themes_from_explorer_catalog():
    raw = """{
  "schema_version": 1,
  "temi": [
    {"slug": "ambiente-x", "name": "Ambiente", "categories": ["ambiente"], "icon": "x"}
  ]
}
"""
    themes = _parse_themes(raw)
    assert len(themes) == 1
    assert themes[0].slug == "ambiente-x"
    assert themes[0].categories == ["ambiente"]


def test_parse_themes_invalid_json_returns_empty():
    assert _parse_themes("not-json") == []


# ── fetch_analyses ──────────────────────────────────────────────────────────


@pytest.mark.contract
def test_fetch_analyses_from_dataset_pages():
    raw_map = {
        "src/dataset/rifiuti-urbani.md": """---
title: Rifiuti urbani
dataset_slug: ispra_ru_base
data_driven: true
source: ISPRA
---
""",
        "src/dataset/cinque-per-mille.md": """---
title: 5x1000
dataset_slug: ade_cinque_per_mille
data_driven: true
---
""",
    }
    collector = _mock_collector(files=["rifiuti-urbani.md", "cinque-per-mille.md"], raw_map=raw_map)
    analyses = ExplorerFetcher(collector).fetch_analyses()

    assert len(analyses) == 2
    by_slug = {a.slug: a for a in analyses}
    assert by_slug["rifiuti-urbani"].datasets == ["ispra_ru_base"]
    assert by_slug["rifiuti-urbani"].status == "published"
    assert by_slug["rifiuti-urbani"].source == "ISPRA"
    assert by_slug["cinque-per-mille"].datasets == ["ade_cinque_per_mille"]


@pytest.mark.contract
def test_fetch_analyses_listing_unavailable():
    collector = _mock_collector(files=None)
    assert ExplorerFetcher(collector).fetch_analyses() == []


@pytest.mark.contract
def test_fetch_analyses_page_unavailable_keeps_stub():
    collector = _mock_collector(files=["ghost.md"], raw_map={})
    analyses = ExplorerFetcher(collector).fetch_analyses()
    assert len(analyses) == 1
    assert analyses[0].slug == "ghost"
    assert analyses[0].datasets == ["ghost"]


@pytest.mark.contract
def test_fetch_analyses_caching():
    collector = _mock_collector(
        files=["a.md"],
        raw_map={"src/dataset/a.md": "---\ntitle: A\ndataset_slug: a\n---\n"},
    )
    fetcher = ExplorerFetcher(collector)
    first = fetcher.fetch_analyses()
    second = fetcher.fetch_analyses()
    assert len(first) == 1
    assert first is second
    assert collector.list_files.call_count == 1


# ── fetch_themes ────────────────────────────────────────────────────────────


@pytest.mark.contract
def test_fetch_themes_reads_catalog():
    raw = '{"temi": [{"slug": "finanza", "name": "Finanza", "categories": ["finanza-pubblica"]}]}'
    collector = _mock_collector(raw_map={"catalog/themes.json": raw})
    themes = ExplorerFetcher(collector).fetch_themes()
    assert len(themes) == 1
    assert themes[0].slug == "finanza"


@pytest.mark.contract
def test_fetch_themes_missing_returns_empty():
    collector = _mock_collector(raw_map={})
    assert ExplorerFetcher(collector).fetch_themes() == []


@pytest.mark.contract
def test_fetch_analyses_and_themes_independent_caches():
    collector = _mock_collector(
        files=["x.md"],
        raw_map={
            "src/dataset/x.md": "---\ntitle: X\ndataset_slug: x\n---\n",
            "catalog/themes.json": """{"temi": [{"slug": "t", "name": "T", "categories": []}]}""",
        },
    )
    fetcher = ExplorerFetcher(collector)
    assert len(fetcher.fetch_themes()) == 1
    assert len(fetcher.fetch_analyses()) == 1
    assert len(fetcher.fetch_themes()) == 1


# ── fetch_schede ────────────────────────────────────────────────────────────


@pytest.mark.contract
def test_fetch_schede_from_cards():
    raw_map = {
        "catalog/cards/istat-pil-territoriale.yml": (
            "dataset: istat_pil_territoriale\n\ntitle: PIL\n"
        ),
        "catalog/cards/anac-bandi-gara.yml": "dataset: 'anac_bandi_gara'\n",
    }
    collector = _mock_collector(
        files=["istat-pil-territoriale.yml", "anac-bandi-gara.yml"], raw_map=raw_map
    )
    assert ExplorerFetcher(collector).fetch_schede() == {
        "istat_pil_territoriale",
        "anac_bandi_gara",
    }


@pytest.mark.contract
def test_fetch_schede_listing_unavailable():
    assert ExplorerFetcher(_mock_collector(files=None)).fetch_schede() == set()


@pytest.mark.contract
def test_fetch_schede_dataset_not_first_key():
    """`dataset:` vale anche se non è la prima chiave (yaml non ordina)."""
    raw = "title: PIL territoriale\ndescription: x\ndataset: istat_pil_territoriale\n"
    collector = _mock_collector(files=["pil.yml"], raw_map={"catalog/cards/pil.yml": raw})
    assert ExplorerFetcher(collector).fetch_schede() == {"istat_pil_territoriale"}


@pytest.mark.contract
def test_fetch_schede_ignores_nested_dataset_key():
    """Una chiave annidata (`blocks[].dataset`) non è il dataset della card."""
    raw = "title: x\nblocks:\n  - type: kpi\n    dataset: non_questo\n"
    collector = _mock_collector(files=["rotto.yml"], raw_map={"catalog/cards/rotto.yml": raw})
    assert ExplorerFetcher(collector).fetch_schede() == set()


@pytest.mark.contract
def test_fetch_schede_skips_cards_without_dataset():
    collector = _mock_collector(
        files=["rotto.yml"], raw_map={"catalog/cards/rotto.yml": "title: senza dataset\n"}
    )
    assert ExplorerFetcher(collector).fetch_schede() == set()


# ── editorial-manifest (dataciviclab/data-explorer#338) ─────────────────────

_MANIFEST_PATH = "catalog/editorial-manifest.json"

_MANIFEST = {
    "schema_version": 1,
    "themes": [
        {
            "slug": "finanza",
            "name": "Finanza",
            "description": "Entrate",
            "icon": "💰",
            "categories": ["finanza-pubblica"],
            "intro": "Testo",
        }
    ],
    "cards": [
        {
            "slug": "istat-pil-territoriale",
            "dataset": "istat_pil_territoriale",
            "title": "PIL",
            "description": "PIL territoriale",
            "source": "ISTAT",
        }
    ],
    "pages": [
        {
            "slug": "rifiuti-urbani",
            "url_slug": "rifiuti-urbani",
            "title": "Rifiuti urbani",
            "description": "Dati ISPRA",
            "datasets": ["ispra_ru_base"],
            "status": "published",
            "data_driven": True,
            "source": "ISPRA",
            "period": "2020-2024",
        }
    ],
    "provenance": [],
}


def _manifest_raw(manifest=None):
    return json.dumps(manifest or _MANIFEST, ensure_ascii=False)


def _legacy_collector():
    raw_map = {
        "src/dataset/rifiuti-urbani.md": (
            "---\ntitle: Rifiuti urbani\ndescription: Dati ISPRA\n"
            "dataset_slug: ispra_ru_base\nsource: ISPRA\nperiod: 2020-2024\n"
            "data_driven: true\n---\n"
        ),
        "catalog/cards/istat-pil-territoriale.yml": (
            "dataset: istat_pil_territoriale\ntitle: PIL\n"
        ),
        "catalog/themes.json": _manifest_raw({"temi": _MANIFEST["themes"]}),
    }
    collector = _mock_collector(raw_map=raw_map)

    def _list(repo, path, ref="main", suffix=""):
        return {
            "src/dataset": ["rifiuti-urbani.md"],
            "catalog/cards": ["istat-pil-territoriale.yml"],
        }.get(path, [])

    collector.list_files.side_effect = _list
    return collector


@pytest.mark.contract
def test_manifest_analyses_without_file_listing():
    collector = _mock_collector(raw_map={_MANIFEST_PATH: _manifest_raw()})
    analyses = ExplorerFetcher(collector).fetch_analyses()

    assert len(analyses) == 1
    assert analyses[0].slug == "rifiuti-urbani"
    assert analyses[0].datasets == ["ispra_ru_base"]
    assert analyses[0].status == "published"
    assert analyses[0].path == "src/dataset/rifiuti-urbani.md"
    collector.list_files.assert_not_called()


@pytest.mark.contract
def test_manifest_schede_from_cards():
    collector = _mock_collector(raw_map={_MANIFEST_PATH: _manifest_raw()})
    assert ExplorerFetcher(collector).fetch_schede() == {"istat_pil_territoriale"}


@pytest.mark.contract
def test_manifest_themes():
    collector = _mock_collector(raw_map={_MANIFEST_PATH: _manifest_raw()})
    themes = ExplorerFetcher(collector).fetch_themes()
    assert [t.slug for t in themes] == ["finanza"]
    assert themes[0].categories == ["finanza-pubblica"]


@pytest.mark.contract
def test_manifest_single_fetch_for_all_sections():
    collector = _mock_collector(raw_map={_MANIFEST_PATH: _manifest_raw()})
    fetcher = ExplorerFetcher(collector)
    fetcher.fetch_analyses()
    fetcher.fetch_schede()
    fetcher.fetch_themes()
    # Una sola lettura per il manifest; nessun listing, nessun themes.json.
    assert collector.get_raw_file.call_count == 1
    collector.list_files.assert_not_called()
    assert fetcher.manifest_warning() is None


@pytest.mark.contract
def test_manifest_missing_falls_back_with_warning():
    collector = _mock_collector(
        files=["rifiuti-urbani.md"],
        raw_map={_MANIFEST_PATH: None},
    )
    fetcher = ExplorerFetcher(collector)
    analyses = fetcher.fetch_analyses()

    assert len(analyses) == 1
    assert "editorial-manifest assente" in (fetcher.manifest_warning() or "")
    collector.list_files.assert_called_once()


@pytest.mark.contract
def test_manifest_unsupported_schema_falls_back():
    raw = _manifest_raw({**_MANIFEST, "schema_version": 99})
    collector = _mock_collector(files=[], raw_map={_MANIFEST_PATH: raw})
    fetcher = ExplorerFetcher(collector)

    assert fetcher.fetch_analyses() == []
    assert "schema_version 99" in (fetcher.manifest_warning() or "")


@pytest.mark.contract
def test_manifest_invalid_json_falls_back():
    collector = _mock_collector(files=[], raw_map={_MANIFEST_PATH: "not-json"})
    fetcher = ExplorerFetcher(collector)

    assert fetcher.fetch_themes() == []
    assert "non è JSON valido" in (fetcher.manifest_warning() or "")


@pytest.mark.contract
def test_manifest_and_legacy_build_the_same_analyses():
    manifest_analyses = ExplorerFetcher(
        _mock_collector(raw_map={_MANIFEST_PATH: _manifest_raw()})
    ).fetch_analyses()
    legacy_analyses = ExplorerFetcher(_legacy_collector()).fetch_analyses()

    assert [asdict(a) for a in manifest_analyses] == [asdict(a) for a in legacy_analyses]


@pytest.mark.contract
def test_manifest_and_legacy_build_the_same_themes_and_schede():
    manifest_fetcher = ExplorerFetcher(_mock_collector(raw_map={_MANIFEST_PATH: _manifest_raw()}))
    legacy_fetcher = ExplorerFetcher(_legacy_collector())

    assert [asdict(t) for t in manifest_fetcher.fetch_themes()] == [
        asdict(t) for t in legacy_fetcher.fetch_themes()
    ]
    assert manifest_fetcher.fetch_schede() == legacy_fetcher.fetch_schede()
