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
) -> Mart:
    return Mart(slug=slug, dataset=dataset, layout=layout, location=Location(path=path))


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
            "layout": "year",
            "location": {
                "type": "gcs",
                "path": "gs://mart/ds/table.parquet",
                "multi_file": True,
            },
        }

    def test_missing_location_is_omitted(self):
        index = build_marts_index([_mart("ds__rotto", "ds", path="")])
        assert index["ds__rotto"] == {"dataset": "ds", "layout": "flat"}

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
