"""Stub for Ashu's screen-recording parser / workflow inference.

Contract (to be finalized with Ashu): given a screen recording, return a
workflow dict shaped like the files in workflows/*.json:
    {"name": str, "description": str, "steps": list[str]}
"""

from pathlib import Path


def infer_workflow(recording_path: Path) -> dict:
    raise NotImplementedError(
        "Claude screen-recording parser is not wired up yet. "
        f"Would segment and infer a workflow from: {recording_path}"
    )
