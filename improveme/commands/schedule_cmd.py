import click

from improveme.workflows import get_workflow


@click.command("schedule")
@click.argument("workflow_id")
@click.option("--at", "at_time", required=True, help='When to run, e.g. "08:00" or a cron expression.')
@click.option("--yes", "-y", is_flag=True, help="Skip the confirmation prompt.")
def schedule_cmd(workflow_id: str, at_time: str, yes: bool):
    """Schedule a workflow to run automatically via Holo."""
    try:
        workflow = get_workflow(workflow_id)
    except FileNotFoundError as e:
        raise click.ClickException(str(e))

    click.echo(f"{workflow.name}: {workflow.description}")
    if not yes and not click.confirm(f"Schedule this to run at '{at_time}'?", default=True):
        click.echo("Cancelled.")
        return

    raise click.ClickException(
        "Scheduler is not wired up yet. "
        f"Would schedule workflow '{workflow.name}' at '{at_time}'."
    )
