"""Loads and lists inferred workflow routines.

A "workflow" here is the JSON routine that Ashu's Claude screen-recording
parser is expected to produce: a name, a natural-language description, and
an ordered list of steps to hand to Holo. Until that parser lands, workflows
are just JSON files sitting in WORKFLOWS_DIR.
"""

import json
from dataclasses import dataclass
from pathlib import Path

WORKFLOWS_DIR = Path(__file__).parent.parent / "workflows"


@dataclass
class Workflow:
    id: str
    name: str
    description: str
    steps: list[str]

    @classmethod
    def from_file(cls, path: Path) -> "Workflow":
        data = json.loads(path.read_text())
        return cls(
            id=path.stem,
            name=data["name"],
            description=data.get("description", ""),
            steps=data.get("steps", []),
        )


def list_workflows() -> list[Workflow]:
    if not WORKFLOWS_DIR.exists():
        return []
    return sorted(
        (Workflow.from_file(p) for p in WORKFLOWS_DIR.glob("*.json")),
        key=lambda w: w.id,
    )


def get_workflow(workflow_id: str) -> Workflow:
    path = WORKFLOWS_DIR / f"{workflow_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"No workflow named '{workflow_id}' in {WORKFLOWS_DIR}")
    return Workflow.from_file(path)
