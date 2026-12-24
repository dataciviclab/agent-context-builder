"""Shared fixtures for agent-context-builder tests.

Provides ``fake_http`` for injecting ``FakeHttpClient`` into
``DiscussionCollector`` and ``GitHubCollector``, plus convenience
fixtures for config, git state, and mock collectors.

Factory functions and sample data for render tests are also defined here —
they are importable from conftest (``from tests.conftest import ...``).
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from agent_context_builder.config import Config
from agent_context_builder.git_local import GitLocalCollector, GitState
from agent_context_builder.github import GitHubCollector

# ------------------------------------------------------------------
# Fake HTTP client
# ------------------------------------------------------------------


@pytest.fixture
def fake_http():
    """A clean ``FakeHttpClient`` instance.

    Usage::

        def test_discussions(fake_http):
            from lab_connectors.http import HttpResult
            from lab_connectors.testing import fake_response

            fake_http.responses["https://api.github.com/graphql"] = HttpResult(
                response=fake_response(200, json_data={...}), err=None,
            )
            collector = DiscussionCollector("org", "token", http_client=fake_http)
            collector.get_discussions(["repo"])
            assert fake_http.requests  # request log available
    """
    from lab_connectors.testing import FakeHttpClient

    return FakeHttpClient()


# ------------------------------------------------------------------
# Config fixtures
# ------------------------------------------------------------------


@pytest.fixture
def minimal_config() -> Config:
    """A ``Config`` with minimal required fields."""
    return Config(workspace_root=None, github_org="test-org", repos=["repo1"])


@pytest.fixture
def local_config(tmp_path) -> Config:
    """A ``Config`` with a workspace root (local git state enabled)."""
    return Config(
        workspace_root=tmp_path,
        github_org="test-org",
        repos=["repo1", "repo2"],
        topics={},
    )


# ------------------------------------------------------------------
# Git state fixtures
# ------------------------------------------------------------------


_UNAVAILABLE = GitState(
    available=False,
    reason="path_not_found",
    dirty=None,
    current_branch=None,
    branches_ahead=[],
    untracked_files=0,
)


@pytest.fixture
def git_unavailable() -> dict[str, GitState]:
    """All repos in unavailable state."""
    return {"repo1": _UNAVAILABLE, "repo2": _UNAVAILABLE}


# ------------------------------------------------------------------
# Mock collector helpers (for render tests)
# ------------------------------------------------------------------


@pytest.fixture
def mock_github_collector():
    """``MagicMock(spec=GitHubCollector)`` — for unit tests that don't need real HTTP."""
    return MagicMock(spec=GitHubCollector)


@pytest.fixture
def mock_git_collector():
    """``MagicMock`` mimicking ``GitLocalCollector`` for unit tests."""
    m = MagicMock()
    m.collector_warning.return_value = None
    return m


# ------------------------------------------------------------------
# Factory functions for render tests
# ------------------------------------------------------------------


_EDITORIAL_MANIFEST_PATH = "catalog/editorial-manifest.json"
DEFAULT_EDITORIAL_MANIFEST = json.dumps(
    {"schema_version": 1, "themes": [], "cards": [], "pages": [], "provenance": []}
)
_UNSET = object()


