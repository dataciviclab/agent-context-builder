"""Source-observatory fetch and parse helpers."""

from __future__ import annotations

from ..github import GitHubCollector
from ..signals import (
    RadarSummary,
    SourceObservatorySignals,
    SourcesDashboard,
    parse_radar_summary,
    parse_source_observatory_signals,
    parse_sources_dashboard,
)


class SourceObservatoryFetcher:
    """Fetch source-observatory artifacts from GitHub raw URLs."""

    def __init__(self, collector: GitHubCollector):
        self.collector = collector
        self._radar_cache: RadarSummary | None | object = _UNSET
        self._catalog_signals_cache: SourceObservatorySignals | None | object = _UNSET
        self._sources_dashboard_cache: SourcesDashboard | None | object = _UNSET

    def fetch_radar_summary(self) -> RadarSummary | None:
        if self._radar_cache is not _UNSET:
            return self._radar_cache  # type: ignore[return-value]
        raw = self.collector.get_raw_file("source-observatory", "data/radar/radar_summary.json")
        if raw is None:
            self._radar_cache = None
            return None
        try:
            result = parse_radar_summary(raw)
        except ValueError as exc:
            self.collector.fetch_errors["source-observatory:radar_summary"] = str(exc)
            result = None
        self._radar_cache = result
        return result

    def fetch_catalog_signals(self) -> SourceObservatorySignals | None:
        if self._catalog_signals_cache is not _UNSET:
            return self._catalog_signals_cache  # type: ignore[return-value]
        raw = self.collector.get_raw_file("source-observatory", "data/catalog/catalog_signals.json")
        if raw is None:
            self._catalog_signals_cache = None
            return None
        try:
            result = parse_source_observatory_signals(raw)
        except ValueError as exc:
            self.collector.fetch_errors["source-observatory:catalog_signals"] = str(exc)
            result = None
        self._catalog_signals_cache = result
        return result

    def fetch_sources_dashboard(self) -> SourcesDashboard | None:
        if self._sources_dashboard_cache is not _UNSET:
            return self._sources_dashboard_cache  # type: ignore[return-value]
        raw = self.collector.get_raw_file(
            "source-observatory", "data/reports/sources_dashboard.json"
        )
        if raw is None:
            self._sources_dashboard_cache = None
            return None
        try:
            result = parse_sources_dashboard(raw)
        except ValueError as exc:
            self.collector.fetch_errors["source-observatory:sources_dashboard"] = str(exc)
            result = None
        self._sources_dashboard_cache = result
        return result


class _Unset:
    pass


_UNSET = _Unset()
