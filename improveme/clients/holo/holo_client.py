"""Orchestrator-side wiring between a Workflow and HoloAgent.

HoloAgent.run() takes a single natural-language instruction per call - the
shape Ashu's routine-JSON parser emits per step (see holo_agent.py) - not a
whole multi-step Workflow. So running a Workflow means calling agent.run()
once per step, in order. Each call is its own Holo session; set
HOLO_BROWSER_PROFILE_ID (see holo/export_profile.py) so login state carries
over between steps, otherwise every step starts from a logged-out browser.

Stops at the first step that doesn't complete, since later steps in these
workflows generally depend on the page state the earlier ones left behind
(e.g. "extract booking details" after "open Gmail" - no point continuing
if the open failed).
"""

from improveme.clients.holo.holo_agent import HoloAgent
from improveme.workflows import Workflow


def run(workflow: Workflow) -> str:
    agent = HoloAgent()
    lines = [f"Running '{workflow.name}' ({len(workflow.steps)} step(s)):"]
    for i, step in enumerate(workflow.steps, 1):
        result = agent.run(step)
        lines.append(f"  {i}. {step}")
        lines.append(f"     -> [{result.status}] {result.answer or '(no answer)'}")
        if result.replay_url:
            lines.append(f"     replay: {result.replay_url}")
        if result.status != "completed":
            lines.append(f"\nStopped at step {i}/{len(workflow.steps)}: status={result.status}.")
            raise RuntimeError("\n".join(lines))
    return "\n".join(lines)