def make_github_mock(
    prs=None,
    issues=None,
    fetch_errors=None,
    raw_file=None,
    repos_info=None,
    list_files=None,
    raw_files=None,
    manifest=_UNSET,
):
    """Build a ``MagicMock(spec=GitHubCollector)`` with configured returns.

    Handles ``collector_warning`` derivation from *fetch_errors*.
    Per default risponde con un manifest editoriale valido e vuoto a
    ``data-explorer`` (obbligatorio dal 24/12); *manifest=None* lo lascia
    mancare, *manifest=<json>* lo sostituisce.
    """
    m = MagicMock(spec=GitHubCollector)
    m.get_prs.return_value = prs or []
    m.get_issues.return_value = issues or []
    m.fetch_errors = fetch_errors or {}
    table = dict(raw_files) if raw_files is not None else {}
    effective_manifest = DEFAULT_EDITORIAL_MANIFEST if manifest is _UNSET else manifest
    if effective_manifest is not None and _EDITORIAL_MANIFEST_PATH not in table:
        table[_EDITORIAL_MANIFEST_PATH] = effective_manifest

    def _get_raw_file(repo, path, ref="main"):
        if path in table:
            return table[path]
        return raw_file

    m.get_raw_file.side_effect = _get_raw_file
    m.get_repos_info.return_value = repos_info or {}
    m.list_files.return_value = list_files if list_files is not None else []
    errors = fetch_errors or {}
    if errors:
        msgs = " ".join(errors.values()).lower()
        if "403" in msgs or "rate limit" in msgs:
            m.collector_warning.return_value = (
                "GitHub rate-limit or auth error "
                f"({len(errors)} collector(s) affected) - data may be incomplete"
            )
        else:
            m.collector_warning.return_value = (
                f"GitHub fetch error ({len(errors)} collector(s) affected) - data may be incomplete"
            )
    else:
        m.collector_warning.return_value = None
    return m


def make_git_mock(repos_state=None):
    """Build a ``MagicMock(spec=GitLocalCollector)``."""
    m = MagicMock(spec=GitLocalCollector)
    m.get_repos_state.return_value = repos_state or {}
    return m


# ------------------------------------------------------------------
# Sample data for render / signals tests
# ------------------------------------------------------------------


def sample_so_json(drift: bool = False) -> str:
    """Simulate ``catalog_signals.json`` from source-observatory."""
    signals = []
    if drift:
        signals.append(
            {
                "source": "inps",
                "protocol": "ckan",
                "signal_type": "inventory change",
                "result": "inventory change",
                "detail": "Delta inventario +8 rispetto alla baseline.",
                "suggested_action": "verificare se variazione attesa",
            }
        )
    signals.append(
        {
            "source": "istat_sdmx",
            "protocol": "sdmx",
            "signal_type": "no signal",
            "result": "stabile",
            "detail": "ok",
            "suggested_action": "nessuna",
        }
    )
    return json.dumps(
        {
            "captured_at": "2026-04-12",
            "sources_checked": len(signals),
            "signals": signals,
        }
    )


def sample_sources_dashboard_json() -> str:
    """Simulate ``sources_dashboard.json`` (report v2) from source-observatory."""
    return json.dumps(
        {
            "generated_at": "2026-12-03T19:53:34+00:00",
            "report_version": 2,
            "total_sources": 4,
            "summary": {"by_verdict": {"STABLE": 1, "INVENTORY_CHANGED": 1}},
            "sources": [
                {
                    "source_id": "agcm",
                    "name": "AGCM — Open Data",
                    "protocol": "ckan",
                    "radar": "GREEN",
                    "verdict": "INVENTORY_CHANGED",
                    "freshness_hours": 0.3,
                    "coverage_probed_pct": 0.5,
                    "coverage_status": "partial",
                    "groups_probed": 5,
                    "groups_total": 1086,
                    "datasets_in_use": 0,
                    "inventory_items": 1141,
                    "readiness_applicable": True,
                    "last_inventory": "2026-12-03T19:46:19+00:00",
                    "license": "cc-by-4.0",
                    "license_status": "declared",
                    "license_title": "CC BY 4.0",
                    "license_url": "https://creativecommons.org/licenses/by/4.0/",
                },
                {
                    "source_id": "mur_ustat",
                    "name": "MUR — USTAT",
                    "protocol": "ckan",
                    "radar": "GREEN",
                    "verdict": "STALE",
                    "freshness_hours": 743.0,
                    "coverage_probed_pct": 0.0,
                    "coverage_status": "none",
                    "groups_probed": 0,
                    "groups_total": 0,
                    "datasets_in_use": 4,
                    "inventory_items": 70,
                    "readiness_applicable": False,
                    "last_inventory": "2026-11-02T11:26:46+00:00",
                },
                {
                    "source_id": "inps",
                    "name": "INPS — API",
                    "protocol": "rest",
                    "radar": "GREEN",
                    "verdict": "HEALTH_ONLY",
                    "freshness_hours": None,
                    "coverage_probed_pct": None,
                    "coverage_status": "unknown_denominator",
                    "groups_probed": 0,
                    "groups_total": 0,
                    "datasets_in_use": 21,
                    "inventory_items": 0,
                    "readiness_applicable": False,
                    "last_inventory": None,
                    "source_kind": "api",
                    "observation_mode": "radar-only",
                    "license": None,
                    "license_status": "mixed",
                    "licenses": [
                        {"id": "cc-by", "title": "CC BY", "url": "https://x/cc-by/", "items": 2393},
                        {
                            "id": "iodl-2.0",
                            "title": "IODL 2.0",
                            "url": "https://x/iodl/",
                            "items": 104,
                        },
                    ],
                },
                {
                    "source_id": "anac",
                    "name": "ANAC — Open Data",
                    "protocol": "ckan",
                    "radar": "GREEN",
                    "verdict": "STABLE",
                    "freshness_hours": 0.3,
                    "coverage_probed_pct": 97.9,
                    "coverage_status": "partial",
                    "groups_probed": 47,
                    "groups_total": 48,
                    "datasets_in_use": 15,
                    "inventory_items": 70,
                    "readiness_applicable": True,
                    "last_inventory": "2026-12-03T19:46:19+00:00",
                },
            ],
        }
    )


