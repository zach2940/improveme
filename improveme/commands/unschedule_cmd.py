import click

from improveme import cron
from improveme.workflows import get_workflow


@click.command("unschedule")
@click.argument("workflow_id")
def unschedule_cmd(workflow_id: str):
    """Remove a workflow's cron schedule."""
    try:
        get_workflow(workflow_id)
    except FileNotFoundError as e:
        raise click.ClickException(str(e))

    if cron.remove(workflow_id):
        click.echo(f"Removed the schedule for '{workflow_id}'.")
    else:
        click.echo(f"'{workflow_id}' wasn't scheduled.")
