"""Starts a recording session, waits for you to finish in the browser, then
offers to review the candidates it found.

The actual screen capture happens client-side (getDisplayMedia, browser-only)
via recorder/public/, uploaded to the local Express server in recorder/
server.js, which segments it with GPT-4o into workflows/candidates.json when
you stop-and-generate. This command just wraps starting/stopping that server
and chaining into `improveme infer` so record -> review -> approve feels like
one flow instead of three manual steps across two tools.
"""

import os
import subprocess
import webbrowser
from pathlib import Path

import click

REPO_ROOT = Path(__file__).parent.parent.parent
RECORDER_DIR = REPO_ROOT / "recorder"
CANDIDATES_PATH = REPO_ROOT / "workflows" / "candidates.json"
DEFAULT_PORT = 3000


@click.command("record")
@click.option("--port", default=DEFAULT_PORT, show_default=True, help="Port for the local recorder server.")
@click.option("--no-browser", is_flag=True, help="Don't auto-open the browser tab.")
def record_cmd(port: int, no_browser: bool):
    """Record a session, then review the candidate workflows it finds."""
    if not (RECORDER_DIR / "node_modules").exists():
        raise click.ClickException(
            f"{RECORDER_DIR}/node_modules is missing - run `cd recorder && npm install` first."
        )

    url = f"http://localhost:{port}"
    click.echo(f"Starting recorder at {url} ...")

    proc = subprocess.Popen(
        ["npm", "start"],
        cwd=RECORDER_DIR,
        env={**os.environ, "PORT": str(port)},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    try:
        ready = False
        for line in proc.stdout:
            click.echo(f"  [recorder] {line.rstrip()}")
            if "running at" in line:
                ready = True
                break
            if proc.poll() is not None:
                break

        if not ready:
            raise click.ClickException("Recorder server failed to start - see output above.")

        if not no_browser:
            webbrowser.open(url)
        click.echo(f"\nOpen {url} if it didn't open automatically.")
        click.echo(
            "Record your session in the browser, click stop-and-generate when "
            "done, then come back here."
        )
        click.pause("\nPress any key here once you're done recording...")
    finally:
        click.echo("Stopping recorder...")
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

    if not CANDIDATES_PATH.exists():
        click.echo("No candidates.json was written - nothing to review yet.")
        return

    if click.confirm("\nReview the candidates now?", default=True):
        from improveme.commands.infer_cmd import infer_cmd

        click.get_current_context().invoke(infer_cmd, candidates_path=CANDIDATES_PATH)
