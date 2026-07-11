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

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from holo_agent import HoloAgent  # noqa: E402

if __name__ == "__main__":
    agent = HoloAgent()
    local_agent = agent.ensure_local_agent()
    print(f"Local agent ready: {local_agent.name}")
    print(
        "\nNext: in another terminal run `hai local desktop`, grant Accessibility + "
        "Screen Recording permissions if prompted, then use the printed session_id with "
        "`python run_task.py <task> --local --session-id <session_id>`"
    )
