"""Tests for sources/explorer.py — ExplorerFetcher sul manifest editoriale."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from agent_context_builder.github import GitHubCollector
from agent_context_builder.sources.explorer import ExplorerFetcher, ExplorerManifestError

pytestmark = pytest.mark.pure_unit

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
    return json.dumps(manifest if manifest is not None else _MANIFEST, ensure_ascii=False)


def _mock_collector(raw_map: dict[str, str | None] | None = None) -> MagicMock:
    m = MagicMock(spec=GitHubCollector)
    raw = raw_map or {}
    m.get_raw_file.side_effect = lambda repo, path, ref="main": raw.get(path)
    m.fetch_errors = {}
    return m


@pytest.mark.contract
def test_manifest_analyses():
    collector = _mock_collector({_MANIFEST_PATH: _manifest_raw()})
    analyses = ExplorerFetcher(collector).fetch_analyses()

    assert len(analyses) == 1
    a = analyses[0]
    assert a.slug == "rifiuti-urbani"
    assert a.name == "Rifiuti urbani"
    assert a.datasets == ["ispra_ru_base"]
    assert a.status == "published"
    assert a.description == "Dati ISPRA"
    assert a.source == "ISPRA"
    assert a.period == "2020-2024"
    assert a.path == "src/dataset/rifiuti-urbani.md"
    collector.list_files.assert_not_called()


@pytest.mark.contract
def test_manifest_schede():
    collector = _mock_collector({_MANIFEST_PATH: _manifest_raw()})
    assert ExplorerFetcher(collector).fetch_schede() == {"istat_pil_territoriale"}
    collector.list_files.assert_not_called()


@pytest.mark.contract
def test_manifest_themes():
    collector = _mock_collector({_MANIFEST_PATH: _manifest_raw()})
    themes = ExplorerFetcher(collector).fetch_themes()
    assert [t.slug for t in themes] == ["finanza"]
    assert themes[0].categories == ["finanza-pubblica"]
    assert themes[0].icon == "💰"


@pytest.mark.contract
def test_manifest_single_fetch_for_all_sections():
    collector = _mock_collector({_MANIFEST_PATH: _manifest_raw()})
    fetcher = ExplorerFetcher(collector)
    fetcher.fetch_analyses()
    fetcher.fetch_schede()
    fetcher.fetch_themes()
    # Una sola lettura per il manifest; nessun listing dei file legacy.
    assert collector.get_raw_file.call_count == 1
    collector.list_files.assert_not_called()


@pytest.mark.contract
def test_manifest_sections_are_cached():
    collector = _mock_collector({_MANIFEST_PATH: _manifest_raw()})
    fetcher = ExplorerFetcher(collector)
    first = fetcher.fetch_analyses()
    assert fetcher.fetch_analyses() is first
    assert fetcher.fetch_schede() is fetcher.fetch_schede()
    assert fetcher.fetch_themes() is fetcher.fetch_themes()
    assert collector.get_raw_file.call_count == 1


@pytest.mark.contract
def test_manifest_page_defaults():
    manifest = {
        **_MANIFEST,
        "pages": [{"slug": "senza-titolo", "datasets": []}],
    }
    collector = _mock_collector({_MANIFEST_PATH: _manifest_raw(manifest)})
    a = ExplorerFetcher(collector).fetch_analyses()[0]
    assert a.name == "senza-titolo"
    assert a.path == "src/dataset/senza-titolo.md"
    assert a.status == "active"
    assert a.description == ""
    assert a.source == ""
    assert a.period is None


@pytest.mark.contract
@pytest.mark.parametrize("method", ["fetch_analyses", "fetch_schede", "fetch_themes"])
def test_manifest_missing_fails_with_clear_error(method):
    collector = _mock_collector({})
    fetcher = ExplorerFetcher(collector)

    with pytest.raises(ExplorerManifestError, match="editorial-manifest assente in data-explorer"):
        getattr(fetcher, method)()
    # Un retry per errore transitorio, poi l'errore; nessun fallback sui file.
    assert collector.get_raw_file.call_count == 2
    collector.list_files.assert_not_called()


@pytest.mark.contract
def test_manifest_missing_error_includes_fetch_detail():
    collector = _mock_collector({})
    collector.fetch_errors = {
        f"data-explorer:{_MANIFEST_PATH}": "https://raw.example/manifest: HTTP 503"
    }

    with pytest.raises(ExplorerManifestError, match="HTTP 503"):
        ExplorerFetcher(collector).fetch_analyses()


@pytest.mark.contract
def test_manifest_retry_recovers_from_transient_error():
    collector = _mock_collector({})
    calls = {"n": 0}

    def _raw(repo, path, ref="main"):
        calls["n"] += 1
        if calls["n"] == 1:
            collector.fetch_errors[f"{repo}:{path}"] = "timeout di rete"
            return None
        return _manifest_raw()

    collector.get_raw_file.side_effect = _raw
    themes = ExplorerFetcher(collector).fetch_themes()
    assert [t.slug for t in themes] == ["finanza"]
    assert calls["n"] == 2
    assert f"data-explorer:{_MANIFEST_PATH}" not in collector.fetch_errors


@pytest.mark.contract
def test_manifest_invalid_json_fails_with_clear_error():
    collector = _mock_collector({_MANIFEST_PATH: "not-json"})
    fetcher = ExplorerFetcher(collector)

    with pytest.raises(
        ExplorerManifestError, match="editorial-manifest non è JSON valido in data-explorer"
    ):
        fetcher.fetch_themes()
    # Contenuto invalido, non errore di rete: nessun retry.
    assert collector.get_raw_file.call_count == 1
    collector.list_files.assert_not_called()


@pytest.mark.contract
def test_manifest_unsupported_schema_fails_with_clear_error():
    raw = _manifest_raw({**_MANIFEST, "schema_version": 99})
    collector = _mock_collector({_MANIFEST_PATH: raw})

    with pytest.raises(ExplorerManifestError, match="schema_version 99"):
        ExplorerFetcher(collector).fetch_analyses()


@pytest.mark.contract
@pytest.mark.parametrize(
    ("manifest", "atteso"),
    [
        ([], "root non è un oggetto"),
        ({**_MANIFEST, "themes": None}, "`themes` non è una lista"),
        ({**_MANIFEST, "cards": {}}, "`cards` non è una lista"),
        ({**_MANIFEST, "pages": "x"}, "`pages` non è una lista"),
        ({**_MANIFEST, "pages": [{"datasets": []}]}, "pagina senza slug"),
        ({**_MANIFEST, "pages": [{"slug": "p", "datasets": "x"}]}, "senza lista `datasets`"),
        ({**_MANIFEST, "cards": [{"slug": "c"}]}, "scheda senza `dataset`"),
        ({**_MANIFEST, "themes": [{"name": "T"}]}, "tema senza slug"),
    ],
)
def test_manifest_malformed_fails_with_clear_error(manifest, atteso):
    collector = _mock_collector({_MANIFEST_PATH: _manifest_raw(manifest)})
    with pytest.raises(ExplorerManifestError, match=atteso):
        ExplorerFetcher(collector).fetch_themes()


@pytest.mark.contract
def test_manifest_error_is_cached_without_refetch():
    collector = _mock_collector({})
    fetcher = ExplorerFetcher(collector)
    with pytest.raises(ExplorerManifestError):
        fetcher.fetch_analyses()
    with pytest.raises(ExplorerManifestError):
        fetcher.fetch_schede()
    assert collector.get_raw_file.call_count == 2
