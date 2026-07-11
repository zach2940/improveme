import click

from improveme import cron
from improveme.workflows import get_workflow


@click.command("schedule")
@click.argument("workflow_id")
@click.option("--at", "at_time", required=True, help='When to run, e.g. "08:00" or a cron expression.')
@click.option("--yes", "-y", is_flag=True, help="Skip the confirmation prompt.")
def schedule_cmd(workflow_id: str, at_time: str, yes: bool):
    """Schedule a workflow to run automatically via cron (which invokes Holo)."""
    try:
        workflow = get_workflow(workflow_id)
    except FileNotFoundError as e:
        raise click.ClickException(str(e))

    try:
        cron_expr = cron.parse_schedule(at_time)
    except ValueError as e:
        raise click.ClickException(str(e))

    click.echo(f"{workflow.name}: {workflow.description}")
    for i, step in enumerate(workflow.steps, 1):
        click.echo(f"  {i}. {step}")

    if not yes and not click.confirm(
        f"\nSchedule this to run every day at '{at_time}' (cron: '{cron_expr}'), unattended?",
        default=True,
    ):
        click.echo("Cancelled.")
        return

    cron.install(workflow_id, at_time)
    click.echo(f"Scheduled. Cron will run `improveme run {workflow_id} --yes` at '{cron_expr}'.")
    click.echo(f"To cancel: improveme unschedule {workflow_id}")
