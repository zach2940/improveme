import click

from improveme.workflows import delete_workflow, get_workflow


@click.command("delete")
@click.argument("workflow_id")
@click.option("--yes", "-y", is_flag=True, help="Skip the confirmation prompt.")
def delete_cmd(workflow_id: str, yes: bool):
    """Delete a skill."""
    try:
        workflow = get_workflow(workflow_id)
    except FileNotFoundError as e:
        raise click.ClickException(str(e))

    if not yes and not click.confirm(
        f"Delete skill '{workflow.name}' ({workflow.id})?", default=False
    ):
        click.echo("Cancelled.")
        return

    delete_workflow(workflow_id)
    click.echo(f"Deleted skill '{workflow.id}'.")
