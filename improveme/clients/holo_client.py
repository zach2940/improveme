"""Stub for Zach's Holo API integration.

Contract (to be finalized with Zach): given a workflow's ordered steps
(natural-language instructions, not coordinates) and optional runtime
params, drive Holo3.1 to replay them and return a result summary.
"""

from improveme.workflows import Workflow


def replay(workflow: Workflow, params: dict | None = None) -> str:
    raise NotImplementedError(
        "Holo API client is not wired up yet. "
        f"Would replay workflow '{workflow.name}' ({len(workflow.steps)} steps) "
        f"with params={params or {}}"
    )
