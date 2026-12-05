"""Command-line interface for agent-context-builder."""

import json
import time
from pathlib import Path

import click

from .config import load_config
from .contract import validate_artifact
from .discussions import DiscussionCollector
from .git_local import GitLocalCollector
from .github import GitHubCollector
from .render import Renderer


@click.group()
@click.version_option()
def cli():
    """Agent context builder: autonomous context generation for agents."""
    pass


@cli.command()
@click.option(
    "--config",
    type=click.Path(exists=True),
    required=True,
    help="Path to YAML config file",
)
@click.option(
    "--out",
    type=click.Path(),
    required=True,
    help="Output directory for generated artifacts",
)
@click.option(
    "--github-token",
    envvar="GITHUB_TOKEN",
    default=None,
    help="GitHub API token (optional)",
)
@click.option(
    "--workspace-root",
    envvar="DATACIVICLAB_WORKSPACE",
    default=None,
    help="Local workspace root for git state collection (optional; overrides config)",
)
@click.option(
    "--generated-at",
    default=None,
    help="Fixed timestamp for deterministic output (ISO format, for testing)",
)
@click.option(
    "--timing",
    is_flag=True,
    default=False,
    help="Print per-phase timings to stdout.",
)
def build(
    config: str,
    out: str,
    github_token: str | None,
    workspace_root: str | None,
    generated_at: str | None,
    timing: bool,
):
    """Build context artifacts.

    Generates session_bootstrap.md, workspace_triage.json, and topic_index.json.
    Local git state is collected only when --workspace-root (or DATACIVICLAB_WORKSPACE) is set.
    """
    config_path = Path(config)
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    build_start = time.perf_counter()
    timings: dict[str, float] = {}

    click.echo(f"Loading config from {config_path}")
    cfg = load_config(config_path)

    # Resolve workspace root: CLI/env overrides config; None = GitHub-only mode
    resolved_root = Path(workspace_root) if workspace_root else cfg.workspace_root
    cfg.workspace_root = resolved_root  # propagate to renderer output
    if resolved_root:
        click.echo(f"Local workspace: {resolved_root}")
    else:
        click.echo("Local workspace: not configured (GitHub-only mode)")

    click.echo("Initializing collectors")
    github_collector = GitHubCollector(cfg.github_org, token=github_token)
    git_collector = GitLocalCollector(resolved_root)
    # Discussions require a token (GraphQL API); silently skip if not available
    discussion_collector = (
        DiscussionCollector(cfg.github_org, token=github_token) if github_token else None
    )
    if not github_token:
        click.echo("  Note: --github-token not set; discussions skipped (GraphQL requires auth)")

    click.echo("Creating renderer")
    renderer = Renderer(
        cfg,
        github_collector,
        git_collector,
        discussion_collector=discussion_collector,
        fixed_timestamp=generated_at,
    )

    # Generate all artifacts first. Machine artifacts are validated before
    # anything is written, so a schema failure cannot leave a partial build.
    click.echo("Generating session_bootstrap.md")
    phase_start = time.perf_counter()
    bootstrap = renderer.render_session_bootstrap()
    timings["bootstrap"] = time.perf_counter() - phase_start

    click.echo("Generating workspace_triage.json")
    phase_start = time.perf_counter()
    triage = renderer.render_workspace_triage()
    timings["triage"] = time.perf_counter() - phase_start

    click.echo("Generating topic_index.json")
    phase_start = time.perf_counter()
    topics = renderer.render_topic_index()
    timings["topic_index"] = time.perf_counter() - phase_start

    phase_start = time.perf_counter()
    for name, payload in (
        ("workspace_triage", triage),
        ("topic_index", topics),
    ):
        try:
            validate_artifact(name, payload)
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
    timings["validation"] = time.perf_counter() - phase_start

    phase_start = time.perf_counter()
    bootstrap_path = out_dir / "session_bootstrap.md"
    bootstrap_path.write_text(bootstrap)
    click.echo(f"  → {bootstrap_path} ({len(bootstrap.split(chr(10)))} lines)")

    triage_path = out_dir / "workspace_triage.json"
    triage_path.write_text(json.dumps(triage, indent=2))
    click.echo(f"  → {triage_path}")

    topics_path = out_dir / "topic_index.json"
    topics_path.write_text(json.dumps(topics, indent=2))
    click.echo(f"  → {topics_path}")
    timings["write"] = time.perf_counter() - phase_start
    timings["total"] = time.perf_counter() - build_start

    if timing:
        parts = [f"{name} {seconds:.2f}s" for name, seconds in timings.items()]
        click.echo("Timings: " + " · ".join(parts))

    click.echo(f"\n✓ Build complete: {len(list(out_dir.glob('*')))} artifacts")


def main():
    """Entry point."""
    cli()


if __name__ == "__main__":
    main()