def sample_di_registry_json() -> str:
    """Simulate ``registry.json`` (schema v1) from dataset-incubator."""
    return json.dumps(
        {
            "schema_version": 1,
            "repo": "dataset-incubator",
            "source_repo": "dataciviclab/dataset-incubator",
            "updated_at": "2026-04-14",
            "datasets": [
                {
                    "slug": "irpef_comunale",
                    "name": "IRPEF Comunale",
                    "stage": "published",
                    "period": {"start": 2022, "end": 2023},
                    "location": {
                        "type": "gcs",
                        "path": "gs://dataciviclab-clean/irpef/irpef.parquet",
                    },
                    "columns": [
                        {"name": "anno", "role": "dimension"},
                        {"name": "comune", "role": "dimension"},
                        {"name": "imposta", "role": "metric"},
                    ],
                },
                {
                    "slug": "draft_dataset",
                    "name": "Draft Dataset",
                    "stage": "incubating",
                    "columns": [],
                },
            ],
            "marts": [],
            "signals": [
                {
                    "id": "irpef-comunale",
                    "status": "ok",
                    "label": "irpef-comunale",
                    "detail": "mart: si",
                    "action": "",
                },
                {
                    "id": "ispra-ru-base",
                    "status": "warn",
                    "label": "ispra-ru-base",
                    "detail": "nessun mart SQL",
                    "action": "aggiungere mart SQL",
                },
            ],
            "codelists": {
                "schema_version": 1,
                "source_repo": "dataciviclab/dataset-incubator",
                "codelists": {},
            },
            "entities": {
                "generated_from": "sample",
                "entities": {},
                "bridges": [],
                "summary": {},
            },
        }
    )


def sample_second_registry_json() -> str:
    """Simulate a second repo's ``registry.json`` for cross-repo tests."""
    return json.dumps(
        {
            "schema_version": 1,
            "repo": "repo2",
            "source_repo": "test-org/repo2",
            "updated_at": "2026-08-08",
            "datasets": [
                {
                    "slug": "repo2_ds",
                    "name": "Repo2 Dataset",
                    "stage": "incubating",
                    "location": {"type": "gcs", "path": "gs://bucket/repo2_ds"},
                    "columns": [],
                },
            ],
            "marts": [{"slug": "repo2_mart"}],
            "signals": [{"id": "repo2_signal"}],
            "codelists": {
                "schema_version": 1,
                "source_repo": "test-org/repo2",
                "codelists": {"c1": {}},
            },
            "entities": {
                "generated_from": "sample",
                "entities": {"e1": {}},
                "bridges": [],
                "summary": {},
            },
        }
    )
