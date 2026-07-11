"""Reads candidate daily workflows produced by the recorder app (recorder/).

The recorder captures a screenshot every 10s, segments the session with
Claude/GPT-4o, and writes the result to workflows/candidates.json in this
shape:
    {"workflows": [{"name", "general_intent", "summary", "why_daily", "steps"}]}

infer_workflow() reads that file and maps each candidate into the
{"name", "description", "steps"} shape workflows/skills.json expects.
"""

import json
from pathlib import Path

DEFAULT_CANDIDATES_PATH = Path(__file__).parent.parent.parent / "workflows" / "candidates.json"


def infer_workflow(candidates_path: Path | None = None) -> list[dict]:
    """Return candidate daily workflows as a list of {name, description, steps} dicts."""
    path = candidates_path or DEFAULT_CANDIDATES_PATH
    if not path.exists():
        raise NotImplementedError(
            f"No candidates file at {path}. Run the recorder first: "
            "cd recorder && npm start, record a session, then stop it."
        )

    data = json.loads(path.read_text())
    candidates = data.get("workflows", [])
    if not candidates:
        raise NotImplementedError(f"{path} has no workflows in it.")

    result = []
    for c in candidates:
        description_parts = [
            p for p in [c.get("summary"), c.get("why_daily")] if p
        ]
        result.append(
            {
                "name": c["name"],
                "description": " ".join(description_parts),
                "steps": c.get("steps", []),
            }
        )
    return result
