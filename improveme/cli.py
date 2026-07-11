import click

from improveme.commands.infer_cmd import infer_cmd
from improveme.commands.list_cmd import list_cmd
from improveme.commands.run_cmd import run_cmd
from improveme.commands.schedule_cmd import schedule_cmd


@click.group()
def main():
    """improveme: infer daily workflows from a recording, then run or schedule them via Holo."""


main.add_command(list_cmd)
main.add_command(run_cmd)
main.add_command(schedule_cmd)
main.add_command(infer_cmd)


if __name__ == "__main__":
    main()
