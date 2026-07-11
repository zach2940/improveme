import json

import click

from improveme.workflows import Workflow, get_workflow, update_workflow


@click.command("edit")
@click.argument("workflow_id")
def edit_cmd(workflow_id: str):
    """Edit an existing skill's JSON in $EDITOR."""
    try:
        workflow = get_workflow(workflow_id)
    except FileNotFoundError as e:
        raise click.ClickException(str(e))

    template = json.dumps(
        {
            "id": workflow.id,
            "name": workflow.name,
            "description": workflow.description,
            "steps": workflow.steps,
        },
        indent=2,
    )
    click.echo(f"Opening $EDITOR to edit skill '{workflow.id}'...")
    edited = click.edit(template, extension=".json")
    if edited is None:
        click.echo("No changes made.")
        return

    try:
        data = json.loads(edited)
    except json.JSONDecodeError as e:
        raise click.ClickException(f"Invalid JSON: {e}")

    name = data.get("name", "").strip()
    if not name:
        raise click.ClickException("'name' is required.")
    steps = [s.strip() for s in data.get("steps", []) if s.strip()]
    if not steps:
        raise click.ClickException("At least one step is required.")

    updated = Workflow(
        id=(data.get("id") or workflow.id).strip() or workflow.id,
        name=name,
        description=data.get("description", "").strip(),
        steps=steps,
    )
    update_workflow(workflow_id, updated)
    click.echo(f"Updated skill '{updated.id}'.")
