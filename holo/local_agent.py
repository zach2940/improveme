#!/usr/bin/env python3
"""
One-time setup for a local-desktop Holo agent.

Cloud sessions (the default in run_task.py) start from a fresh, logged-out
browser, which can't do Gmail/LinkedIn tasks. Local desktop mode drives your
actual machine instead, so it sees your existing logins.

Requires macOS Accessibility + Screen Recording permissions for the terminal
running `hai local desktop` (System Settings -> Privacy & Security). Grant
these yourself — this script doesn't and can't do it for you.

Usage:
    python local_agent.py            # creates (or reuses) the "local-desktop" agent

Then, to actually run a task against it:
    Terminal 1: hai local desktop            # prints a session_id
    Terminal 2: python run_task.py <task> --local --session-id <session_id>
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from hai_agents import Client

HERE = Path(__file__).parent
AGENT_NAME = "local-desktop"


def get_or_create_local_agent(client: Client):
    for agent in client.agents.list_agents():
        if agent.name == AGENT_NAME:
            print(f"Reusing existing agent: {agent.name}")
            return agent

    agent = client.agents.create_agent(
        name=AGENT_NAME,
        description="Drives the desktop on Zach's own machine.",
        environments=[
            {
                "id": "zach-laptop",
                "kind": "desktop",
                "host": "user_device",
            }
        ],
    )
    print(f"Created agent: {agent.name}")
    return agent


if __name__ == "__main__":
    load_dotenv(HERE / ".env")
    if not os.environ.get("HAI_API_KEY"):
        raise SystemExit("HAI_API_KEY not set — copy .env.example to .env and fill it in")

    client = Client()
    get_or_create_local_agent(client)
    print(
        "\nNext: in another terminal run `hai local desktop`, grant Accessibility + "
        "Screen Recording permissions if prompted, then use the printed session_id with "
        "`python run_task.py <task> --local --session-id <session_id>`"
    )
