"""Installs/removes cron entries that run `improveme run <id> --yes` on a schedule.

Each entry is tagged with a comment (# improveme:<workflow_id>) so re-scheduling
the same workflow replaces its old entry instead of stacking duplicates.
"""

import re
import subprocess
import sys

TAG_PREFIX = "# improveme:"


def parse_schedule(at_time: str) -> str:
    """Turn "08:00" into a cron expression; pass through anything that's already one."""
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", at_time.strip())
    if match:
        hour, minute = int(match.group(1)), int(match.group(2))
        if not (0 <= hour < 24 and 0 <= minute < 60):
            raise ValueError(f"'{at_time}' is not a valid time (expected HH:MM, 24h).")
        return f"{minute} {hour} * * *"

    if len(at_time.split()) == 5:
        return at_time.strip()

    raise ValueError(
        f"Couldn't parse '{at_time}' as a time (HH:MM) or a 5-field cron expression."
    )


def _read_crontab() -> list[str]:
    result = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    if result.returncode != 0:
        return []  # no crontab installed yet
    return result.stdout.splitlines()


def _write_crontab(lines: list[str]) -> None:
    content = "\n".join(lines) + ("\n" if lines else "")
    subprocess.run(["crontab", "-"], input=content, text=True, check=True)


def install(workflow_id: str, at_time: str) -> str:
    """Install (or replace) a cron entry for this workflow. Returns the cron expression used."""
    cron_expr = parse_schedule(at_time)
    tag = f"{TAG_PREFIX}{workflow_id}"
    command = f"{sys.executable} -m improveme.cli run {workflow_id} --yes"
    entry = f"{cron_expr} {command} {tag}"

    lines = [line for line in _read_crontab() if not line.strip().endswith(tag)]
    lines.append(entry)
    _write_crontab(lines)
    return cron_expr


def remove(workflow_id: str) -> bool:
    """Remove any cron entry for this workflow. Returns True if one was found and removed."""
    tag = f"{TAG_PREFIX}{workflow_id}"
    lines = _read_crontab()
    remaining = [line for line in lines if not line.strip().endswith(tag)]
    if len(remaining) == len(lines):
        return False
    _write_crontab(remaining)
    return True
