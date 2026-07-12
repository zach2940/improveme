from pathlib import Path

import click

from improveme.clients import claude_client
from improveme.workflows import add_workflow


@click.command("infer")
@click.argument(
    "candidates_path",
    required=False,
    type=click.Path(exists=True, path_type=Path),
)
def infer_cmd(candidates_path: Path | None):
    """Review candidate workflows from the recorder and save the ones worth keeping.

    Reads workflows/candidates.json by default (or a path you pass in), shows each
    candidate with its steps and why it might be worth running daily, and lets you
    save or skip it one at a time. Saving just adds it to workflows/skills.json as
    a runnable skill - it doesn't schedule anything. Use `improveme schedule` for that.
    """
    try:
        candidates = claude_client.infer_workflow(candidates_path)
    except NotImplementedError as e:
        raise click.ClickException(str(e))

    click.echo(f"{len(candidates)} candidate workflow(s) found.\n")

    added = 0
    for i, c in enumerate(candidates, 1):
        click.echo(f"[{i}/{len(candidates)}] {c['name']}")
        if c["description"]:
            click.echo(f"  {c['description']}")
        for j, step in enumerate(c["steps"], 1):
            click.echo(f"    {j}. {step}")

        if click.confirm("\nSave this as a skill?", default=True):
            workflow = add_workflow(
                name=c["name"], description=c["description"], steps=c["steps"]
            )
            added += 1
            click.echo(f"Saved as '{workflow.id}'.\n")
        else:
            click.echo("Skipped.\n")

    click.echo(f"Done. {added}/{len(candidates)} skill(s) saved.")
    if added:
        click.echo("Use `improveme run <workflow-id>` to try one now, or")
        click.echo("`improveme schedule <workflow-id> --at \"08:00\"` to automate it daily.")
