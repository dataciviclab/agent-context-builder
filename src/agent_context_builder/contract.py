"""Canonical artifact versions and schema validation.

Single source of truth for the versions of the artifacts ACB publishes.
Docs and tests must import from here instead of hardcoding the numbers.
"""

from __future__ import annotations

import json
from functools import lru_cache
from importlib.resources import files
from typing import Any

import jsonschema

TOPIC_INDEX_SCHEMA_VERSION = 8
TRIAGE_SCHEMA_VERSION = 2
BOOTSTRAP_FORMAT_VERSION = 1

_SCHEMA_FILES = {
    "topic_index": "topic_index.schema.json",
    "workspace_triage": "workspace_triage.schema.json",
}


@lru_cache(maxsize=None)
def load_schema(name: str) -> dict[str, Any]:
    """Load a JSON Schema shipped with the package.

    Raises:
        ValueError: if ``name`` is not a known artifact.
    """
    try:
        filename = _SCHEMA_FILES[name]
    except KeyError as exc:
        raise ValueError(f"Unknown artifact schema: {name}") from exc
    path = files("agent_context_builder.schemas").joinpath(filename)
    return json.loads(path.read_text(encoding="utf-8"))


def validate_artifact(name: str, payload: dict[str, Any]) -> None:
    """Validate a rendered artifact against its JSON Schema.

    Raises:
        ValueError: with the first validation error and its JSON path.
    """
    schema = load_schema(name)
    validator = jsonschema.Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(payload), key=lambda error: list(error.path))
    if not errors:
        return
    first = errors[0]
    location = ".".join(str(part) for part in first.path) or "<root>"
    raise ValueError(f"{name} does not match its schema ({location}): {first.message}")
