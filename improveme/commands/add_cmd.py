import json

import click

from improveme.workflows import add_workflow

TEMPLATE = """{
  "name": "",
  "description": "",
  "steps": [
    ""
  ]
}
"""


@click.command("add")
def add_cmd():
    """Manually add a new skill by editing its JSON in $EDITOR."""
    click.echo("Opening $EDITOR to define the new skill (name, description, steps)...")
    edited = click.edit(TEMPLATE, extension=".json")
    if edited is None:
        click.echo("No changes made, aborting.")
        return

    try:
        data = json.loads(edited)
    except json.JSONDecodeError as e:
        raise click.ClickException(f"Invalid JSON: {e}")

    name = data.get("name", "").strip()
    if not name:
        raise click.ClickException("'name' is required.")
    description = data.get("description", "").strip()
    steps = [s.strip() for s in data.get("steps", []) if s.strip()]
    if not steps:
        raise click.ClickException("At least one step is required.")

    workflow = add_workflow(name=name, description=description, steps=steps)
    click.echo(f"Added skill '{workflow.id}'.")
