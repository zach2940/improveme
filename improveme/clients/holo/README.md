# Holo API testing

Zach's workstream: validate that routine-JSON steps (natural-language instructions)
execute reliably against the three target workflows, and stress-test self-healing
when the target UI changes layout.

## Layout

- **`holo_agent.py`** — the reusable API surface: a `HoloAgent` class that wraps
  the `hai-agents` SDK behind `run(workflow: str)`. It only takes a plain instruction
  string — turning a `Workflow`'s steps + params into that string is the orchestrator's
  job (`improveme run` / the TUI's `cmd_run`), not this layer's. Both call sites are
  currently stubbed pending that wiring.
- `export_profile.py`, `local_agent.py` — one-time auth setup scripts (browser profile
  upload / local desktop bridge).
- `test/` — a standalone smoke-test harness (`run_task.py`, `tasks.py`, `results/`)
  for iterating on Holo API behavior directly against the three target workflows,
  without going through the full `improveme` CLI. Not a formal test suite (no
  assertions yet), just a way to watch real runs and log reliability.

## Setup

This folder is part of the `improveme` package — no separate venv. From the repo root:

1. Create a free account at [Portal-H](https://portal.hcompany.ai/) and generate an API key.
2. Copy `.env.example` to `.env` (repo root) and set `HAI_API_KEY`.
3. `pip install -e .`

Uses the [`hai-agents`](https://pypi.org/project/hai-agents/) SDK — `surfer-h-cli` is
deprecated as of H Company's current docs (it also pulls in `vllm`, which needs a
Linux/CUDA GPU and won't install on macOS). `hai-agents` talks to the hosted
Models/Agent API instead, no local model serving required.

---

## Part 1: Using the library (`holo_agent.py`)

```python
from improveme.clients.holo.holo_agent import HoloAgent

agent = HoloAgent()  # reads HAI_API_KEY / HOLO_BROWSER_PROFILE_ID from the repo-root .env
result = agent.run("On Google Flights, find the cheapest SFO -> LAS flight")
print(result.answer)
print(result.replay_url)  # watch what it actually did
```

`HoloResult` has `session_id`, `answer`, `status`, `replay_url`.

By default, sessions run in H Company's cloud sandbox **starting logged out** — fine
for public-web tasks like flight search, not for Gmail/LinkedIn. Two ways to give
`HoloAgent` an authenticated session:

### Option A: browser profile (recommended)

1. Launch a **separate, clean** Chrome profile — don't point this at your real
   `~/Library/Application Support/Google/Chrome` profile:
   ```
   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
     --user-data-dir="$HOME/agent-profile"
   ```
2. In that fresh window, log into Gmail, LinkedIn, etc. yourself. Nothing in this repo
   touches your credentials — this step is manual on purpose.
3. **Close Chrome completely**, then zip and upload:
   ```
   python -m improveme.clients.holo.export_profile
   ```
   This zips `~/agent-profile`, uploads it via `client.browser_profiles`, and saves
   `HOLO_BROWSER_PROFILE_ID` into the repo-root `.env`.
4. From then on, `HoloAgent()` picks up `HOLO_BROWSER_PROFILE_ID` automatically and
   runs cloud sessions already logged in.

**Heads up before uploading a real profile**: this uploads live, already-authenticated
session cookies to H Company's cloud storage — treat it like handing over an active
login, not just a password. Consider a throwaway/secondary account for anything beyond
a quick demo, and delete the profile (`client.browser_profiles.delete_browser_profile`)
once you're done with it.

### Option B: local desktop mode (fallback, drives your own machine)

Needs the `hai` CLI's desktop bridge, which isn't in the base install:

```
pip install "hai-agents[desktop,cli]"
```

Then:

```python
result = agent.run_local(
    "Open Gmail and summarize unread messages",
    session_id="<id printed by `hai local desktop`>",
)
```

```
# one-time setup: python -m improveme.clients.holo.local_agent
# in another terminal:
hai local desktop     # prints a session_id, needs Accessibility +
                       # Screen Recording permissions (System Settings ->
                       # Privacy & Security) — grant these yourself
```

Not yet tested end-to-end — the OS permission grant is an interactive step only you
can do. Prefer Option A above unless a task needs something outside the browser.

---

## Part 2: Running the smoke tests (`test/run_task.py`)

```
python -m improveme.clients.holo.test.run_task gmail_travel_sync
python -m improveme.clients.holo.test.run_task work_summary
python -m improveme.clients.holo.test.run_task flight_search   # no auth needed, safe default for testing the pipeline
python -m improveme.clients.holo.test.run_task linkedin_dm --param lead_profile_url=https://linkedin.com/in/... --param message="hey, following up"
```

`test/run_task.py` is a thin CLI over `HoloAgent`: it resolves a task from
`test/tasks.py` (the three target-workflow instructions, with `{placeholders}` for
routine-JSON-style parameters), calls `agent.run()` or `agent.run_local()`, and logs
the result. Add `--local --session-id <id>` to use local desktop mode instead of the
cloud sandbox.

Each run is appended to `test/results/log.jsonl` with the resolved instruction, the
agent's answer, and a `replay_url` you can open to watch the session. After watching
the run, hand-edit the last line's `"outcome"` field to `"pass"`, `"fail"`, or
`"self_healed"` — there's no automated success detection yet, this is just a
reliability log for the demo/risk writeup.

`gmail_travel_sync`, `work_summary`, and `linkedin_dm` need an authenticated session
(Part 1, Option A or B) or they'll just report they're logged out. `flight_search`
needs nothing and is the safe default for exercising the pipeline end-to-end.

Note: `test/tasks.py` duplicates the same 3 workflows as `workflows/skills.json` at
the repo root, which is what `improveme run` reads from once its orchestrator-side
instruction-building is wired up. This harness exists for faster iteration on Holo
prompts/auth without touching the CLI's click/textual stack — keep the two in sync
if a workflow's steps change.

### Self-heal test

Once a task runs reliably once, rerun it after deliberately changing the target
page's layout (resize the window, change zoom, toggle a dark-mode/theme setting,
or use a different account state) and confirm Holo re-localizes instead of
clicking blind. Capture this on video — it's demo beat #5.
