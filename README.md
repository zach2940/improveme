# workflow-recorder

Records screen activity, identifies common daily workflows, and automates them without requiring user feedback — built on H Company's [browser-use](https://github.com/browser-use/browser-use).

## improveme CLI

```
pip install -e .
cd recorder && npm install && cd ..   # one-time
improveme record                       # record a session in the browser, then review + approve candidates
improveme list                         # show approved workflows
improveme run <workflow-id>            # run one now via Holo (local desktop by default; --remote for the cloud sandbox)
improveme schedule <workflow-id> --at "08:00"   # cron-schedule a daily run
improveme unschedule <workflow-id>     # remove its cron schedule
```

`improveme record` wraps the recorder (`recorder/`, a local Express server + browser tab — screen
capture is browser-only) and chains straight into `improveme infer` when you're done, so
record → review → approve is one command instead of three manual steps across two tools. Run
`improveme infer` on its own if you already have a `workflows/candidates.json` and just want to
review it.

Workflow JSON lives in `workflows/skills.json`. Holo execution (`improveme/clients/holo/holo_client.py`,
backed by `HoloAgent` in `improveme/clients/holo/holo_agent.py`) is wired up and working — see
`improveme/clients/holo/README.md` for auth setup. `improveme run` defaults to local desktop mode
(drives your own logged-in machine; confirmed reliable) since the cloud sandbox's auth path
(browser-profile upload) is currently broken on macOS. Public-web tasks needing no login work in
either mode out of the box.
