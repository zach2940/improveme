"""Interactive terminal UI for browsing and running skills.

A REPL-style interface: a scrollable transcript on top, a command input
at the bottom. Skills come from workflows/skills.json (improveme.workflows),
re-read on every command so it always reflects the current file. Running a
skill calls holo_client.run(), which is still a stub pending Holo's real
API contract - see clients/holo/holo_client.py.
"""

from __future__ import annotations

import json
import shlex

import click
from textual.app import App, ComposeResult
from textual.containers import Container
from textual.widgets import Footer, Input, RichLog

from improveme.clients.holo import holo_client
from improveme.workflows import (
    Workflow,
    add_workflow,
    delete_workflow,
    get_workflow,
    list_workflows,
    update_workflow,
)

ADD_TEMPLATE = """{
  "name": "",
  "description": "",
  "steps": [
    ""
  ]
}
"""

HELP_TEXT = """\
[b]Commands[/b]
  list                 list all skills
  show <id>            show one skill's full detail
  run <id> [--remote]  run a skill now (via Holo, local desktop by default)
  add                  add a new skill ($EDITOR)
  edit <id>            edit a skill ($EDITOR)
  delete <id> --yes    delete a skill
  help                 show this message
  quit                 exit
"""


class ImproveMeApp(App):
    CSS = """
    Screen {
        layout: vertical;
        background: $surface;
    }
    #log {
        height: 1fr;
        padding: 1 2 0 2;
        background: $surface;
    }
    #input-bar {
        height: 3;
        margin: 0 1 1 1;
        border: round #d97757;
        padding: 0 1;
    }
    #cmd-input {
        border: none;
        background: transparent;
        padding: 0;
    }
    #cmd-input:focus {
        border: none;
    }
    """

    BINDINGS = [("ctrl+c", "quit", "Quit")]

    def __init__(self) -> None:
        super().__init__()
        self.title = "improveme"

    def compose(self) -> ComposeResult:
        yield RichLog(id="log", markup=True, wrap=True)
        with Container(id="input-bar"):
            yield Input(placeholder="type a command (help for list)", id="cmd-input")
        yield Footer()

    def on_mount(self) -> None:
        log = self.query_one(RichLog)
        log.write("[b]improveme[/b] [dim]— type `help` for commands[/dim]\n")
        self.print_list()
        self.query_one(Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        event.input.value = ""
        if not text:
            return
        log = self.query_one(RichLog)
        log.write(f"\n[#d97757]>[/#d97757] {text}")
        self.dispatch(text)

    def dispatch(self, text: str) -> None:
        log = self.query_one(RichLog)
        try:
            parts = shlex.split(text)
        except ValueError as e:
            log.write(f"[red]{e}[/red]")
            return
        if not parts:
            return
        cmd, *args = parts

        handlers = {
            "list": self.cmd_list,
            "ls": self.cmd_list,
            "show": self.cmd_show,
            "run": self.cmd_run,
            "add": self.cmd_add,
            "edit": self.cmd_edit,
            "delete": self.cmd_delete,
            "rm": self.cmd_delete,
            "help": self.cmd_help,
            "quit": self.action_quit,
            "exit": self.action_quit,
        }
        handler = handlers.get(cmd)
        if handler is None:
            log.write(f"[red]Unknown command '{cmd}'.[/red] Type `help` for the list.")
            return
        handler(args)

    def print_list(self) -> None:
        log = self.query_one(RichLog)
        workflows = list_workflows()
        if not workflows:
            log.write("No skills found. Use `add` or `improveme infer <recording>`.")
            return
        for wf in workflows:
            log.write(f"  [#d97757]{wf.id}[/#d97757]\t{wf.name} ({len(wf.steps)} steps)")

    def cmd_list(self, args: list[str]) -> None:
        self.print_list()

    def cmd_help(self, args: list[str]) -> None:
        self.query_one(RichLog).write(HELP_TEXT)

    def cmd_show(self, args: list[str]) -> None:
        log = self.query_one(RichLog)
        if not args:
            log.write("[red]Usage: show <id>[/red]")
            return
        try:
            wf = get_workflow(args[0])
        except FileNotFoundError as e:
            log.write(f"[red]{e}[/red]")
            return
        self.print_workflow(wf)

    def print_workflow(self, wf: Workflow) -> None:
        log = self.query_one(RichLog)
        log.write(f"[b]{wf.name}[/b] [dim]({wf.id})[/dim]")
        log.write(wf.description)
        for i, step in enumerate(wf.steps, 1):
            log.write(f"  {i}. {step}")

    def cmd_run(self, args: list[str]) -> None:
        log = self.query_one(RichLog)
        if not args:
            log.write("[red]Usage: run <id> [--remote][/red]")
            return
        remote = "--remote" in args
        ids = [a for a in args if a != "--remote"]
        if not ids:
            log.write("[red]Usage: run <id> [--remote][/red]")
            return
        try:
            wf = get_workflow(ids[0])
        except FileNotFoundError as e:
            log.write(f"[red]{e}[/red]")
            return
        self.print_workflow(wf)
        try:
            result = holo_client.run(wf, remote=remote)
        except (NotImplementedError, ValueError, RuntimeError) as e:
            log.write(f"[red]{e}[/red]")
            return
        log.write(f"[green]{result}[/green]")

    def cmd_delete(self, args: list[str]) -> None:
        log = self.query_one(RichLog)
        if not args:
            log.write("[red]Usage: delete <id> --yes[/red]")
            return
        workflow_id, confirmed = args[0], "--yes" in args or "-y" in args
        try:
            wf = get_workflow(workflow_id)
        except FileNotFoundError as e:
            log.write(f"[red]{e}[/red]")
            return
        if not confirmed:
            log.write(
                f"Type `delete {workflow_id} --yes` to confirm deleting '{wf.name}'."
            )
            return
        delete_workflow(workflow_id)
        log.write(f"[green]Deleted skill '{workflow_id}'.[/green]")

    def cmd_add(self, args: list[str]) -> None:
        log = self.query_one(RichLog)
        with self.suspend():
            edited = click.edit(ADD_TEMPLATE, extension=".json")
        if edited is None:
            log.write("[yellow]No changes made, aborting.[/yellow]")
            return
        try:
            data = json.loads(edited)
        except json.JSONDecodeError as e:
            log.write(f"[red]Invalid JSON: {e}[/red]")
            return
        name = data.get("name", "").strip()
        steps = [s.strip() for s in data.get("steps", []) if s.strip()]
        if not name or not steps:
            log.write("[red]'name' and at least one step are required.[/red]")
            return
        wf = add_workflow(name=name, description=data.get("description", "").strip(), steps=steps)
        log.write(f"[green]Added skill '{wf.id}'.[/green]")

    def cmd_edit(self, args: list[str]) -> None:
        log = self.query_one(RichLog)
        if not args:
            log.write("[red]Usage: edit <id>[/red]")
            return
        workflow_id = args[0]
        try:
            wf = get_workflow(workflow_id)
        except FileNotFoundError as e:
            log.write(f"[red]{e}[/red]")
            return
        template = json.dumps(
            {"id": wf.id, "name": wf.name, "description": wf.description, "steps": wf.steps},
            indent=2,
        )
        with self.suspend():
            edited = click.edit(template, extension=".json")
        if edited is None:
            log.write("[yellow]No changes made.[/yellow]")
            return
        try:
            data = json.loads(edited)
        except json.JSONDecodeError as e:
            log.write(f"[red]Invalid JSON: {e}[/red]")
            return
        name = data.get("name", "").strip()
        steps = [s.strip() for s in data.get("steps", []) if s.strip()]
        if not name or not steps:
            log.write("[red]'name' and at least one step are required.[/red]")
            return
        updated = Workflow(
            id=(data.get("id") or wf.id).strip() or wf.id,
            name=name,
            description=data.get("description", "").strip(),
            steps=steps,
        )
        update_workflow(workflow_id, updated)
        log.write(f"[green]Updated skill '{updated.id}'.[/green]")


def run() -> None:
    ImproveMeApp().run()
