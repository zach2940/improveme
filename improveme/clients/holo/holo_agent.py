"""
HoloAgent — thin wrapper around the hai-agents SDK.

This is the reusable API surface for the workflow-recorder Holo layer
(component 3 in the engineering spec): it accepts a natural-language workflow
instruction — the shape Ashu's routine-JSON parser emits per step — and runs
it against Holo, either in the cloud sandbox or against the operator's own
logged-in machine.

    from improveme.clients.holo.holo_agent import HoloAgent

    agent = HoloAgent()
    result = agent.run("On Google Flights, find the cheapest SFO -> LAS flight")
    print(result.answer, result.replay_url)
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from hai_agents import Client

REPO_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(REPO_ROOT / ".env")

DEFAULT_AGENT = "h/web-surfer-flash"
LOCAL_AGENT_NAME = "local-desktop"


@dataclass
class HoloResult:
    session_id: str
    answer: Optional[str]
    status: str
    replay_url: Optional[str] = None


class HoloAgent:
    """Wraps session creation, browser-profile auth, and replay links behind `run()`."""

    def __init__(
        self,
        api_key: str | None = None,
        agent: str = DEFAULT_AGENT,
        browser_profile_id: str | None = None,
    ):
        if not (api_key or os.environ.get("HAI_API_KEY")):
            raise ValueError("HAI_API_KEY not set — pass api_key= or set it in .env")
        self.client = Client(api_key=api_key) if api_key else Client()
        self.agent = agent
        self.browser_profile_id = browser_profile_id or os.environ.get("HOLO_BROWSER_PROFILE_ID")

    def run(self, workflow: str) -> HoloResult:
        """Run a natural-language workflow instruction in the cloud sandbox.

        Uses HOLO_BROWSER_PROFILE_ID (see holo/test/export_profile.py) for auth
        if set, otherwise the session starts logged out.
        """
        run_kwargs = {}
        if self.browser_profile_id:
            run_kwargs["overrides"] = {
                "agent.environments[kind=web].browser_profile_id": self.browser_profile_id,
                "agent.environments[kind=web].persist_browser_profile": True,
            }
        result = self.client.run_session(agent=self.agent, messages=workflow, **run_kwargs)
        return self._to_result(result)

    def run_local(self, workflow: str) -> HoloResult:
        """Run a workflow against the operator's own machine.

        Auto-connects directly from this Python process — no separate
        `hai local desktop` server or session_id needed, since the agent
        object is passed inline to run_session() rather than referenced by
        name. macOS prompts for Accessibility + Screen Recording permissions
        on first run for whatever process is running this script; grant both
        and re-run.
        """
        agent = self.ensure_local_agent()
        result = self.client.run_session(agent=agent, messages=workflow)
        return self._to_result(result)

    def ensure_local_agent(self):
        """Get or create the 'local-desktop' agent used by run_local()."""
        for agent in self.client.agents.list_agents().items:
            if agent.name == LOCAL_AGENT_NAME:
                return agent
        return self.client.agents.create_agent(
            name=LOCAL_AGENT_NAME,
            description="Drives the desktop on the operator's own machine.",
            environments=[{"id": "local-machine", "kind": "desktop", "host": "user_device"}],
        )

    def _to_result(self, result) -> HoloResult:
        try:
            replay_url = self.client.sessions.share_session(id=result.id).share_url
        except Exception:
            replay_url = None
        return HoloResult(
            session_id=result.id,
            answer=result.answer,
            status=result.status,
            replay_url=replay_url,
        )
