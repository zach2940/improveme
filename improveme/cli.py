import click

from improveme.commands.add_cmd import add_cmd
from improveme.commands.delete_cmd import delete_cmd
from improveme.commands.edit_cmd import edit_cmd
from improveme.commands.infer_cmd import infer_cmd
from improveme.commands.list_cmd import list_cmd
from improveme.commands.record_cmd import record_cmd
from improveme.commands.run_cmd import run_cmd
from improveme.commands.schedule_cmd import schedule_cmd
from improveme.commands.show_cmd import show_cmd
from improveme.commands.unschedule_cmd import unschedule_cmd


@click.group(invoke_without_command=True)
@click.pass_context
def main(ctx: click.Context):
    """improveme: infer daily workflows from a recording, then run or schedule them via Holo."""
    if ctx.invoked_subcommand is None:
        ctx.invoke(tui_cmd)


@click.command("tui")
def tui_cmd():
    """Launch the interactive terminal UI to browse and run skills."""
    from improveme.tui import run

    run()


main.add_command(record_cmd)
main.add_command(list_cmd)
main.add_command(show_cmd)
main.add_command(run_cmd)
main.add_command(schedule_cmd)
main.add_command(unschedule_cmd)
main.add_command(infer_cmd)
main.add_command(add_cmd)
main.add_command(edit_cmd)
main.add_command(delete_cmd)
main.add_command(tui_cmd)


if __name__ == "__main__":
    main()
