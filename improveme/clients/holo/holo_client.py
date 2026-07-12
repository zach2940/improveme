"""Orchestrator-side wiring between a Workflow and HoloAgent.

HoloAgent.run()/run_local() take a single natural-language instruction per
call - the shape Ashu's routine-JSON parser emits per step (see
holo_agent.py) - not a whole multi-step Workflow. So running a Workflow means
calling one of those once per step, in order.

Defaults to run_local() (drives the operator's own logged-in machine) since
that's the confirmed-working auth path - see holo/README.md. Pass
remote=True to use the cloud sandbox instead, which needs
HOLO_BROWSER_PROFILE_ID set for anything behind a login (currently confirmed
broken on macOS - Keychain-encrypted cookies don't survive the transfer),
otherwise every step starts logged out.

Stops at the first step that doesn't complete, since later steps in these
workflows generally depend on the page state the earlier ones left behind
(e.g. "extract booking details" after "open Gmail" - no point continuing
if the open failed).
"""

from improveme.clients.holo.holo_agent import HoloAgent, HoloResult
from improveme.workflows import Workflow

# Real terminal statuses observed on success are "idle" (the common case) and
# "completed" (seen when an answer_schema is set). `status` is a lifecycle
# state, not a success signal on its own - pair it with `error` being unset.
_TERMINAL_OK_STATUSES = {"idle", "completed"}


def _step_failed(result: HoloResult) -> bool:
    return result.status not in _TERMINAL_OK_STATUSES


def run(workflow: Workflow, remote: bool = False) -> str:
    agent = HoloAgent()
    mode = "cloud sandbox" if remote else "local desktop"
    lines = [f"Running '{workflow.name}' ({len(workflow.steps)} step(s)) via {mode}:"]
    for i, step in enumerate(workflow.steps, 1):
        result = agent.run(step) if remote else agent.run_local(step)
        lines.append(f"  {i}. {step}")
        lines.append(f"     -> [{result.status}] {result.answer or '(no answer)'}")
        if result.replay_url:
            lines.append(f"     replay: {result.replay_url}")
        if _step_failed(result):
            lines.append(f"\nStopped at step {i}/{len(workflow.steps)}: status={result.status}.")
            raise RuntimeError("\n".join(lines))
    return "\n".join(lines)
