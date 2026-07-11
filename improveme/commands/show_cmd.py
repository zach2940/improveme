import click

from improveme.workflows import get_workflow


@click.command("show")
@click.argument("workflow_id")
def show_cmd(workflow_id: str):
    """Print one skill's full detail without running it."""
    try:
        workflow = get_workflow(workflow_id)
    except FileNotFoundError as e:
        raise click.ClickException(str(e))

    click.echo(f"{workflow.id}: {workflow.name}")
    click.echo(workflow.description)
    click.echo()
    for i, step in enumerate(workflow.steps, 1):
        click.echo(f"  {i}. {step}")
