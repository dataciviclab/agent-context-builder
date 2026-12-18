"""Test per la vista mart del topic_index: ``build_marts_index`` e ``marts_checks``."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from lab_connectors.registry.models import Location, Mart

from agent_context_builder.navigation import build_marts_index, marts_checks

pytestmark = pytest.mark.pure_unit


def _ds(slug: str, refs: list[str] | None = None) -> SimpleNamespace:
    return SimpleNamespace(slug=slug, mart_refs=refs or [])


def _mart(
    slug: str,
    dataset: str,
    *,
    layout: str = "flat",
    path: str = "gs://mart/ds/table.parquet",
    table: str | None = None,
    primary_key: list[str] | None = None,
) -> Mart:
    return Mart(
        slug=slug,
        dataset=dataset,
        table=table if table is not None else slug.split("__", 1)[-1],
        layout=layout,
        location=Location(path=path),
        primary_key=primary_key or [],
    )


class TestBuildMartsIndex:
    def test_shape(self):
        index = build_marts_index(
            [
                _mart("ds__annuale", "ds", layout="year"),
                _mart("ds__flat", "ds"),
            ]
        )

        assert set(index) == {"ds__annuale", "ds__flat"}
        assert index["ds__annuale"] == {
            "dataset": "ds",
            "table": "annuale",
            "layout": "year",
            "location": {
                "type": "gcs",
                "path": "gs://mart/ds/table.parquet",
                "multi_file": True,
            },
        }
        # primary_key omessa quando il registry non la dichiara
        assert "primary_key" not in index["ds__annuale"]

    def test_primary_key_projected_when_present(self):
        index = build_marts_index([_mart("ds__annuale", "ds", primary_key=["anno", "regione"])])
        assert index["ds__annuale"]["primary_key"] == ["anno", "regione"]

    def test_empty_primary_key_is_omitted(self):
        index = build_marts_index([_mart("ds__flat", "ds", primary_key=[])])
        assert "primary_key" not in index["ds__flat"]

    def test_table_falls_back_to_slug_suffix(self):
        index = build_marts_index([_mart("ds__x", "ds", table="")])
        assert index["ds__x"]["table"] == "x"

    def test_missing_location_is_omitted(self):
        index = build_marts_index([_mart("ds__rotto", "ds", path="")])
        assert index["ds__rotto"] == {"dataset": "ds", "table": "rotto", "layout": "flat"}

    def test_duplicate_slug_keeps_the_first(self):
        index = build_marts_index(
            [_mart("ds__x", "ds", path="gs://a"), _mart("ds__x", "altro", path="gs://b")]
        )
        assert index["ds__x"]["dataset"] == "ds"
        assert len(index) == 1


class TestMartsChecks:
    def test_clean_registry_has_no_checks(self):
        checks = marts_checks(
            [_ds("ds", ["ds__x"])],
            [_mart("ds__x", "ds")],
            {"ds": "repo-a"},
        )
        assert checks == []

    def test_orphan_mart_ref(self):
        checks = marts_checks([_ds("ds", ["ds__mancante"])], [], {"ds": "repo-a"})
        assert [c["id"] for c in checks] == ["mart_ref_orphan"]
        assert checks[0]["repo"] == "repo-a"
        assert "ds__mancante" in checks[0]["detail"]

    def test_mart_without_dataset(self):
        checks = marts_checks([], [_mart("fantasma__x", "fantasma")], {"fantasma": "repo-b"})
        assert "mart_without_dataset" in [c["id"] for c in checks]
        assert checks[0]["repo"] == "repo-b"

    def test_duplicate_mart_slug_names_both_repos(self):
        checks = marts_checks(
            [_ds("ds"), _ds("altro")],
            [_mart("ds__x", "ds"), _mart("ds__x", "altro")],
            {"ds": "repo-a", "altro": "repo-b"},
        )
        dup = [c for c in checks if c["id"] == "mart_slug_duplicate"]
        assert len(dup) == 1
        assert dup[0]["repo"] == "repo-a"
        assert dup[0]["also_in"] == "repo-b"
        assert "repo-a" in dup[0]["detail"]
        assert "repo-b" in dup[0]["detail"]

    def test_mart_without_location(self):
        checks = marts_checks([], [_mart("ds__x", "ds", path="")], {"ds": "repo-a"})
        assert "mart_without_location" in [c["id"] for c in checks]
