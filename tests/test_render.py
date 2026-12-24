"""Tests for render module."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from agent_context_builder.config import Config
from agent_context_builder.contract import TRIAGE_SCHEMA_VERSION, validate_artifact
from agent_context_builder.discussions import Discussion, DiscussionCollector
from agent_context_builder.github import PR, RepoInfo
from agent_context_builder.render import Renderer
from tests.conftest import (
    _UNAVAILABLE,
    DEFAULT_EDITORIAL_MANIFEST,
    make_git_mock,
    make_github_mock,
    sample_di_registry_json,
    sample_second_registry_json,
    sample_so_json,
    sample_sources_dashboard_json,
)

pytestmark = pytest.mark.contract
_MANIFEST_PATH = "catalog/editorial-manifest.json"


def _with_manifest(side_effect):
    """Aggiunge il manifest editoriale di default alle risposte raw dei test."""

    def _raw(repo, path, ref="main"):
        if path == _MANIFEST_PATH:
            return DEFAULT_EDITORIAL_MANIFEST
        return side_effect(repo, path, ref)

    return _raw


def _r(config, gh=None, git_state=None, disc=None):
    """Shortcut: Renderer(config, gh, git, disc) + optional git_state."""
    return Renderer(
        config,
        gh or make_github_mock(),
        make_git_mock(git_state or {}),
        discussion_collector=disc,
    )


def _cfg(root=None, repos=None):
    """Shortcut: Config with workspace_root, github_org, repos."""
    return Config(
        workspace_root=root,
        github_org="test-org",
        repos=repos or ["repo1"],
    )


# ── session_bootstrap ─────────────────────────────────────────────────────


def test_render_session_bootstrap():
    """Test session_bootstrap.md rendering."""
    config = Config(
        workspace_root=Path("/tmp/test"),
        github_org="test-org",
        repos=["repo1", "repo2"],
    )
    repos_state = {"repo1": _UNAVAILABLE, "repo2": _UNAVAILABLE}
    bootstrap = _r(config, git_state=repos_state).render_session_bootstrap()

    assert "Session Bootstrap" in bootstrap
    assert len(bootstrap.split("\n")) >= 4


def test_render_session_bootstrap_github_error():
    """Bootstrap shows the degradation warning on top when GitHub fetch fails."""
    gh = make_github_mock(fetch_errors={"repo1:prs": "403 rate limit exceeded"})
    bootstrap = _r(
        _cfg(root=Path("/tmp/test")), gh=gh, git_state={"repo1": _UNAVAILABLE}
    ).render_session_bootstrap()

    assert "> ⚠️ GitHub rate-limit or auth error" in bootstrap


def test_render_session_bootstrap_groups_dependabot_prs():
    """Bootstrap keeps Dependabot PRs compact and leaves feature PRs visible."""
    prs = [
        PR(
            1,
            "feat: improve context",
            "repo1",
            "https://example.test/pr/1",
            author="gabry",
            actionable=True,
        ),
        PR(
            2,
            "chore(deps): bump package",
            "repo1",
            "https://example.test/pr/2",
            author="dependabot[bot]",
            actionable=False,
            category="dependencies",
        ),
        PR(
            3,
            "chore(deps): bump action",
            "repo1",
            "https://example.test/pr/3",
            author="dependabot[bot]",
            actionable=False,
            category="dependencies",
        ),
    ]
    gh = make_github_mock(prs=prs)
    bootstrap = _r(
        _cfg(root=Path("/tmp/test")), gh=gh, git_state={"repo1": _UNAVAILABLE}
    ).render_session_bootstrap()

    assert "feat: improve context" in bootstrap
    assert "2 dependabot bump" in bootstrap
    assert "chore(deps): bump package" not in bootstrap


# ── workspace_triage ──────────────────────────────────────────────────────


def test_render_workspace_triage():
    """Test workspace_triage.json rendering with no errors."""
    triage = _r(
        _cfg(root=Path("/tmp/test")), git_state={"repo1": _UNAVAILABLE}
    ).render_workspace_triage()

    assert "generated_at" in triage
    assert triage["open_prs"] == 0
    assert triage["github_fetch_errors"] == {}
    assert triage["git_state"]["repo1"]["available"] is False
    assert triage["git_state"]["repo1"]["reason"] == "path_not_found"


def test_render_workspace_triage_github_error():
    """Triage shows null counts and errors when GitHub fetch fails."""
    errors = {"repo1:prs": "403 rate limit exceeded"}
    gh = make_github_mock(fetch_errors=errors)
    triage = _r(
        _cfg(root=Path("/tmp/test")), gh=gh, git_state={"repo1": _UNAVAILABLE}
    ).render_workspace_triage()

    assert triage["open_prs"] is None
    assert triage["open_issues"] is None
    assert triage["github_fetch_errors"] == errors
    assert any("GitHub fetch failed" in w for w in triage["warnings"])


def test_render_workspace_triage_git_state_reason():
    """Git state includes available and reason for unavailable repos."""
    from agent_context_builder.git_local import GitState

    repos_state = {
        "repo1": GitState(
            available=True,
            reason=None,
            dirty=True,
            current_branch="main",
            branches_ahead=["main"],
            untracked_files=2,
        ),
    }
    triage = _r(_cfg(root=Path("/tmp/test")), git_state=repos_state).render_workspace_triage()

    r1 = triage["git_state"]["repo1"]
    assert r1["available"] is True
    assert r1["reason"] is None
    assert r1["dirty"] is True
    assert r1["current_branch"] == "main"


# ── Discussions ───────────────────────────────────────────────────────────


def test_render_bootstrap_with_discussions():
    """Bootstrap includes discussions section when collector is present."""
    config = Config(workspace_root=None, github_org="dataciviclab", repos=["dataset-incubator"])
    disc = MagicMock(spec=DiscussionCollector)
    disc.fetch_errors = {}
    disc.get_discussions.return_value = [
        Discussion(
            42,
            "IRPEF: cosa ci dice?",
            "dataset-incubator",
            "https://github.com/dataciviclab/dataset-incubator/discussions/42",
            "Civic Questions",
            "gabry",
            "2026-04-14T20:00:00Z",
            actionable=True,
        ),
    ]
    bootstrap = _r(
        config, disc=disc, git_state={"dataset-incubator": _UNAVAILABLE}
    ).render_session_bootstrap()

    # New format: discussions are not shown in bootstrap (compact)
    # Just verify it renders without error
    assert "Session Bootstrap" in bootstrap


def test_render_triage_with_discussions():
    """Triage includes open_discussions count and discussions list."""
    config = Config(workspace_root=None, github_org="dataciviclab", repos=["dataset-incubator"])
    disc = MagicMock(spec=DiscussionCollector)
    disc.fetch_errors = {}
    disc.get_discussions.return_value = [
        Discussion(
            42,
            "IRPEF: cosa ci dice?",
            "dataset-incubator",
            "https://github.com/...",
            "Civic Questions",
            "gabry",
            "2026-04-14T20:00:00Z",
            actionable=True,
        ),
    ]
    triage = _r(
        config, disc=disc, git_state={"dataset-incubator": _UNAVAILABLE}
    ).render_workspace_triage()

    assert triage["open_discussions"] == 1
    assert triage["discussions"][0]["number"] == 42


def test_render_triage_without_discussion_collector():
    """Triage omits discussions when no collector provided."""
    triage = _r(_cfg(), git_state={"repo1": _UNAVAILABLE}).render_workspace_triage()

    assert triage["open_discussions"] is None
    assert triage["discussions"] == []


# ── Catalog drift ─────────────────────────────────────────────────────────


def test_render_bootstrap_with_catalog_drift():
    """Bootstrap includes drift alerts in Richiede attenzione section."""
    gh = make_github_mock(raw_file=sample_so_json(drift=True))
    bootstrap = _r(_cfg(), gh=gh).render_session_bootstrap()

    assert "Richiede attenzione" in bootstrap
    assert "inps" in bootstrap


def test_render_bootstrap_catalog_drift_all_stable():
    """Bootstrap shows no drift alerts when all sources are stable."""
    gh = make_github_mock(raw_file=sample_so_json(drift=False))
    bootstrap = _r(_cfg(), gh=gh).render_session_bootstrap()

    # No drift = no "Richiede attenzione" section
    assert "Richiede attenzione" not in bootstrap


def test_render_bootstrap_catalog_drift_unavailable():
    """Bootstrap degrades silently when signals are missing."""
    bootstrap = _r(_cfg(), gh=make_github_mock(raw_file=None)).render_session_bootstrap()

    assert "Session Bootstrap" in bootstrap


# ── Source health ─────────────────────────────────────────────────────────


def test_render_triage_source_health_available():
    """Triage includes source_health with drift alerts when signals fetched."""
    gh = make_github_mock(raw_file=sample_so_json(drift=True))
    triage = _r(_cfg(), gh=gh).render_workspace_triage()

    sh = triage["source_health"]
    assert sh["available"] is True
    assert len(sh["alerts"]) == 1
    assert sh["alerts"][0]["source"] == "inps"


def test_render_triage_source_health_unknown_types():
    """Triage espone i signal_type fuori enum nel dict consumato dai consumer."""
    raw = json.dumps(
        {
            "captured_at": "2026-12-02",
            "sources_checked": 1,
            "signals": [
                {
                    "source": "anac",
                    "protocol": "ckan",
                    "signal_type": "validated_metrics",
                    "result": "stale",
                    "detail": "70 item stale",
                    "suggested_action": "verificare",
                }
            ],
        }
    )
    triage = _r(_cfg(), gh=make_github_mock(raw_file=raw)).render_workspace_triage()

    sh = triage["source_health"]
    assert sh["unknown_signal_types"] == ["validated_metrics"]
    assert sh["alerts"] == []


def test_render_triage_source_health_unavailable():
    """Triage source_health marks unavailable when fetch fails."""
    triage = _r(_cfg(), gh=make_github_mock(raw_file=None)).render_workspace_triage()

    assert triage["source_health"]["available"] is False


# ── Signals + caching ─────────────────────────────────────────────────────


def test_render_signals_cached_across_bootstrap_and_triage():
    """Each remote file is fetched exactly once across bootstrap + triage."""
    gh = make_github_mock(list_files=[])

    def _raw_file_side_effect(repo, path, ref="main"):
        if path == "data/catalog/catalog_signals.json":
            return sample_so_json(drift=False)
        if path == "registry/registry.json":
            return sample_di_registry_json()
        return None

    gh.get_raw_file.side_effect = _with_manifest(_raw_file_side_effect)
    renderer = _r(_cfg(), gh=gh)

    renderer.render_session_bootstrap()
    renderer.render_workspace_triage()

    # Nessun listing legacy: analyses, schede e temi vengono dal manifest.
    gh.list_files.assert_not_called()
    fetched = [(c.args[0], c.args[1]) for c in gh.get_raw_file.call_args_list]
    paths = {p for _, p in fetched}
    assert "data/radar/radar_summary.json" in paths
    assert "data/catalog/catalog_signals.json" in paths
    assert "registry/registry.json" in paths
    assert _MANIFEST_PATH in paths
    # Each (repo, path) fetched once — caching works across bootstrap + triage
    assert len(fetched) == len(set(fetched))
    # Known fetches: radar + signals + repo1 registry + dataset-incubator registry
    assert set(fetched) >= {
        ("source-observatory", "data/radar/radar_summary.json"),
        ("source-observatory", "data/catalog/catalog_signals.json"),
        ("repo1", "registry/registry.json"),
        ("dataset-incubator", "registry/registry.json"),
        ("data-explorer", _MANIFEST_PATH),
    }


# ── Topic index ───────────────────────────────────────────────────────────


def test_render_topic_index():
    """Topic index includes repos, datasets, operational_topics."""
    from agent_context_builder.config import Topic

    config = Config(
        workspace_root=Path("/tmp/test"),
        github_org="test-org",
        repos=["repo1"],
        topics={
            "toolkit": Topic(
                name="toolkit",
                repos=["repo1"],
                paths=["src/"],
                summary="Pipeline engine",
                next="check docs",
            ),
        },
    )
    gh = make_github_mock(
        repos_info={
            "repo1": RepoInfo(
                name="repo1", description="Test repo", url="https://github.com/test-org/repo1"
            ),
        },
    )

    def _raw_file_side_effect(repo, path, ref="main"):
        if path == "registry/registry.json":
            return sample_di_registry_json()
        return None

    gh.get_raw_file.side_effect = _with_manifest(_raw_file_side_effect)
    result = _r(config, gh=gh).render_topic_index()

    assert "repos" in result
    assert result["repos"]["repo1"]["description"] == "Test repo"
    assert "datasets" in result
    assert any(
        any(d["slug"] == "irpef_comunale" for d in slugs) for slugs in result["datasets"].values()
    )
    assert "operational_topics" in result
    assert result["operational_topics"]["toolkit"]["summary"] == "Pipeline engine"


def test_render_topic_index_fails_without_manifest():
    """Senza manifest editoriale la build fallisce, non degrada i dati."""
    from agent_context_builder.sources.explorer import ExplorerManifestError

    gh = make_github_mock(manifest=None)
    with pytest.raises(ExplorerManifestError, match="editorial-manifest assente in data-explorer"):
        _r(_cfg(), gh=gh).render_topic_index()


# ── Registry summary (cross-repo) ──────────────────────────────────────────


@pytest.mark.contract
def test_render_triage_registry_summary_cross_repo():
    """Triage registry_summary aggregates per-repo registry orientation."""
    gh = make_github_mock()

    def _raw_file_side_effect(repo, path, ref="main"):
        if path == "registry/registry.json":
            if repo == "repo1":
                return sample_di_registry_json()
            if repo == "repo2":
                return sample_second_registry_json()
        return None

    gh.get_raw_file.side_effect = _raw_file_side_effect
    triage = _r(_cfg(repos=["repo1", "repo2"]), gh=gh).render_workspace_triage()

    summary = triage["registry_summary"]
    assert len(summary) == 2

    repo1 = next(s for s in summary if s["repo"] == "repo1")
    assert repo1["available"] is True
    assert repo1["datasets"] == 2
    assert repo1["updated_at"] == "2026-04-14"

    repo2 = next(s for s in summary if s["repo"] == "repo2")
    assert repo2["available"] is True
    assert repo2["datasets"] == 1
    assert repo2["marts"] == 1
    # v2: niente signals/entities nel summary; le anomalie sono `checks`
    assert repo2["checks"] == 0
    assert repo2["codelists"] == 1
    assert repo2["gcs"] == 1


@pytest.mark.policy
def test_render_triage_registry_summary_missing_registry_is_quiet():
    """A repo without registry.json is available=False without polluting warnings."""
    gh = make_github_mock()

    def _raw_file_side_effect(repo, path, ref="main"):
        if path == "registry/registry.json":
            if repo == "repo1":
                return sample_di_registry_json()
        return None

    gh.get_raw_file.side_effect = _raw_file_side_effect
    triage = _r(_cfg(repos=["repo1", "repo2"]), gh=gh).render_workspace_triage()

    summary = triage["registry_summary"]
    missing = next(s for s in summary if s["repo"] == "repo2")
    assert missing["available"] is False
    assert missing["reason"] == "registry_not_found"

    # The 404 is not a triage warning and not in fetch_errors
    assert triage["warnings"] == []
    assert triage["github_fetch_errors"] == {}


@pytest.mark.contract
def test_render_bootstrap_registry_section():
    """Bootstrap includes registry info in Stato section."""
    gh = make_github_mock()

    def _raw_file_side_effect(repo, path, ref="main"):
        if path == "registry/registry.json":
            return sample_di_registry_json()
        return None

    gh.get_raw_file.side_effect = _with_manifest(_raw_file_side_effect)
    bootstrap = _r(_cfg(repos=["repo1"]), gh=gh).render_session_bootstrap()

    assert "Stato" in bootstrap
    assert "Registry:" in bootstrap


def test_render_bootstrap_registry_section_hidden_when_unavailable():
    """Bootstrap omits registry info when no repo has a registry."""
    gh = make_github_mock(raw_file=None)
    bootstrap = _r(_cfg(repos=["repo1"]), gh=gh).render_session_bootstrap()

    assert "Registry:" not in bootstrap


# ── Topic index v3: analyses ───────────────────────────────────────────────


def _nav_manifest_json() -> str:
    return json.dumps(
        {
            "schema_version": 1,
            "themes": [
                {
                    "slug": "finanza-pubblica",
                    "name": "Finanza pubblica",
                    "icon": "$",
                    "description": "Conti pubblici",
                    "categories": ["finanza-pubblica", "economia"],
                },
                {
                    "slug": "sanita",
                    "name": "Sanita",
                    "categories": ["sanita"],
                },
            ],
            "cards": [],
            "pages": [
                {
                    "slug": "irpef-comunale",
                    "url_slug": "irpef-comunale",
                    "title": "IRPEF Comunale 2019-2023",
                    "description": "Analisi IRPEF",
                    "datasets": ["irpef_comunale"],
                    "status": "published",
                    "source": "MEF",
                    "period": "2019-2023",
                },
                {
                    "slug": "aifa-spesa-consumo",
                    "url_slug": "aifa-spesa-consumo",
                    "title": "AIFA Spesa farmaceutica 2018-2024",
                    "description": "Spesa farmaci",
                    "datasets": ["aifa_spesa_consumo"],
                    "status": "published",
                    "period": "2018-2024",
                },
            ],
            "provenance": [],
        }
    )


def _nav_registry_json() -> str:
    """Registry with categories for navigation graph tests."""
    return json.dumps(
        {
            "schema_version": 1,
            "repo": "repo1",
            "datasets": [
                {
                    "slug": "irpef_comunale",
                    "name": "IRPEF Comunale",
                    "category": "finanza-pubblica",
                    "source_id": "mef",
                    "source": "MEF",
                    "columns": [],
                },
                {
                    "slug": "aifa_spesa_consumo",
                    "name": "AIFA Spesa",
                    "category": "sanita",
                    "source_id": "aifa",
                    "source": "AIFA",
                    "columns": [],
                },
            ],
            "marts": [],
            "signals": [],
        }
    )


def test_render_topic_index_v7_with_analyses():
    """Topic index v8: analyses, schede e temi dal manifest editoriale."""
    config = _cfg(repos=["repo1", "data-explorer"])
    gh = make_github_mock()

    def _raw_file_side_effect(repo, path, ref="main"):
        if repo == "repo1" and path == "registry/registry.json":
            return _nav_registry_json()
        if path == _MANIFEST_PATH:
            return _nav_manifest_json()
        return None

    gh.get_raw_file.side_effect = _raw_file_side_effect
    gh.list_files.assert_not_called()
    result = _r(config, gh=gh).render_topic_index()

    assert result["schema_version"] == 8
    assert "analyses" in result
    assert "analyses_by_dataset" in result
    assert "domains" in result
    assert "explorer_themes" in result
    assert "by_repo" in result
    assert "by_slug" in result

    analyses = result["analyses"]
    assert len(analyses) == 2
    irpef = next(a for a in analyses if a["slug"] == "irpef-comunale")
    assert irpef["name"] == "IRPEF Comunale 2019-2023"
    assert irpef["datasets"] == ["irpef_comunale"]
    assert irpef["status"] == "published"
    assert irpef["source"] == "MEF"
    assert result["analyses_by_dataset"]["irpef_comunale"] == ["irpef-comunale"]

    # Navigation graph
    domains = {d["slug"]: d for d in result["domains"]}
    assert "finanza-pubblica" in domains
    assert "irpef_comunale" in domains["finanza-pubblica"]["datasets"]
    themes = {t["slug"]: t for t in result["explorer_themes"]}
    assert themes["sanita"]["datasets"] == ["aifa_spesa_consumo"]

    repo_card = result["repos"]["repo1"]
    assert repo_card["role"] == "dati"
    assert repo_card["n_datasets"] == 2
    # published = ha una pagina Explorer (entrambi i dataset ne hanno una;
    # il vecchio `stage` del registry non conta più)
    assert repo_card["n_published"] == 2
    assert repo_card["domain"] in ("finanza-pubblica", "sanita")
    assert set(repo_card["sources"]) == {"mef", "aifa"}

    assert result["by_repo"]["repo1"] == ["aifa_spesa_consumo", "irpef_comunale"]
    assert result["by_slug"]["irpef_comunale"]["registry_source"] == "repo1"


def test_render_topic_index_v7_without_analyses_still_navigation():
    """Schema v8 always includes navigation keys even without analyses."""
    config = _cfg(repos=["repo1"])
    gh = make_github_mock(list_files=[])

    def _raw_file_side_effect(repo, path, ref="main"):
        if path == "registry/registry.json":
            return sample_di_registry_json()
        return None

    gh.get_raw_file.side_effect = _with_manifest(_raw_file_side_effect)
    result = _r(config, gh=gh).render_topic_index()

    assert result["schema_version"] == 8
    assert result["analyses"] == []
    assert result["analyses_by_dataset"] == {}
    assert "domains" in result
    assert "explorer_themes" in result
    assert "by_repo" in result
    assert "by_slug" in result
    # Backward-compat: datasets still grouped by source key
    assert any(
        any(d["slug"] == "irpef_comunale" for d in slugs) for slugs in result["datasets"].values()
    )


def test_render_topic_index_consumer_contract_keys():
    """Consumer contract: data-explorer/lab-dashboard keys still present."""
    config = _cfg(repos=["repo1"])
    gh = make_github_mock(list_files=[])

    def _raw_file_side_effect(repo, path, ref="main"):
        if path == "registry/registry.json":
            return sample_di_registry_json()
        return None

    gh.get_raw_file.side_effect = _with_manifest(_raw_file_side_effect)
    result = _r(config, gh=gh).render_topic_index()

    # il manifest non è più nei file del repo: il consumer contracts resta
    assert isinstance(result["datasets"], dict)
    flat = next(iter(result["datasets"].values()))
    assert "registry_source" in flat[0]
    # lab-dashboard Grafo expects explorer_themes list
    assert isinstance(result["explorer_themes"], list)


def test_topic_index_last_run_from_v1_compose_signal():
    """v1: il run di un signal compose finisce sul dataset (id prefissato)."""
    config = _cfg(repos=["repo1"])
    gh = make_github_mock(list_files=[])

    registry = json.loads(_nav_registry_json())
    registry["signals"] = [
        {
            "id": "compose:irpef_comunale",
            "label": "irpef_comunale",
            "status": "ok",
            "run": {
                "run_id": "r1",
                "year": 2024,
                "status": "SUCCESS",
                "started_at": "2026-11-17T18:06:57Z",
            },
        }
    ]

    def _raw_file_side_effect(repo, path, ref="main"):
        if path == "registry/registry.json":
            return json.dumps(registry)
        return None

    gh.get_raw_file.side_effect = _with_manifest(_raw_file_side_effect)
    result = _r(config, gh=gh).render_topic_index()
    ds = next(d for v in result["datasets"].values() for d in v if d["slug"] == "irpef_comunale")
    assert ds["last_run"] == {
        "at": "2026-11-17T18:06:57Z",
        "year": 2024,
        "status": "SUCCESS",
    }


def test_topic_index_published_includes_schede():
    """`published` = pagina dataset OR scheda (`/schede/{slug}`), dal manifest."""
    config = _cfg(repos=["repo1"])
    gh = make_github_mock()

    registry = {
        "schema_version": 2,
        "repo": "repo1",
        "datasets": [
            {
                "slug": "istat_pil_territoriale",
                "name": "PIL",
                "period": {"start": 2020, "end": 2024},
            },
            {"slug": "senza_pagina", "name": "X", "period": {"start": 2020, "end": 2024}},
        ],
        "marts": [],
    }
    manifest = {
        "schema_version": 1,
        "themes": [],
        "cards": [{"slug": "istat-pil-territoriale", "dataset": "istat_pil_territoriale"}],
        "pages": [],
        "provenance": [],
    }

    def _raw_file(repo, path, ref="main"):
        if path == "registry/registry.json":
            return json.dumps(registry)
        if path == _MANIFEST_PATH:
            return json.dumps(manifest)
        return None

    gh.get_raw_file.side_effect = _raw_file

    result = _r(config, gh=gh).render_topic_index()
    rows = {d["slug"]: d for v in result["datasets"].values() for d in v}
    assert rows["istat_pil_territoriale"]["published"] is True
    assert rows["senza_pagina"]["published"] is False


def test_bootstrap_surfaces_unknown_so_signal_contract():
    """Un signal_type non riconosciuto compare come warning actionable."""
    raw = json.dumps(
        {
            "captured_at": "2026-12-02",
            "sources_checked": 1,
            "signals": [
                {
                    "source": "anac",
                    "protocol": "ckan",
                    "signal_type": "validated_metrics",
                    "result": "stale",
                    "detail": "70 item stale",
                    "suggested_action": "verificare",
                }
            ],
        }
    )
    bootstrap = _r(_cfg(), gh=make_github_mock(raw_file=raw)).render_session_bootstrap()

    assert "contratto segnali SO non riconosciuto" in bootstrap
    assert "validated_metrics" in bootstrap


def test_topic_index_exposes_source_status():
    """topic_index.sources è il contratto macchina dello stato fonti."""
    gh = make_github_mock(
        raw_files={
            "data/reports/sources_dashboard.json": sample_sources_dashboard_json(),
        }
    )
    topic = _r(_cfg(), gh=gh).render_topic_index()

    assert topic["sources_generated_at"] == "2026-12-03T19:53:34+00:00"
    assert set(topic["sources"]) == {"agcm", "mur_ustat", "inps", "anac"}
    inps = topic["sources"]["inps"]
    assert inps["protocol"] == "rest"
    assert "datasets_in_use" not in inps
    # previsti dal contratto anche se SO non li pubblica ancora
    assert inps["base_url"] is None
    assert inps["portal_url"] is None
    assert inps["license"] is None
    assert inps["license_status"] == "mixed"
    assert [e["id"] for e in inps["licenses"]] == ["cc-by", "iodl-2.0"]
    agcm = topic["sources"]["agcm"]
    assert agcm["license"] == "cc-by-4.0"
    assert agcm["license_title"] == "CC BY 4.0"
    assert agcm["license_url"].startswith("https://creativecommons.org/")
    assert "licenses" not in agcm
    assert inps["verdict"] == "HEALTH_ONLY"
    # niente metriche interne di SO nel contratto
    assert "avg_readiness" not in inps
    assert "publisher" not in inps


def test_topic_index_usage_is_local_not_from_so():
    """usage conta i dataset ACB, non il datasets_in_use del dashboard SO."""
    registry = {
        "schema_version": 2,
        "repo": "repo1",
        "datasets": [
            {
                "slug": "anac_a",
                "source_id": "anac",
                "name": "A",
                "period": {"start": 2020, "end": 2024},
            },
            {
                "slug": "anac_b",
                "source_id": "anac",
                "name": "B",
                "period": {"start": 2020, "end": 2024},
            },
            {
                "slug": "ade_x",
                "source_id": "ade",
                "name": "X",
                "period": {"start": 2020, "end": 2024},
            },
        ],
        "marts": [],
    }

    def _raw(repo, path, ref="main"):
        if path == "registry/registry.json":
            return json.dumps(registry)
        if path == "data/reports/sources_dashboard.json":
            return sample_sources_dashboard_json()
        return None

    gh = make_github_mock()
    gh.get_raw_file.side_effect = _with_manifest(_raw)
    topic = _r(_cfg(repos=["repo1"]), gh=gh).render_topic_index()

    # il dashboard SO dichiara anac=15: usage non lo usa
    assert topic["usage"]["anac"] == {"n_datasets": 2, "n_published": 0, "tracked": True}
    assert topic["usage"]["ade"] == {"n_datasets": 1, "n_published": 0, "tracked": False}
    assert "datasets_in_use" not in topic["sources"]["anac"]


def test_topic_index_sources_empty_without_dashboard():
    """Senza sources_dashboard il topic_index resta valido, senza chiave dati."""
    topic = _r(_cfg(), gh=make_github_mock(raw_file=None)).render_topic_index()

    assert topic["sources"] == {}
    assert topic["sources_generated_at"] is None


def test_triage_source_health_stays_alerts_only():
    """source_health non porta lo stato fonti: quello vive nel topic_index."""
    gh = make_github_mock(
        raw_files={
            "data/catalog/catalog_signals.json": sample_so_json(drift=True),
            "data/reports/sources_dashboard.json": sample_sources_dashboard_json(),
        }
    )
    sh = _r(_cfg(), gh=gh).render_workspace_triage()["source_health"]

    assert "dashboard" not in sh
    assert "sources" not in sh
    assert sh["alerts"]


def test_topic_index_matches_json_schema():
    """Il payload renderizzato rispetta il contratto machine-readable."""
    gh = make_github_mock(
        raw_files={"data/reports/sources_dashboard.json": sample_sources_dashboard_json()}
    )
    topic = _r(_cfg(), gh=gh).render_topic_index()

    assert topic["sources"], "serve almeno una fonte per esercitare i campi licenza"
    validate_artifact("topic_index", topic)


def test_topic_index_schema_covers_marts_complete_and_legacy():
    """marts: una voce con table/primary_key e una senza i campi nuovi validano."""
    registry = {
        "schema_version": 2,
        "repo": "repo1",
        "gcs": {"clean": "year", "prefix": "demo/"},
        "datasets": [
            {
                "slug": "demo",
                "name": "Demo",
                "source_id": "demo",
                "period": {"start": 2020, "end": 2024},
                "mart_refs": ["demo__mart_completo", "demo__mart_legacy"],
            }
        ],
        "marts": [
            {
                "slug": "demo__mart_completo",
                "dataset": "demo",
                "table": "mart_completo",
                "layout": "year",
                "year": 2024,
                "primary_key": ["anno", "regione"],
            },
            {
                "slug": "demo__mart_legacy",
                "dataset": "demo",
                "table": "mart_legacy",
                "layout": "flat",
            },
        ],
    }
    gh = make_github_mock(raw_files={"registry/registry.json": json.dumps(registry)})
    topic = _r(_cfg(), gh=gh).render_topic_index()

    completo = topic["marts"]["demo__mart_completo"]
    assert completo["table"] == "mart_completo"
    assert completo["primary_key"] == ["anno", "regione"]
    assert topic["marts"]["demo__mart_legacy"]["table"] == "mart_legacy"
    assert "primary_key" not in topic["marts"]["demo__mart_legacy"]
    validate_artifact("topic_index", topic)

    # Artefatto v8 scritto prima di table/primary_key: la voce senza i campi
    # nuovi deve restare valida (additività dello schema).
    legacy = json.loads(json.dumps(topic))
    for slug in ("demo__mart_completo", "demo__mart_legacy"):
        legacy["marts"][slug] = {
            k: v for k, v in legacy["marts"][slug].items() if k not in ("table", "primary_key")
        }
    validate_artifact("topic_index", legacy)

    # I campi nuovi sono dichiarati nello schema, non solo tollerati: un tipo
    # sbagliato deve fallire (altrimenti togliere la proprietà dallo schema
    # non romperebbe la suite).
    for campo, valore in (("primary_key", "anno"), ("table", 123)):
        errato = json.loads(json.dumps(topic))
        errato["marts"]["demo__mart_completo"][campo] = valore
        with pytest.raises(ValueError, match="does not match its schema"):
            validate_artifact("topic_index", errato)


def test_topic_index_schema_tolerates_old_v8_without_additive_blocks():
    """sources/usage sono additivi: un v8 precedente resta valido."""
    topic = _r(_cfg(), gh=make_github_mock(raw_file=None)).render_topic_index()
    topic.pop("sources")
    topic.pop("usage")
    validate_artifact("topic_index", topic)


def test_workspace_triage_matches_json_schema():
    """Il triage v2 rispetta il contratto machine-readable."""
    triage = _r(_cfg(), gh=make_github_mock(raw_file=None)).render_workspace_triage()
    validate_artifact("workspace_triage", triage)
    assert triage["schema_version"] == TRIAGE_SCHEMA_VERSION


def test_topic_index_flags_duplicate_slug() -> None:
    """Due repo che definiscono lo stesso slug: by_slug ne tiene uno, ma il check lo dice."""
    config = _cfg(repos=["repo1", "repo2"])

    def _raw(repo, path, ref="main"):
        if path != "registry/registry.json":
            return None
        return json.dumps(
            {
                "schema_version": 2,
                "repo": repo,
                "datasets": [
                    {
                        "slug": "same_slug",
                        "name": "Same",
                        "source_id": f"src_{repo}",
                        "period": {"start": 2020, "end": 2024},
                    }
                ],
            }
        )

    gh = make_github_mock()
    gh.get_raw_file.side_effect = _with_manifest(_raw)

    topic = _r(config, gh=gh).render_topic_index()

    dup = [c for c in topic["checks"] if c["id"] == "duplicate_slug"]
    assert len(dup) == 1
    assert "repo1" in dup[0]["detail"] and "repo2" in dup[0]["detail"]
    assert dup[0]["status"] == "warn"
    assert dup[0]["action"]


def test_topic_index_emits_licenses_only_for_mixed() -> None:
    """Regressione: la lista non esce se lo stato non è mixed, anche se presente."""
    payload = json.loads(sample_sources_dashboard_json())
    for source in payload["sources"]:
        if source["source_id"] == "agcm":
            source["license"] = None
            source["license_status"] = "unknown"
            source["licenses"] = [
                {"id": "cc-by", "title": "CC BY", "url": "https://x/", "items": 1},
                {"id": "iodl-2.0", "title": "IODL", "url": "https://y/", "items": 1},
            ]
    gh = make_github_mock(raw_files={"data/reports/sources_dashboard.json": json.dumps(payload)})

    topic = _r(_cfg(), gh=gh).render_topic_index()

    assert topic["sources"]["agcm"]["license_status"] == "unknown"
    assert "licenses" not in topic["sources"]["agcm"]
    assert "licenses" in topic["sources"]["inps"]


def test_topic_index_schema_rejects_untyped_licenses() -> None:
    """Lo schema tipizza licenses[]: una stringa non deve passare."""
    gh = make_github_mock(
        raw_files={"data/reports/sources_dashboard.json": sample_sources_dashboard_json()}
    )
    topic = _r(_cfg(), gh=gh).render_topic_index()
    topic["sources"]["inps"]["licenses"] = "cc-by, iodl"

    with pytest.raises(ValueError):
        validate_artifact("topic_index", topic)
