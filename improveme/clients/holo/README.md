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
- `export_profile.py` — browser profile upload script. **Confirmed broken on macOS**
  (see Part 1, Option B) — left in place in case it's worth revisiting later.
- `local_agent.py` — no longer needed for normal use (`HoloAgent.run_local()` creates
  the local-desktop agent automatically); kept for the CLI-served `hai local desktop`
  flow if you ever need a session shared across processes/machines.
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

### Option A: local desktop mode (recommended, confirmed working)

Drives your actual machine directly — no cookie transfer, so nothing to go stale or
get rejected. Confirmed working end-to-end (LinkedIn login check succeeded).

```
pip install "hai-agents[desktop]"
```

```python
result = agent.run_local("Open Gmail and summarize unread messages")
```

That's it — no separate `hai local desktop` server, no `session_id` to pass. The
SDK auto-connects to your machine directly from the Python process, since the agent
is passed inline (see [H Company's local desktop docs](https://hub.hcompany.ai/computer-use-agents/desktop/local-control)).
On first run, macOS prompts for **Accessibility** and **Screen Recording** permissions
for whatever process is running the script — grant both in System Settings → Privacy
& Security, then re-run.

**Two things to know before using this:**

1. **It drives whatever you're actually logged into** — there's no account isolation.
   Confirmed by testing: it read a real, personal LinkedIn account, not a throwaway
   one, because that's what was logged in on the machine. If you need an isolated
   account, log out / switch accounts in your real browser first.
2. **Concurrency gotcha**: only one local session runs at a time, and it's tracked
   per Python process. Running one-off scripts (`python -c "..."` each time) means
   each invocation is a fresh process that can't auto-cancel a previous one's
   session server-side if that process already exited — this can leave an orphaned
   `running` session that 429s all subsequent attempts. `hai sessions cancel <id>`
   and `HoloAgent().client.sessions.cancel_session(id=...)` both report success
   without immediately releasing the lock in that case; it can take 20-40 min to
   clear naturally. Prefer keeping one long-lived process/script for a sequence of
   local runs rather than many one-off invocations.

### Option B: browser profile upload (confirmed broken on macOS, don't use)

Zips a local Chrome profile and uploads it via `client.browser_profiles` for the
*cloud* sandbox to use. **Tested and confirmed not to work**: Chrome on macOS
encrypts saved cookies using a key stored in the macOS Keychain, which never gets
included in the profile directory — the cloud sandbox (Linux) can't decrypt them, so
it silently falls back to a logged-out session instead of erroring. Login checks
after uploading a real, logged-in profile still reported "not logged in."

`export_profile.py` is left in place in case this is worth revisiting (e.g. if
H Company's API adds a cookie-jar import format that sidesteps OS-level encryption),
but don't rely on it today. Use Option A instead.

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
the result. Add `--local` to use local desktop mode instead of the cloud sandbox.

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
