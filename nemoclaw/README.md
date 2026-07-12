# NemoClaw heartbeat scheduling

Replaces `improveme schedule`'s blind fixed-time cron with a heartbeat-driven
agent that polls periodically and decides *for itself* whether a saved workflow
is worth running right now, and pushes native WhatsApp notifications when it
finds something worth telling you — instead of custom Meta API code.

This does **not** touch `improveme`'s actual Holo execution (`HoloAgent`,
`holo_client.py`) — it only wraps the scheduling/notification layer around the
existing, unmodified `improveme run <id> --yes` command.

**What's actually running under the hood is [OpenClaw](https://github.com/openclaw/openclaw)**
— an open-source, model-agnostic agent framework (heartbeat, skills, and
multi-channel messaging are all native OpenClaw features). This folder is
named `nemoclaw` per the NVIDIA Challenge naming, but no NVIDIA/NemoClaw
component (OpenShell sandboxing, Nemotron models) is actually integrated here —
that would require a separate, from-scratch NemoClaw sandbox install (see
"NemoClaw vs. this" below) that doesn't carry over any of this config.

## Confirmed working, tested end-to-end

- OpenClaw installs, runs as a persistent background service (macOS LaunchAgent), and stays up.
- `skills/improveme-workflows/SKILL.md` installs and is recognized, wrapping the
  real `improveme run <id> --yes` command.
- WhatsApp linked via QR code and confirmed **sending real messages**
  (`openclaw message send --channel whatsapp ...` delivered successfully).
- Heartbeat configured: fires every 1h, with a custom prompt that checks
  specific saved workflows and decides whether to run them.

## Quickstart

```bash
# 1. Get `improveme` onto PATH
source .venv/bin/activate

# 2. Install OpenClaw
npm install -g openclaw

# 3. Baseline config + workspace
openclaw setup

# 4. Install the skill that wraps `improveme run`
openclaw skills install nemoclaw/skills/improveme-workflows
openclaw skills check --agent main   # confirm it shows as ready, not "needs setup"

# 5. Configure the heartbeat: how often, and what to check each cycle
openclaw config set agents.defaults.heartbeat.every "1h"
openclaw config set agents.defaults.heartbeat.prompt "Check whether any improveme workflow (see the improveme-workflows skill) is worth running right now. Run <your-workflow-id> if it hasn't been checked in the last N hours. If nothing needs attention, reply HEARTBEAT_OK. If a workflow found something notable, call heartbeat_respond with notify: true and a short notificationText summarizing it."

# 6. Link WhatsApp (interactive — scan the QR code with your phone,
#    WhatsApp app -> Settings -> Linked Devices -> Link a Device)
openclaw channels login --channel whatsapp

# 7. Get your own WhatsApp identity, then set it as the heartbeat delivery target
openclaw directory self --channel whatsapp
openclaw config set agents.defaults.heartbeat.target whatsapp
openclaw config set agents.defaults.heartbeat.to '"<your-number-in-E.164>"'   # note the nested quotes — must be a JSON string

# 8. First-run auth: local gateway auth + command owner
openclaw config set gateway.auth.mode none          # loopback-only, single-user setup
openclaw config set commands.ownerAllowFrom '["whatsapp:<your-number>"]'
openclaw config set plugins.allow '["whatsapp"]'

# 9. Install + restart the gateway service so everything above takes effect
openclaw gateway install
openclaw gateway restart
```

### If you hit "scope upgrade pending approval" / "device identity required"

This happened during initial setup — first CLI-to-gateway connections need their
scope approved. Run `openclaw doctor --fix` first (repairs the LaunchAgent and
surfaces the exact pending request id), then:

```bash
openclaw devices approve --latest
```

It may report "Direct scope access failed; using local fallback" — that's fine,
it still approves. Repeat if a *new* request appears after a scope changes
(e.g. going from read to write) — each capability bump needs its own approval.

### Send a one-off test message (sanity check before waiting for a real heartbeat)

```bash
openclaw message send --channel whatsapp --target "<your-number>" --message "test"
```

## Verifying it's actually working

```bash
openclaw gateway status     # Runtime: running, Connectivity probe: ok
openclaw channels status    # WhatsApp: enabled, configured, linked, running, connected
openclaw config get agents.defaults.heartbeat   # confirms every/prompt/target/to
```

Then either wait for a real heartbeat cycle (per `every`), or check
`openclaw system heartbeat --help` / `openclaw system event --help` for how to
trigger one manually (not confirmed here — check current CLI help, this changes
between OpenClaw versions).

## Why doesn't `improveme` just wrap OpenClaw internally, instead of this being a separate setup?

Two real constraints, not just a design preference:

1. **Different runtime, different lifecycle.** OpenClaw is a Node.js application
   that runs as an always-on background daemon (a gateway + WebSocket server +
   channel connections) — not a library you import. `improveme` is a Python CLI
   meant to be invoked on demand (`improveme run <id>`) or fired once by cron.
   Embedding OpenClaw inside `improveme` would mean a Python package spawning
   and supervising a separate Node.js daemon's full lifecycle (install, start,
   crash recovery, log management) — a second, harder failure surface, for
   something that already works as its own standalone, already-configured
   service.
2. **The dependency direction is already correct the other way around.**
   OpenClaw is the outer scheduler/dispatcher; `improveme` is the leaf tool it
   calls into via the `improveme-workflows` skill. Having `improveme` "wrap"
   OpenClaw would invert that — the tool being called would be trying to manage
   the thing calling it.

A thinner, real improvement *would* be worth doing later: an `improveme
heartbeat install` convenience command that runs steps 2-9 above for you,
rather than requiring the manual walkthrough — automation over the existing
separate install, not embedding it.

## NemoClaw vs. this

NVIDIA's actual NemoClaw (OpenShell sandboxing + Nemotron local models) is a
**separate, from-scratch install** that creates an isolated sandbox — none of
the config above carries over into it automatically (confirmed, no documented
import/mount path). If pursuing the literal NVIDIA Challenge integration later:

```bash
curl -fsSL https://www.nvidia.com/nemoclaw.sh | bash
```

macOS Apple Silicon requires Docker Desktop or Colima running first (Intel Macs
are unsupported). This would need the skill + heartbeat + WhatsApp setup above
redone entirely inside the new sandbox.
