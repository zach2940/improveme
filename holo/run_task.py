#!/usr/bin/env python3
"""
CLI runner for smoke-testing Holo against the three target workflows.

Usage:
    python run_task.py <task_name> [--param key=value ...]
    python run_task.py <task_name> --local --session-id <id>  # drive your own logged-in browser

Uses the `hai-agents` SDK (surfer-h-cli is deprecated as of the H Company docs).
https://hub.hcompany.ai/computer-use-agents/introduction

The default cloud mode starts from a fresh, logged-out browser, which can't
reach Gmail/LinkedIn behind auth. Use --local (see local_agent.py) to drive
your own machine with your existing logins instead.
"""

import argparse
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from hai_agents import Client

from tasks import TASKS

HERE = Path(__file__).parent
LOG_PATH = HERE / "results" / "log.jsonl"


def resolve_instruction(task_name: str, overrides: dict[str, str]) -> str:
    task = TASKS[task_name]
    params = {**task["defaults"], **overrides}
    return task["instruction"].format(**params)


def log_run(task_name: str, instruction: str, answer: str) -> None:
    LOG_PATH.parent.mkdir(exist_ok=True)
    entry = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "task": task_name,
        "instruction": instruction,
        "answer": answer,
        "outcome": "unreviewed",  # hand-edit to pass / fail / self_healed after reviewing the run
    }
    with LOG_PATH.open("a") as f:
        f.write(json.dumps(entry) + "\n")


def main() -> None:
    load_dotenv(HERE / ".env")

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

    if not os.environ.get("HAI_API_KEY"):
        raise SystemExit("HAI_API_KEY not set — copy .env.example to .env and fill it in")

    if args.local and not args.session_id:
        raise SystemExit("--local requires --session-id (run `hai local desktop` first)")

    overrides = dict(p.split("=", 1) for p in args.param)
    instruction = resolve_instruction(args.task, overrides)

    client = Client()

    if args.local:
        from local_agent import get_or_create_local_agent

        agent = get_or_create_local_agent(client)
        print(f"Running [local-desktop, session {args.session_id}]: {instruction}")
        # NOTE: docs only confirm the CLI form of this override
        # (`hai run ... -o 'agent.environments[kind=desktop].session_id=<id>'`).
        # This `overrides=` kwarg is the inferred Python equivalent — verify
        # against `help(client.run_session)` if it errors.
        result = client.run_session(
            agent=agent,
            messages=instruction,
            overrides={"agent.environments[kind=desktop].session_id": args.session_id},
        )
    else:
        agent = os.environ.get("HOLO_AGENT", "h/web-surfer-flash")
        print(f"Running [{agent}]: {instruction}")
        result = client.run_session(agent=agent, messages=instruction)

    print(f"\nAnswer: {result.answer}")
    log_run(args.task, instruction, result.answer)
    print(f"Logged to {LOG_PATH} — hand-edit the 'outcome' field after reviewing the run")


if __name__ == "__main__":
    main()
