"""Stub for Zach's Holo API integration.

UNCONFIRMED CONTRACT (best guess, no Holo3.1 docs available yet — check
with Zach before relying on this shape): given a workflow's ordered steps
(natural-language instructions, not coordinates) and optional runtime
params, drive Holo3.1 to replay them and return a result summary. This is
also the shape workflows/skills.json is written in, so if the real Holo
contract differs, both this stub and skills.json need to change together.
"""

from improveme.workflows import Workflow


def replay(workflow: Workflow, params: dict | None = None) -> str:
    raise NotImplementedError(
        "Holo API client is not wired up yet. "
        f"Would replay workflow '{workflow.name}' ({len(workflow.steps)} steps) "
        f"with params={params or {}}"
    )
