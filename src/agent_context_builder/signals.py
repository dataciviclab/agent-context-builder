"""Signal data models and parsers for pre-computed Lab artifacts.

Registry models (Registry, Dataset, Signal) come from ``lab_connectors.registry``.
This module keeps ACB-specific models: source-observatory signals, radar, analysis, explorer.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

# Re-export registry models for backward compat
from lab_connectors.registry import (  # noqa: F401
    Column,
    Dataset,
    Location,
    Mart,
    Registry,
    Run,
    Signal,
)

# Backward-compat alias
DIRegistry = Registry


# Enum legacy di source-observatory (contratto descritto in
# source-observatory#117, chiusa: health delegata a radar_summary.json, segnali
# drift/inventory in catalog_signals.json). Il producer emette ancora
# ``validated_metrics``; la migrazione dei signal_type è il follow-up H2a.
# Non aggiungere tipi qui d'ufficio: un tipo nuovo deve passare da un
# aggiornamento esplicito del contratto, altrimenti resta un unknown visibile.
KNOWN_SIGNAL_TYPES = frozenset(
    {
        "inventory change",
        "structural drift",
        "missing_data",
        "endpoint unstable",
        "follow-up candidate",
        "no signal",
        "csv_magnet",
        "low signal",
    }
)


def _coerce_metric_value(raw: Any) -> int | None:
    """Normalizza ``metric_value`` dal payload SO (int, float o stringa numerica)."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw
    if isinstance(raw, (float, str)):
        try:
            return int(float(raw))
        except (TypeError, ValueError):
            return None
    return None


@dataclass
class SourceSignal:
    """Single source health signal from source-observatory."""

    source: str
    protocol: str
    signal_type: str
    result: str
    detail: str
    suggested_action: str
    metric_value: int | None = None


@dataclass
class SourceObservatorySignals:
    """Aggregated drift/inventory signals from source-observatory catalog_signals.json."""

    captured_at: str
    sources_checked: int
    signals: list[SourceSignal] = field(default_factory=list)
    unknown_signal_types: tuple[str, ...] = ()

    @property
    def regressions(self) -> list[SourceSignal]:
        """Signals where result == 'regressione' (status degraded from previous run)."""
        return [s for s in self.signals if s.result == "regressione"]

    @property
    def alerts(self) -> list[SourceSignal]:
        """Legacy alias for drift alerts."""
        return self.drift_alerts

    @property
    def drift_alerts(self) -> list[SourceSignal]:
        """Signals that should surface in the catalog drift section."""
        return [
            s
            for s in self.signals
            if s.signal_type
            in ("inventory change", "structural drift", "missing_data", "follow-up candidate")
        ]


def parse_source_observatory_signals(raw: str) -> SourceObservatorySignals:
    """Parse raw JSON string into SourceObservatorySignals."""
    try:
        data: dict[str, Any] = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc

    signals = [
        SourceSignal(
            source=s.get("source", ""),
            protocol=s.get("protocol", ""),
            signal_type=s.get("signal_type", ""),
            result=s.get("result", ""),
            detail=s.get("detail", ""),
            suggested_action=s.get("suggested_action", ""),
            metric_value=_coerce_metric_value(s.get("metric_value")),
        )
        for s in data.get("signals", [])
    ]
    unknown = tuple(
        sorted(
            {
                signal.signal_type
                for signal in signals
                if signal.signal_type and signal.signal_type not in KNOWN_SIGNAL_TYPES
            }
        )
    )

    return SourceObservatorySignals(
        captured_at=data.get("captured_at", "unknown"),
        sources_checked=data.get("sources_checked", len(signals)),
        signals=signals,
        unknown_signal_types=unknown,
    )


@dataclass
class RadarSource:
    """Single source entry from radar_summary.json."""

    id: str
    status: str
    protocol: str
    observation_mode: str
    http_code: str
    last_check: str
    note: str | None = None
    red_streak: int = 0


