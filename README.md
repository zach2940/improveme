# workflow-recorder

Records screen activity, identifies common daily workflows, and automates them without requiring user feedback — built on H Company's [browser-use](https://github.com/browser-use/browser-use).

## improveme CLI

```
pip install -e .
improveme list                        # show inferred workflows
improveme run <workflow-id>            # run one now (yes/no confirm)
improveme schedule <workflow-id> --at "08:00"   # schedule a run
improveme infer <recording-path>       # segment + infer a new workflow (Claude)
```

Workflow JSON lives in `workflows/*.json`. Claude segmentation (`improveme/clients/claude_client.py`)
and Holo replay (`improveme/clients/holo_client.py`) are stubbed until those pieces land.
