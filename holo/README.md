# Holo API testing

Zach's workstream: validate that routine-JSON steps (natural-language instructions)
execute reliably against the three target workflows, and stress-test self-healing
when the target UI changes layout.

## Layout

- `holo_agent.py` — the reusable API surface: a `HoloAgent` class that wraps the
  `hai-agents` SDK behind `run(workflow: str)`. This is what Ashu's parser / Ishita's
  CLI would eventually import.
- `test/` — smoke tests and one-off setup scripts built against `HoloAgent`, not a
  formal test suite (no assertions yet, just a way to watch real runs and log
  reliability).

## Setup

1. Create a free account at [Portal-H](https://portal.hcompany.ai/) and generate an API key.
2. Copy `.env.example` to `.env` and set `HAI_API_KEY`.
3. `python3 -m venv venv && ./venv/bin/pip install -r requirements.txt`

Uses the [`hai-agents`](https://pypi.org/project/hai-agents/) SDK — `surfer-h-cli` is
deprecated as of H Company's current docs (it also pulls in `vllm`, which needs a
Linux/CUDA GPU and won't install on macOS). `hai-agents` talks to the hosted
Models/Agent API instead, no local model serving required.

---

## Part 1: Using the library (`holo_agent.py`)

```python
from holo_agent import HoloAgent

agent = HoloAgent()  # reads HAI_API_KEY / HOLO_BROWSER_PROFILE_ID from .env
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
3. **Close Chrome completely**, then zip and upload (this is a `test/` script, but it's
   how you provision the library's auth, not a smoke test):
   ```
   ./venv/bin/python test/export_profile.py
   ```
   This zips `~/agent-profile`, uploads it via `client.browser_profiles`, and saves
   `HOLO_BROWSER_PROFILE_ID` into `.env`. Treat `profile.zip` as sensitive — it's
   gitignored and deleted automatically after upload.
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
./venv/bin/pip install "hai-agents[desktop,cli]"
```

Then:

```python
result = agent.run_local(
    "Open Gmail and summarize unread messages",
    session_id="<id printed by `hai local desktop`>",
)
```

```
# one-time setup: ./venv/bin/python test/local_agent.py
# in another terminal:
./venv/bin/hai local desktop     # prints a session_id, needs Accessibility +
                                  # Screen Recording permissions (System Settings ->
                                  # Privacy & Security) — grant these yourself
```

Not yet tested end-to-end — the OS permission grant is an interactive step only you
can do. Prefer Option A above unless a task needs something outside the browser.

---

## Part 2: Running the smoke tests (`test/`)

```
./venv/bin/python test/run_task.py gmail_travel_sync
./venv/bin/python test/run_task.py work_summary
./venv/bin/python test/run_task.py flight_search   # no auth needed, safe default for testing the pipeline
./venv/bin/python test/run_task.py linkedin_dm --param lead_profile_url=https://linkedin.com/in/... --param message="hey, following up"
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

### Self-heal test

Once a task runs reliably once, rerun it after deliberately changing the target
page's layout (resize the window, change zoom, toggle a dark-mode/theme setting,
or use a different account state) and confirm Holo re-localizes instead of
clicking blind. Capture this on video — it's demo beat #5.
