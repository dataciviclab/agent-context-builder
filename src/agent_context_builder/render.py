"""Render output artifacts."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from lab_connectors.registry import to_url_slug

from .config import Config
from .contract import (
    BOOTSTRAP_FORMAT_VERSION,
    TOPIC_INDEX_SCHEMA_VERSION,
    TRIAGE_SCHEMA_VERSION,
)
from .discussions import DiscussionCollector
from .git_local import GitLocalCollector
from .github import GitHubCollector
from .navigation import (
    build_domains,
    build_explorer_themes,
    build_marts_index,
    build_repo_cards,
    build_reverse_indexes,
    build_usage,
    category_to_domain,
    marts_checks,
)
from .signals import (
    Analysis,
    DIRegistry,
    RadarSummary,
    SourceObservatorySignals,
)
from .sources.explorer import ExplorerFetcher
from .sources.registry import RegistryFetcher
from .sources.so import SourceObservatoryFetcher
from .triage import build_workspace_triage


class Renderer:
    """Render context artifacts."""

    def __init__(
        self,
        config: Config,
        github_collector: GitHubCollector,
        git_collector: GitLocalCollector,
        discussion_collector: DiscussionCollector | None = None,
        fixed_timestamp: str | None = None,
    ):
        """Initialize renderer.

        Args:
            config: Configuration object
            github_collector: GitHub collector instance
            git_collector: Git local collector instance
            discussion_collector: Discussion collector instance (optional; requires token)
            fixed_timestamp: Fixed ISO timestamp for deterministic output (optional, for testing)
        """
        self.config = config
        self.github_collector = github_collector
        self.git_collector = git_collector
        self.discussion_collector = discussion_collector
        self.fixed_timestamp = fixed_timestamp or datetime.now().isoformat()
        self._so_fetcher = SourceObservatoryFetcher(self.github_collector)
        self._explorer_fetcher = ExplorerFetcher(self.github_collector)
        self._registry_fetcher = RegistryFetcher(
            self.github_collector, local_root=self.config.workspace_root
        )

    def render_session_bootstrap(self) -> str:
        """Render session_bootstrap.md — compact signal-oriented overview.

        Target: ~30 lines. Only actionable signals + summary counts.
        Details live in workspace_triage.json and topic_index.json.
        """
        lines = []
        lines.append("# Session Bootstrap")
        lines.append("")
        lines.append(f"**Generated**: {self.fixed_timestamp}")
        lines.append(
            f"**Artifacts**: topic_index v{TOPIC_INDEX_SCHEMA_VERSION} · "
            f"triage v{TRIAGE_SCHEMA_VERSION} · bootstrap v{BOOTSTRAP_FORMAT_VERSION}"
        )
        if self.config.workspace_root:
            lines.append(f"**Workspace**: {self.config.workspace_root}")

        # Degradation warning first
        collector_warn = self.github_collector.collector_warning()
        if collector_warn:
            lines.append(f"> ⚠️ {collector_warn}")
        lines.append("")

        # ── STATUS LINE ───────────────────────────────────────────────────
        status_parts: list[str] = []

        # Radar
        radar = self._fetch_radar_summary()
        if radar is not None:
            status_parts.append(f"Radar: {radar.sources_total} fonti GREEN {radar.green}")
            if radar.red > 0:
                status_parts[-1] += f" · RED {radar.red}"

        # Pipeline (dal registry: datasets + anomalie/checks)
        registry_summaries = self._registry_fetcher.fetch(self.config.repos)
        available_repos = [r for r, reg in registry_summaries.items() if reg is not None]
        total_datasets = sum(len(reg.datasets) for _, reg in registry_summaries.items() if reg)
        if available_repos:
            status_parts.append(f"Registry: {len(available_repos)} repo · {total_datasets} dataset")

        if status_parts:
            lines.append("## Stato")
            lines.append("")
            lines.append(" · ".join(status_parts))
            lines.append("")

        # ── ACTIONABLE ────────────────────────────────────────────────────
        actionable_items: list[str] = []

        # PRs (only actionable, max 5)
        prs = self.github_collector.get_prs(self.config.repos)
        feature_prs = [pr for pr in prs if pr.actionable]
        dep_count = len([pr for pr in prs if not pr.actionable])
        for pr in feature_prs[:5]:
            actionable_items.append(f"- [PR] {pr.repo}#{pr.number}: {pr.title}")
        if dep_count:
            actionable_items.append(f"- [PR] {dep_count} dependabot bump (skipped)")

        # Source drift (only if actionable)
        so = self._fetch_source_observatory_signals()
        if so is not None:
            for alert in so.drift_alerts[:3]:
                action = (
                    f" → {alert.suggested_action}"
                    if alert.suggested_action not in ("nessuna", "")
                    else ""
                )
                actionable_items.append(f"- [Fonte] {alert.source}: {alert.signal_type}{action}")
            if so.unknown_signal_types:
                actionable_items.append(
                    "- [Fonte] contratto segnali SO non riconosciuto: "
                    + ", ".join(so.unknown_signal_types)
                )

        # Anomalie di struttura dai registry (v2 `checks`; v1 `signals`)
        for repo, reg in registry_summaries.items():
            if reg is None:
                continue
            checks = reg.checks or [
                {"id": sig.id, "status": sig.status, "detail": sig.detail}
                for sig in reg.signals
                if sig.status in ("error", "warn")
            ]
            for check in checks:
                status = check.get("status")
                if status in ("error", "warn"):
                    detail = check.get("detail", "")
                    actionable_items.append(
                        f"- [Pipeline] {repo}/{check.get('id')}: {status} — {detail}"
                    )

        if actionable_items:
            lines.append("## Richiede attenzione")
            lines.append("")
            lines.extend(actionable_items)
            lines.append("")

        # ── ANALYSES ──────────────────────────────────────────────────────
        analyses = self._fetch_explorer_analyses()
        if analyses:
            active = [a for a in analyses if a.status in ("active", "published")]
            if active:
                with_disc = sorted(
                    [a for a in active if a.discussion is not None],
                    key=lambda a: a.discussion or 0,
                    reverse=True,
                )
                recent = with_disc[:3] if with_disc else active[:3]
                refs = ", ".join(
                    f"{a.slug} (#{a.discussion})" if a.discussion else a.slug for a in recent
                )
                lines.append(f"## Analisi pubbliche ({len(active)})")
                lines.append("")
                lines.append(f"Ultime pagine Explorer: {refs}")
                lines.append("")

        # ── INFRA (compact) ───────────────────────────────────────────────
        repos_state = self.git_collector.get_repos_state(self.config.repos)
        dirty_repos = [r for r, s in repos_state.items() if s.available and s.dirty]
        ahead_repos = [r for r, s in repos_state.items() if s.available and s.branches_ahead]
        if dirty_repos or ahead_repos:
            infra_parts: list[str] = []
            if dirty_repos:
                infra_parts.append(f"dirty: {', '.join(dirty_repos)}")
            if ahead_repos:
                infra_parts.append(f"ahead: {', '.join(ahead_repos)}")
            lines.append("## Infra")
            lines.append("")
            lines.append(f"Repos locali: {' · '.join(infra_parts)}")
            lines.append("")

        return "\n".join(lines)

    def _fetch_radar_summary(self) -> RadarSummary | None:
        return self._so_fetcher.fetch_radar_summary()

    def _fetch_source_observatory_signals(self) -> SourceObservatorySignals | None:
        return self._so_fetcher.fetch_catalog_signals()

    def render_workspace_triage(self) -> dict[str, Any]:
        """Render workspace_triage.json.

        Returns:
            Dictionary with triage data
        """
        return build_workspace_triage(
            self.config,
            self.github_collector,
            self.git_collector,
            self.discussion_collector,
            self.fixed_timestamp,
            so_fetcher=self._so_fetcher,
            registry_fetcher=self._registry_fetcher,
        )

    def _fetch_di_registry(
        self,
    ) -> tuple[DIRegistry, dict[str, str], list[dict[str, Any]], dict[str, str]] | None:
        """Fetch and merge registries from ALL repos (v1 e v2).

        Returns (merged_registry, slug_to_repo, checks, repo_updated) or None.
        slug_to_repo maps dataset slug → repo name (for registry_source);
        ``checks`` sono le anomalie (v2) arricchite col repo di provenienza;
        ``repo_updated`` è la data di aggiornamento del registry per repo.
        """
        registries = self._registry_fetcher.fetch(self.config.repos)
        merged = DIRegistry(schema_version=1, repo="merged")
        slug_to_repo: dict[str, str] = {}
        slug_repos: dict[str, list[str]] = {}
        checks: list[dict[str, Any]] = []
        repo_updated: dict[str, str] = {}
        for repo_name, reg in registries.items():
            if reg is None:
                continue
            if reg.updated_at:
                repo_updated[repo_name] = reg.updated_at
            for ds in reg.datasets:
                slug_to_repo[ds.slug] = repo_name
                slug_repos.setdefault(ds.slug, []).append(repo_name)
            merged.datasets.extend(reg.datasets)
            merged.marts.extend(reg.marts)
            merged.signals.extend(reg.signals)
            if isinstance(reg.checks, list):
                checks.extend({**check, "repo": repo_name} for check in reg.checks)
            if isinstance(reg.entities, dict):
                merged.entities.update(reg.entities)
            if isinstance(reg.codelists, list):
                merged.codelists.extend(reg.codelists)
        # Slug definito in più repo: il topic_index ne tiene uno solo (by_slug),
        # gli altri spariscono in silenzio. Meglio un check esplicito.
        for slug, repos in sorted(slug_repos.items()):
            unique = sorted(set(repos))
            if len(unique) > 1:
                checks.append(
                    {
                        "id": "duplicate_slug",
                        "status": "warn",
                        "detail": (
                            f"«{slug}» è definito in più repo ({', '.join(unique)}); "
                            f"by_slug tiene la voce di {slug_to_repo[slug]}, le altre "
                            "non sono raggiungibili per slug."
                        ),
                        "action": "consolida lo slug in un repo o rinominalo nell'altro",
                        "repo": slug_to_repo[slug],
                    }
                )
        if not merged.datasets:
            return None
        return merged, slug_to_repo, checks, repo_updated

    def render_topic_index(self) -> dict[str, Any]:
        """Render topic_index.json (schema v8 — navigation index).

        Novità v8 (registry v2): niente ``stage`` (``published`` = il dataset ha
        una pagina Explorer — ``src/dataset/`` o una scheda ``catalog/cards/``),
        ``partitions``
        e ``last_run`` per dataset, ``clean_rows`` = somma delle partizioni,
        ``checks`` a livello root.

        Returns:
            - repos: description/url + role, domain, dataset counts, sources
            - datasets: all datasets grouped by source_id (backward compat)
            - domains: editorial themes with linked repos/datasets
            - explorer_themes: compact themes for lab-dashboard Grafo
            - operational_topics: YAML-defined topics for agent navigation
            - analyses: public pages from data-explorer src/dataset/
            - analyses_by_dataset: reverse lookup dataset → analyses
            - checks: anomalie di struttura (vuoto = tutto a posto)
            - by_repo / by_domain / by_slug: precomputed reverse indexes
        """
        # Repos with description from GitHub
        repos_info = self.github_collector.get_repos_info(self.config.repos)

        # ── Analyses / public pages from data-explorer ───────────────────
        # Prima dei dataset: `published` è definito dalla presenza di una
        # pagina Explorer (il vecchio `stage` del registry era editoriale e
        # stale: 33 published su 547 con parquet leggibile).
        analyses_list: list[dict[str, Any]] = []
        analyses_by_dataset: dict[str, list[str]] = {}
        # Pubblicato = pagina dataset (analyses) **o** scheda (`/schede/{slug}`):
        # le due superfici di data-explorer. Senza le schede, dataset come
        # `istat_pil_territoriale` risultavano non pubblicati mentre hanno una
        # pagina pubblica (e la dashboard ne contava meno).
        schede = self._explorer_fetcher.fetch_schede()
        analyses = self._fetch_explorer_analyses()
        for a in analyses:
            ae: dict[str, Any] = {
                "slug": a.slug,
                "name": a.name,
                "datasets": a.datasets,
                "status": a.status,
            }
            if a.description:
                ae["description"] = a.description
            if a.source:
                ae["source"] = a.source
            if a.period:
                ae["period"] = a.period
            if a.discussion is not None:
                ae["discussion"] = a.discussion
            if a.issue is not None:
                ae["issue"] = a.issue
            analyses_list.append(ae)
            for ds_slug in a.datasets:
                analyses_by_dataset.setdefault(ds_slug, []).append(a.slug)

        # Datasets grouped by source — full details for downstream consumers
        result_catalog = self._fetch_di_registry()
        datasets_by_source: dict[str, list[dict[str, Any]]] = {}
        flat_datasets: list[dict[str, Any]] = []
        checks: list[dict[str, Any]] = []
        repo_updated: dict[str, str] = {}
        marts_index: dict[str, dict[str, Any]] = {}
        if result_catalog:
            catalog, slug_to_repo, checks, repo_updated = result_catalog
            # Compat v1: `last_run`/righe stavano nei signals; ora nel dataset.
            # Chiave = slug del dataset: gli id dei signals compose sono
            # prefissati (`compose:anac_cross`) e senza lo strip restavano
            # 46 dataset senza freschezza.
            legacy_run: dict[str, Any] = {}
            for sig in catalog.signals:
                if sig.run is None:
                    continue
                key = str(sig.label or sig.id).rsplit(":", 1)[-1]
                legacy_run.setdefault(key, sig.run)

            for ds in catalog.datasets:
                source = ds.source_id or ds.source or "unknown"
                run = ds.last_run or legacy_run.get(ds.slug)
                clean_rows = ds.clean_rows
                if clean_rows is None:
                    legacy = legacy_run.get(ds.slug)
                    if legacy is not None:
                        clean_rows = legacy.output_rows.get("clean")

                entry: dict[str, Any] = {
                    "slug": ds.slug,
                    "url_slug": to_url_slug(ds.slug),
                    "name": ds.name or ds.slug,
                    "source_id": ds.source_id,
                    "period": ds.period,
                    "registry_source": slug_to_repo.get(ds.slug, ""),
                    "published": bool(analyses_by_dataset.get(ds.slug) or ds.slug in schede),
                }
                # Omit-if-empty: il topic_index è un artefatto distribuito,
                # i campi vuoti si pagano su ogni consumer (regola registry v2).
                for key, value in (
                    ("description", ds.description),
                    ("source", ds.source),
                    ("tags", ds.tags),
                    ("category", ds.category),
                ):
                    if value:
                        entry[key] = value
                if ds.partitions:
                    entry["partitions"] = dict(ds.partitions)
                if clean_rows is not None:
                    entry["clean_rows"] = clean_rows
                if run is not None:
                    entry["last_run"] = {
                        "at": run.started_at,
                        "year": run.year,
                        "status": run.status,
                    }
                if ds.location and ds.location.path:
                    entry["location"] = {
                        "type": ds.location.type,
                        "path": ds.location.path,
                        "multi_file": ds.location.multi_file,
                    }
                if ds.columns:
                    columns: list[dict[str, Any]] = []
                    for c in ds.columns:
                        col: dict[str, Any] = {"name": c.name, "type": c.type, "role": c.role}
                        if c.semantic_type:
                            col["semantic_type"] = c.semantic_type
                        if c.description:
                            col["description"] = c.description
                        columns.append(col)
                    entry["columns"] = columns
                if ds.mart_refs:
                    entry["mart_refs"] = ds.mart_refs
                datasets_by_source.setdefault(source, []).append(entry)
                flat_datasets.append(entry)

        # Mart: vista di query (location già risolta da LC) + reconciliation
        # con mart_refs. Stanno qui, non nei consumer: a query time non si
        # carica il registry del repo produttore.
        if result_catalog:
            marts_index = build_marts_index(catalog.marts)
            checks.extend(marts_checks(catalog.datasets, catalog.marts, slug_to_repo))

        # Editorial themes + navigation graph
        themes = self._explorer_fetcher.fetch_themes()
        cat_map = category_to_domain(themes)
        domains = build_domains(themes, flat_datasets, cat_map)
        explorer_themes = build_explorer_themes(themes, flat_datasets, cat_map)
        repo_cards = build_repo_cards(
            repos_info, flat_datasets, cat_map, config_repos=self.config.repos
        )
        # Freschezza del registry per repo (dcl-mcp: repo_updated_at nella card).
        for repo_name, updated_at in repo_updated.items():
            if repo_name in repo_cards:
                repo_cards[repo_name]["updated_at"] = updated_at
        reverse = build_reverse_indexes(flat_datasets, cat_map)

        # YAML-defined operational topics (agent navigation hints)
        operational_topics = {}
        for topic_name, topic in self.config.topics.items():
            operational_topics[topic_name] = {
                "summary": topic.summary,
                "repos": topic.repos,
                "next": topic.next,
            }

        # Stato delle fonti (source-observatory). Sta qui, nel registro macchina,
        # non nei canali di attenzione: i consumatori (explorer, MCP) lo joinano
        # con `datasets[source_id]`; le eccezioni viaggiano già nei segnali.
        sources_status: dict[str, Any] = {}
        sources_generated_at: str | None = None
        dashboard = self._so_fetcher.fetch_sources_dashboard()
        if dashboard is not None:
            sources_generated_at = dashboard.generated_at
            sources_status = {
                s.source_id: {
                    "name": s.name,
                    "protocol": s.protocol,
                    "base_url": s.base_url,
                    "portal_url": s.portal_url,
                    "license": s.license,
                    "license_status": s.license_status,
                    "license_title": s.license_title,
                    "license_url": s.license_url,
                    "license_attribution": s.license_attribution,
                    **(
                        {"licenses": s.licenses}
                        if s.license_status == "mixed" and s.licenses
                        else {}
                    ),
                    "verdict": s.verdict,
                    "freshness_hours": s.freshness_hours,
                    "coverage_probed_pct": s.coverage_probed_pct,
                    "coverage_status": s.coverage_status,
                    "groups_probed": s.groups_probed,
                    "groups_total": s.groups_total,
                    "last_inventory": s.last_inventory,
                }
                for s in dashboard.sources
            }

        # Uso per fonte: aggregato ACB, non riletto dal dashboard SO.
        usage = build_usage(datasets_by_source, set(sources_status))

        # Contratto editoriale (dataciviclab/data-explorer#338): se data-explorer
        # non pubblica il manifest, il fetcher usa i file. L'anomalia viaggia in
        # `checks`, non silenziosa: `published`/`analyses` dipendono da lì.
        editorial_warning = self._explorer_fetcher.manifest_warning()
        if editorial_warning:
            checks.append(
                {
                    "id": "editorial_manifest",
                    "status": "warn",
                    "detail": editorial_warning,
                }
            )

        result: dict[str, Any] = {
            "schema_version": TOPIC_INDEX_SCHEMA_VERSION,
            "generated_at": self.fixed_timestamp,
            "repos": repo_cards,
            "datasets": datasets_by_source,
            "marts": marts_index,
            "sources": sources_status,
            "sources_generated_at": sources_generated_at,
            "usage": usage,
            "domains": domains,
            "explorer_themes": explorer_themes,
            "operational_topics": operational_topics,
            "analyses": analyses_list,
            "analyses_by_dataset": analyses_by_dataset,
            "checks": checks,
            "by_repo": reverse["by_repo"],
            "by_domain": reverse["by_domain"],
            "by_slug": reverse["by_slug"],
        }
        return result

    def _fetch_explorer_analyses(self) -> list[Analysis]:
        """Fetch public pages/analyses from data-explorer."""
        return self._explorer_fetcher.fetch_analyses()
