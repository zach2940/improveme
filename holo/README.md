# Holo API testing

Zach's workstream: validate that routine-JSON steps (natural-language instructions)
execute reliably against the three target workflows, and stress-test self-healing
when the target UI changes layout.

## Setup

1. Create a free account at [Portal-H](https://portal.hcompany.ai/) and generate an API key.
2. Copy `.env.example` to `.env` and set `HAI_API_KEY`.
3. `python3 -m venv venv && ./venv/bin/pip install -r requirements.txt`

Uses the [`hai-agents`](https://pypi.org/project/hai-agents/) SDK — `surfer-h-cli` is
deprecated as of H Company's current docs (it also pulls in `vllm`, which needs a
Linux/CUDA GPU and won't install on macOS). `hai-agents` talks to the hosted
Models/Agent API instead, no local model serving required.

## Running a task

```
./venv/bin/python run_task.py gmail_travel_sync
./venv/bin/python run_task.py work_summary
./venv/bin/python run_task.py linkedin_dm --param lead_profile_url=https://linkedin.com/in/... --param message="hey, following up"
```

Each run is appended to `results/log.jsonl` with the resolved instruction and the
agent's answer. After watching the run, hand-edit the last line's `"outcome"` field to
`"pass"`, `"fail"`, or `"self_healed"` — there's no automated success detection yet,
this is just a reliability log for the demo/risk writeup.

### Auth: cloud sessions start logged out

Confirmed by running `work_summary`: the default cloud sandbox is a fresh, logged-out
browser. It can't reach Gmail/LinkedIn behind auth — the agent just replies that it
has no credentials. Two ways to fix this, neither wired up yet:

1. **`browser_profiles` API** (`client.browser_profiles.*`) — upload a browser profile
   with existing cookies/login state to the cloud sandbox. Looks like the cleaner
   long-term path (no OS permissions needed) but requires manually logging into a
   browser and exporting/uploading a profile — do this yourself, don't want to
   automate credential handling blind.
2. **Local desktop mode** — drives your actual machine instead. See below.

### Local desktop mode (drives your own logged-in browser)

```
python local_agent.py                                   # one-time: creates the agent
# in another terminal:
hai local desktop                                        # prints a session_id, needs
                                                           # Accessibility + Screen Recording
                                                           # permissions (System Settings ->
                                                           # Privacy & Security) — grant these
                                                           # yourself
./venv/bin/python run_task.py gmail_travel_sync --local --session-id <session_id>
```

Not yet tested end-to-end — the OS permission grant is an interactive step only you
can do.

## Files

- `tasks.py` — the three target-workflow instructions, with `{placeholders}` for
  parameters that would come from routine JSON at replay time.
- `run_task.py` — CLI runner. Calls `hai_agents.Client().run_session()` with the
  `h/web-surfer-flash` agent (override via `HOLO_AGENT` in `.env`).
- `results/log.jsonl` — append-only run log for reliability tracking.

## Self-heal test

Once a task runs reliably once, rerun it after deliberately changing the target
page's layout (resize the window, change zoom, toggle a dark-mode/theme setting,
or use a different account state) and confirm Holo re-localizes instead of
clicking blind. Capture this on video — it's demo beat #5.
