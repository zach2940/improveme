import os
import subprocess

import click

from improveme.clients.holo import holo_client
from improveme.workflows import get_workflow


def _send_whatsapp(message: str, target: str | None) -> None:
    """Best-effort WhatsApp notification via NemoClaw (openclaw under the hood).

    Failures here are warnings, not errors - a broken notification path
    shouldn't make `improveme run` itself look like it failed. See
    nemoclaw/README.md for how `target` gets linked/configured.
    """
    target = target or os.environ.get("WHATSAPP_NOTIFY_TARGET")
    if not target:
        click.echo(
            "(--notify set but no target: pass --notify <number> or set "
            "WHATSAPP_NOTIFY_TARGET in .env)",
            err=True,
        )
        return
    try:
        subprocess.run(
            ["openclaw", "message", "send", "--channel", "whatsapp", "--target", target, "--message", message],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        click.echo(f"(WhatsApp notification sent to {target})")
    except FileNotFoundError:
        click.echo("(--notify set but `openclaw` isn't installed - see nemoclaw/README.md)", err=True)
    except subprocess.CalledProcessError as e:
        click.echo(f"(WhatsApp notification failed: {e.stderr.strip()})", err=True)
    except subprocess.TimeoutExpired:
        click.echo("(WhatsApp notification timed out)", err=True)


@click.command("run")
@click.argument("workflow_id")
@click.option("--yes", "-y", is_flag=True, help="Skip the confirmation prompt.")
@click.option(
    "--remote",
    is_flag=True,
    help="Use the cloud sandbox instead of your local machine. Needs an "
    "authenticated browser profile for anything behind a login (currently "
    "broken on macOS) - local desktop mode (the default) is the reliable path.",
)
@click.option(
    "--notify",
    is_flag=False,
    flag_value="__default__",
    default=None,
    metavar="[NUMBER]",
    help="Send a WhatsApp update when the run finishes (success or failure), "
    "via NemoClaw - see nemoclaw/README.md for setup. Uses "
    "WHATSAPP_NOTIFY_TARGET from .env if no number is given.",
)
def run_cmd(workflow_id: str, yes: bool, remote: bool, notify: str | None):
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

    notify_target = None if notify == "__default__" else notify

    try:
        result = holo_client.run(workflow, remote=remote)
    except (NotImplementedError, ValueError, RuntimeError) as e:
        if notify is not None:
            _send_whatsapp(f"improveme: '{workflow_id}' failed - {e}", notify_target)
        raise click.ClickException(str(e))

    click.echo(result)
    if notify is not None:
        _send_whatsapp(f"improveme: '{workflow_id}' finished:\n\n{result}", notify_target)
