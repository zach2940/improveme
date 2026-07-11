#!/usr/bin/env python3
"""
One-time setup for a local-desktop Holo agent.

Cloud sessions (HoloAgent.run()) start from a fresh, logged-out browser,
which can't do Gmail/LinkedIn tasks. Local desktop mode drives the operator's
actual machine instead, so it sees existing logins.

Requires macOS Accessibility + Screen Recording permissions for the terminal
running `hai local desktop` (System Settings -> Privacy & Security). Grant
these yourself — this script doesn't and can't do it for you.

Usage (from repo root):
    python -m improveme.clients.holo.local_agent      # creates (or reuses) the "local-desktop" agent

Then, to actually run a workflow against it:
    Terminal 1: hai local desktop            # prints a session_id
    Terminal 2: HoloAgent().run_local(workflow, session_id=<session_id>)
"""

from improveme.clients.holo.holo_agent import HoloAgent

if __name__ == "__main__":
    agent = HoloAgent()
    local_agent = agent.ensure_local_agent()
    print(f"Local agent ready: {local_agent.name}")
    print(
        "\nNext: in another terminal run `hai local desktop`, grant Accessibility + "
        "Screen Recording permissions if prompted, then call "
        "HoloAgent().run_local(workflow, session_id=<printed session_id>)"
    )
