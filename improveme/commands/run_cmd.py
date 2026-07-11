import click

from improveme.clients.holo import holo_client
from improveme.workflows import get_workflow


@click.command("run")
@click.argument("workflow_id")
@click.option("--yes", "-y", is_flag=True, help="Skip the confirmation prompt.")
def run_cmd(workflow_id: str, yes: bool):
    """Run a workflow now via Holo."""
    try:
        workflow = get_workflow(workflow_id)
    except FileNotFoundError as e:
        raise click.ClickException(str(e))

    click.echo(f"{workflow.name}: {workflow.description}")
    for i, step in enumerate(workflow.steps, 1):
        click.echo(f"  {i}. {step}")

    if not yes and not click.confirm("Run this workflow now?", default=True):
        click.echo("Cancelled.")
        return

    try:
        result = holo_client.run(workflow)
    except (NotImplementedError, ValueError, RuntimeError) as e:
        raise click.ClickException(str(e))

    click.echo(result)
