# workflow-recorder

Records screen activity, identifies common daily workflows, and automates them without requiring user feedback — built on H Company's [browser-use](https://github.com/browser-use/browser-use).

## improveme CLI

```
cd recorder && npm start               # record a session -> workflows/candidates.json
pip install -e .
improveme infer                        # review candidates, approve the ones worth keeping
improveme list                         # show approved workflows
improveme run <workflow-id>            # run one now (yes/no confirm)
improveme schedule <workflow-id> --at "08:00"   # cron-schedule a daily run
improveme unschedule <workflow-id>     # remove its cron schedule
```

Workflow JSON lives in `workflows/skills.json`. Claude segmentation (`improveme/clients/claude_client.py`)
and Holo execution (`improveme/clients/holo/holo_client.py`) are both stubbed until those pieces land.
See `improveme/clients/holo/README.md` for the Holo API layer itself, which is already working
underneath the stub (`HoloAgent` in `improveme/clients/holo/holo_agent.py`), including auth setup —
a workflow needs an authenticated browser profile or local desktop session to reach Gmail/LinkedIn;
public-web tasks work out of the box.
