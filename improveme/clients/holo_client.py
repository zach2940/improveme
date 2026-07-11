"""Stub for Zach's Holo API integration.

UNCONFIRMED CONTRACT (best guess, no Holo3.1 docs available yet — check
with Zach before relying on this shape): given a workflow's ordered steps
(natural-language instructions, not coordinates), drive Holo3.1 to execute
them and return a result summary. This is also the shape workflows/skills.json
is written in, so if the real Holo contract differs, both this stub and
skills.json need to change together.
"""

from improveme.workflows import Workflow


def run(workflow: Workflow) -> str:
    raise NotImplementedError(
        "Holo API client is not wired up yet. "
        f"Would run workflow '{workflow.name}' ({len(workflow.steps)} steps)."
    )
