#!/usr/bin/env python3
"""
CLI runner for smoke-testing HoloAgent against the three target workflows.

Usage (from repo root):
    python -m improveme.clients.holo.test.run_task <task_name> [--param key=value ...]
    python -m improveme.clients.holo.test.run_task <task_name> --local --session-id <id>
"""

import argparse
import json
import time
from pathlib import Path

from improveme.clients.holo.holo_agent import HoloAgent
from improveme.clients.holo.test.tasks import TASKS

LOG_PATH = Path(__file__).parent / "results" / "log.jsonl"


def resolve_instruction(task_name: str, overrides: dict[str, str]) -> str:
    task = TASKS[task_name]
    params = {**task["defaults"], **overrides}
    return task["instruction"].format(**params)


def log_run(task_name: str, instruction: str, result) -> None:
    LOG_PATH.parent.mkdir(exist_ok=True)
    entry = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "task": task_name,
        "instruction": instruction,
        "session_id": result.session_id,
        "answer": result.answer,
        "replay_url": result.replay_url,
        "outcome": "unreviewed",  # hand-edit to pass / fail / self_healed after reviewing the run
    }
    with LOG_PATH.open("a") as f:
        f.write(json.dumps(entry) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("task", choices=TASKS.keys())
    parser.add_argument(
        "--param",
        action="append",
        default=[],
        help="key=value override for a task placeholder, repeatable",
    )
    parser.add_argument(
        "--local",
        action="store_true",
        help="drive the local-desktop agent (your own logged-in browser) instead of the cloud sandbox",
    )
    parser.add_argument(
        "--session-id",
        help="session_id printed by `hai local desktop`, required with --local",
    )
    args = parser.parse_args()

    if args.local and not args.session_id:
        raise SystemExit("--local requires --session-id (run `hai local desktop` first)")

    overrides = dict(p.split("=", 1) for p in args.param)
    instruction = resolve_instruction(args.task, overrides)

    agent = HoloAgent()

    if args.local:
        print(f"Running [local-desktop, session {args.session_id}]: {instruction}")
        result = agent.run_local(instruction, session_id=args.session_id)
    else:
        mode = (
            f"browser_profile={agent.browser_profile_id}"
            if agent.browser_profile_id
            else "no browser profile — will be logged out"
        )
        print(f"Running [{agent.agent}, {mode}]: {instruction}")
        result = agent.run(instruction)

    print(f"\nAnswer: {result.answer}")
    print(f"Replay: {result.replay_url}")

    log_run(args.task, instruction, result)
    print(f"Logged to {LOG_PATH} — hand-edit the 'outcome' field after reviewing the run")


if __name__ == "__main__":
    main()
