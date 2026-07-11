from pathlib import Path

import click

from improveme.clients import claude_client


@click.command("infer")
@click.argument("recording_path", type=click.Path(exists=True, path_type=Path))
def infer_cmd(recording_path: Path):
    """Segment a screen recording and infer a workflow via Claude."""
    try:
        workflow = claude_client.infer_workflow(recording_path)
    except NotImplementedError as e:
        raise click.ClickException(str(e))

    click.echo(workflow)
