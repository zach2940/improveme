import click

from improveme.workflows import list_workflows


@click.command("list")
def list_cmd():
    """List inferred workflows available to run or schedule."""
    workflows = list_workflows()
    if not workflows:
        click.echo("No workflows found yet. Run `improveme infer <recording>` first.")
        return
    for wf in workflows:
        click.echo(f"{wf.id}\t{wf.name} ({len(wf.steps)} steps)")