@dataclass
class RadarSummary:
    """Radar health summary from source-observatory radar_summary.json."""

    generated_at: str
    probe_date: str
    sources_total: int
    green: int
    yellow: int
    red: int
    persistent_red: int = 0
    sources: list[RadarSource] = field(default_factory=list)

    @property
    def unhealthy(self) -> list[RadarSource]:
        return [s for s in self.sources if s.status in ("YELLOW", "RED")]


@dataclass
class SourceStatus:
    """Stato osservato di una fonte, come esposto in ``topic_index.sources``.

    Il modello *è* il contratto: i campi che non servono a un consumatore
    (``avg_readiness``, ``verdict_score``, ``csv_count``, ``publisher``, ...)
    restano in ``sources_dashboard.json`` di source-observatory e non entrano qui.
    """

    source_id: str
    name: str = ""
    protocol: str = ""
    base_url: str | None = None
    portal_url: str | None = None
    license: str | None = None
    license_status: str | None = None
    license_title: str | None = None
    license_url: str | None = None
    license_attribution: str | None = None
    licenses: list[dict[str, Any]] | None = None
    verdict: str | None = None
    freshness_hours: float | None = None
    coverage_probed_pct: float | None = None
    coverage_status: str | None = None
    groups_probed: int | None = None
    groups_total: int | None = None
    last_inventory: str | None = None


@dataclass
class SourcesDashboard:
    """Stato delle fonti da ``sources_dashboard.json`` di source-observatory."""

    generated_at: str
    sources: list[SourceStatus] = field(default_factory=list)


@dataclass
class Analysis:
    """Public analysis / dataset page from the data-explorer editorial manifest."""

    slug: str
    name: str
    datasets: list[str] = field(default_factory=list)
    discussion: int | None = None
    issue: int | None = None
    path: str = ""
    status: str = "active"
    description: str = ""
    source: str = ""
    period: str | None = None


def parse_radar_summary(raw: str) -> RadarSummary:
    try:
        data: dict[str, Any] = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc

    counts = data.get("status_counts", {})
    sources = [
        RadarSource(
            id=s.get("id", ""),
            status=s.get("status", ""),
            protocol=s.get("protocol", ""),
            observation_mode=s.get("observation_mode", ""),
            http_code=s.get("http_code", "-"),
            last_check=s.get("last_check", ""),
            note=s.get("note"),
            red_streak=s.get("red_streak", 0),
        )
        for s in data.get("sources", [])
    ]

    return RadarSummary(
        generated_at=data.get("generated_at", "unknown"),
        probe_date=data.get("probe_date", "unknown"),
        sources_total=data.get("sources_total", len(sources)),
        green=counts.get("GREEN", 0),
        yellow=counts.get("YELLOW", 0),
        red=counts.get("RED", 0),
        persistent_red=data.get("persistent_red", 0),
        sources=sources,
    )


def parse_sources_dashboard(raw: str) -> SourcesDashboard:
    """Parse ``sources_dashboard.json`` (report v2).

    ``coverage_pct`` è l'alias legacy di ``coverage_probed_pct`` (H5): si legge
    quello nuovo, con fallback sul vecchio.
    """
    try:
        data: dict[str, Any] = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc

    sources = [
        SourceStatus(
            source_id=s.get("source_id", ""),
            name=s.get("name", ""),
            protocol=s.get("protocol", ""),
            base_url=s.get("base_url"),
            portal_url=s.get("portal_url"),
            license=s.get("license"),
            license_status=s.get("license_status"),
            license_title=s.get("license_title"),
            license_url=s.get("license_url"),
            license_attribution=s.get("license_attribution"),
            licenses=s.get("licenses"),
            verdict=s.get("verdict"),
            freshness_hours=s.get("freshness_hours"),
            coverage_probed_pct=s.get("coverage_probed_pct", s.get("coverage_pct")),
            coverage_status=s.get("coverage_status"),
            groups_probed=s.get("groups_probed", s.get("scored_items")),
            groups_total=s.get("groups_total"),
            last_inventory=s.get("last_inventory"),
        )
        for s in data.get("sources", [])
    ]
    return SourcesDashboard(
        generated_at=data.get("generated_at", "unknown"),
        sources=sources,
    )
