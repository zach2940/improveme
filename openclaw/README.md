# OpenClaw heartbeat scheduling (exploratory)

Explores replacing `improveme schedule`'s blind fixed-time cron with OpenClaw's
heartbeat mechanism: an agent that polls periodically and decides *for itself*
whether a saved workflow is worth running right now, plus native messaging
notifications (WhatsApp included) instead of custom Meta API code.

This does **not** touch `improveme`'s actual Holo execution (`HoloAgent`,
`holo_client.py`) - it only wraps the scheduling/notification layer around the
existing, working `improveme run <id> --yes` command.

## What's confirmed working

- `openclaw` (npm package, real/published, `steipete`-maintained) installs and runs.
- `skills/improveme-workflows/SKILL.md` installs correctly via
  `openclaw skills install openclaw/skills/improveme-workflows` and is picked up
  by `openclaw skills check` once `improveme` is on `PATH` (activate the repo's
  `.venv` first: `source .venv/bin/activate`).
- WhatsApp is a real, first-class OpenClaw channel
  (`openclaw channels login --channel whatsapp` - links via WhatsApp Web QR code).

## What's NOT yet verified end-to-end

- **WhatsApp login is interactive** (scan a QR code with your phone) - not
  something that can be done non-interactively. Run
  `openclaw channels login --channel whatsapp` yourself and follow the prompt.
- **A live heartbeat cycle actually firing and running the skill** hasn't been
  tested - that requires the gateway running (`openclaw gateway run`) and waiting
  for a real heartbeat interval (default 30m), or manually triggering one via
  `openclaw system heartbeat` (check `--help` for the exact invocation - not
  confirmed here).
- **Whether `heartbeat_respond`'s `notificationText` actually reaches WhatsApp**
  specifically (vs. whatever OpenClaw's default channel is) once WhatsApp is
  configured.

## Setup (to actually run this)

```
source .venv/bin/activate        # gets `improveme` onto PATH
npm install -g openclaw          # or install locally + use ./node_modules/.bin/openclaw
openclaw setup
openclaw skills install openclaw/skills/improveme-workflows
openclaw channels login --channel whatsapp   # interactive QR scan
openclaw gateway run                          # starts the heartbeat loop
```
