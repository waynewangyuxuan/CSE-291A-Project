"""Shared fixtures: frozen plans copied into a temporary tree follow the live harness identity."""

import json
from pathlib import Path

from agent_tradeoffs.runner import implementation_identity


def rebind_frozen_identity(root: Path, *, protocol: bool = False) -> None:
    live = implementation_identity()
    for path in root.rglob("*.json"):
        if path.name == "selected-protocol.json" and not protocol:
            continue
        try:
            payload = json.loads(path.read_text())
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
        if isinstance(payload, dict) and "harness_sha256" in (payload.get("implementation") or {}):
            payload["implementation"] = live
            path.write_text(json.dumps(payload, indent=2) + "\n")
