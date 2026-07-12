"""Orchestrator-side wiring between a Workflow and HoloAgent.

Runs a Workflow's ordered steps as one multi-turn Holo session: the first
step starts the session, each following step is sent as a follow-up message
on the *same* session via send_message()/wait_for_completion(). This gets
both properties that matter here:

- One trajectory for the whole workflow, not one per step. Local desktop
  mode has a small (currently 3) concurrent trajectory limit shared across
  all local runs - see improveme/clients/holo/holo_agent.py's start() - so
  N sessions for an N-step workflow burns through that fast.
- Per-step checkpointing: each step's result is checked before sending the
  next one, so a failure stops cleanly at "step N of M" instead of either
  losing that granularity (one joined instruction, tried first) or paying
  full session-teardown cost per step (one session per step, tried before
  that).

Defaults to local desktop mode (drives the operator's own logged-in machine)
since that's the confirmed-working auth path - see holo/README.md. Pass
remote=True to use the cloud sandbox instead, which needs
HOLO_BROWSER_PROFILE_ID set for anything behind a login (currently confirmed
broken on macOS - Keychain-encrypted cookies don't survive the transfer),
otherwise the whole run starts logged out.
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
    if not workflow.steps:
        raise ValueError(f"Workflow '{workflow.id}' has no steps.")

    agent = HoloAgent()
    mode = "cloud sandbox" if remote else "local desktop"
    lines = [f"Running '{workflow.name}' ({len(workflow.steps)} step(s)) via {mode}:"]

    session = agent.start(workflow.steps[0], local=not remote)
    try:
        for i, step in enumerate(workflow.steps, 1):
            if i > 1:
                session.send_message(step)
            sdk_result = session.wait_for_completion()
            is_last = i == len(workflow.steps)
            result = agent.to_result(sdk_result, cancel=is_last)

            lines.append(f"  {i}. {step}")
            lines.append(f"     -> [{result.status}] {result.answer or '(no answer)'}")
            if result.replay_url:
                lines.append(f"     replay: {result.replay_url}")

            if _step_failed(result):
                lines.append(f"\nStopped at step {i}/{len(workflow.steps)}: status={result.status}.")
                raise RuntimeError("\n".join(lines))
    except Exception:
        try:
            session.cancel()
        except Exception:
            pass
        raise

    return "\n".join(lines)
