---
name: improveme-workflows
description: "Run improveme's saved daily workflows (flight price checks, LinkedIn outreach, etc.) via Holo, and check whether a workflow is worth running right now instead of on a blind fixed schedule."
homepage: https://github.com/zach2940/improveme
metadata:
  {
    "openclaw":
      {
        "emoji": "🤖",
        "os": ["darwin", "linux"],
        "requires": { "bins": ["improveme"] },
      },
  }
---

# improveme workflows

Wraps the `improveme` CLI so an OpenClaw agent (via its heartbeat) can decide *when*
a saved workflow is worth running, instead of firing blindly on a fixed cron time
like `improveme schedule <id> --at "08:00"` does today.

`improveme`'s own Holo integration (local desktop mode by default) is unchanged -
this skill only wraps the *scheduling* decision and the *notification*, not the
actual browser/desktop execution.

## List available workflows

```
improveme list
```

## Check one workflow's steps before running it

```
improveme show <workflow-id>
```

## Run a workflow now

```
improveme run <workflow-id> --yes
```

Runs via Holo's local desktop mode (drives the operator's actual logged-in
machine). Takes 1-3 minutes depending on the workflow. Prints a plain-text
summary of what happened, including a replay link.

## Heartbeat usage

On each heartbeat, decide whether any saved workflow is worth running right now
rather than always running every workflow every cycle:

- For price-tracking workflows (e.g. `sfo-las-flight-price-tracker`), only run if
  it hasn't been run in the last several hours, or if you have reason to think the
  price may have moved.
- For outreach workflows (e.g. `linkedin-new-connection-outreach`), running once a
  day is enough - don't re-run more often than that.
- If nothing is worth running, reply `HEARTBEAT_OK` and do nothing.
- If a workflow ran and found something notable (a price drop, a new
  connection to reach out to), call `heartbeat_respond` with `notify: true` and a
  short `notificationText` summarizing the result - this is what reaches the
  operator's connected messaging channel (e.g. WhatsApp, if configured via
  `openclaw channels login --channel whatsapp`).
- If a workflow's run fails or doesn't complete cleanly, say so plainly rather
  than guessing at what happened.
