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

Workflow JSON lives in `workflows/skills.json`. Holo execution (`improveme/clients/holo_client.py`)
is stubbed until that piece lands.
