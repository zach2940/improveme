# improveme

Records a session of you using your computer, infers the daily workflows worth
automating from it, and replays them unattended via H Company's
[Holo3.1](https://hcompany.ai/holo3.1) computer-use agent — a live natural-language
instruction each run, not a recorded coordinate macro, so it keeps working when a
site's layout changes.

## Setup

```
pip install -e .
cd recorder && npm install && cd ..   # one-time, for the recorder's browser UI
cp .env.example .env                  # fill in ANTHROPIC_API_KEY and HAI_API_KEY
```

- `ANTHROPIC_API_KEY` — the recorder uses Claude to segment your session into candidate workflows.
- `HAI_API_KEY` — get one at [Portal-H](https://portal.hcompany.ai/); this runs the actual Holo replay. See `improveme/clients/holo/README.md` for auth setup details (local desktop vs. cloud sandbox).

## The full flow

```
improveme record
```
Starts a local recorder server and opens a browser tab. Use your computer normally —
it screenshots your screen every ~10s. When you're done, stop-and-generate in the
browser: Claude segments the session into candidate daily workflows and writes them
to `workflows/candidates.json`. The command then drops you straight into review:

```
improveme infer
```
(Runs automatically at the end of `record`, or on its own if you already have a
`candidates.json`.) Walks through each candidate — name, description, steps — and
asks yes/no to approve it. Approved ones are saved into `workflows/skills.json`,
the CLI's source of truth for everything below.

```
improveme list                    # see what's approved
improveme show <workflow-id>      # see one workflow's full step list
```

```
improveme run <workflow-id>
```
Runs it right now via Holo, with a yes/no confirmation first. Defaults to **local
desktop mode** — Holo drives your actual machine, using whatever you're already
logged into (no account isolation, no cookie transfer, confirmed reliable). Pass
`--remote` to use H Company's cloud sandbox instead, which starts logged out unless
you've set up an authenticated browser profile (see the Holo README — this path is
currently broken on macOS due to Keychain-encrypted cookies not surviving the
transfer).

**Get a WhatsApp update when a run finishes** (via [NemoClaw](nemoclaw/README.md) —
setup required first):

```
improveme run <workflow-id> --notify                    # uses WHATSAPP_NOTIFY_TARGET from .env
improveme run <workflow-id> --notify "+15555550123"      # or pass a number directly
```

Sends a message either way (success or failure) once the run completes. If you'd
rather not touch `improveme run` itself, the same thing works as a plain shell
chain instead:

```
improveme run <workflow-id> --yes && openclaw message send --channel whatsapp --target "+15555550123" --message "improveme: <workflow-id> finished"
```

```
improveme schedule <workflow-id> --at "08:00"
improveme unschedule <workflow-id>
```
Installs (or removes) a cron entry that runs `improveme run <workflow-id> --yes`
daily at that time — the "automates them without requiring user feedback" part.
Purely local crontab edits; nothing touches Holo until the schedule actually fires.
Always runs, blindly, at the fixed time.

**Smarter alternative: [NemoClaw](nemoclaw/README.md) heartbeat scheduling.**
Instead of a fixed cron time, an agent polls periodically and *decides for itself*
whether a workflow is worth running (e.g. skip a price check if nothing's likely
changed), and can push the result straight to WhatsApp when it finds something
worth telling you — no `--notify` flag needed, since the agent handles both the
trigger and the notification. Full setup in `nemoclaw/README.md`; short version
once NemoClaw is installed and WhatsApp is linked:

```
openclaw skills install nemoclaw/skills/improveme-workflows
openclaw config set agents.defaults.heartbeat.every "1h"
openclaw config set agents.defaults.heartbeat.prompt "Check whether any improveme workflow is worth running right now via the improveme-workflows skill..."
openclaw gateway install && openclaw gateway restart
```

This runs alongside `improveme schedule`, not instead of it — both are valid,
independent ways to automate a workflow; `improveme schedule` stays the simpler
option if you just want a fixed daily time.

```
improveme add      # hand-write a skill in $EDITOR instead of recording one
improveme edit <id>
improveme delete <id> --yes
improveme tui       # interactive terminal UI for all of the above, in one session
```

## Architecture

Two pieces, joined by `workflows/skills.json`:

- **`recorder/`** — a local Express server + browser tab (screen capture is
  browser-only, hence the tab) that segments your session with Claude and writes
  candidate workflows.
- **`improveme/clients/holo/`** — wraps H Company's `hai-agents` SDK behind
  `HoloAgent`, the thing that actually executes a workflow's steps. See
  `improveme/clients/holo/README.md` for the full auth story (local desktop vs.
  cloud sandbox, and known platform quirks worth knowing before you rely on this
  for a real demo).

`improveme/clients/holo/holo_client.py` is the bridge: it takes an approved
`Workflow` and runs all its steps as one multi-turn Holo session (the first
step starts the session, each following step is sent as a follow-up message on
the same session) — one trajectory per workflow run, not one per step.

- **`nemoclaw/`** (optional) — heartbeat-driven scheduling and WhatsApp
  notifications, wrapping `improveme run` from the outside without touching
  Holo execution at all. See `nemoclaw/README.md`.
