"""Contract tests: single version source and machine-readable schemas."""

from __future__ import annotations

from pathlib import Path

import pytest

from agent_context_builder.contract import (
    BOOTSTRAP_FORMAT_VERSION,
    TOPIC_INDEX_SCHEMA_VERSION,
    TRIAGE_SCHEMA_VERSION,
    load_schema,
    validate_artifact,
)

ROOT = Path(__file__).resolve().parents[1]


def test_version_constants():
    assert TOPIC_INDEX_SCHEMA_VERSION == 8
    assert TRIAGE_SCHEMA_VERSION == 2
    assert BOOTSTRAP_FORMAT_VERSION == 1


def test_docs_use_current_versions():
    """README, CONTRIBUTING, schema docs e docstring non possono divergere."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"`topic_index.json` | v{TOPIC_INDEX_SCHEMA_VERSION}" in readme
    assert f"`workspace_triage.json` | v{TRIAGE_SCHEMA_VERSION}" in readme

    contributing = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    assert f"`topic_index.json` | JSON v{TOPIC_INDEX_SCHEMA_VERSION}" in contributing
    assert f"`workspace_triage.json` | JSON v{TRIAGE_SCHEMA_VERSION}" in contributing

    topic_doc = (ROOT / "schemas" / "topic_index.md").read_text(encoding="utf-8")
    assert f"# topic_index.json — Schema v{TOPIC_INDEX_SCHEMA_VERSION}" in topic_doc

    triage_doc = (ROOT / "schemas" / "workspace_triage.md").read_text(encoding="utf-8")
    assert f"# workspace_triage.json — Schema v{TRIAGE_SCHEMA_VERSION}" in triage_doc

    navigation = (ROOT / "src" / "agent_context_builder" / "navigation.py").read_text(
        encoding="utf-8"
    )
    assert f"schema v{TOPIC_INDEX_SCHEMA_VERSION}" in navigation


def test_schemas_load():
    assert load_schema("topic_index")["title"] == "topic_index.json"
    assert load_schema("workspace_triage")["title"] == "workspace_triage.json"


def test_schema_version_constants_match_contract():
    """Il const dello schema non può divergere dalla costante Python."""
    topic = load_schema("topic_index")
    triage = load_schema("workspace_triage")
    assert topic["properties"]["schema_version"]["const"] == TOPIC_INDEX_SCHEMA_VERSION
    assert triage["properties"]["schema_version"]["const"] == TRIAGE_SCHEMA_VERSION


def test_additive_blocks_are_not_required():
    """sources/usage restano additivi: un v8 senza di loro deve valere."""
    required = set(load_schema("topic_index")["required"])
    assert "sources" not in required
    assert "usage" not in required


def test_unknown_schema_raises():
    with pytest.raises(ValueError, match="Unknown artifact schema"):
        load_schema("nope")


def test_validate_rejects_invalid_payload():
    with pytest.raises(ValueError, match="does not match its schema"):
        validate_artifact("topic_index", {"schema_version": TOPIC_INDEX_SCHEMA_VERSION})
