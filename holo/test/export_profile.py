#!/usr/bin/env python3
"""
Zips a local Chrome profile directory and uploads it via the browser_profiles
API, so cloud sessions can start already logged into Gmail/LinkedIn/etc.

Docs: https://hub.hcompany.ai/computer-use-agents/browser/profiles.md

You must create and log into the profile yourself first (this script never
touches your credentials):

    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \\
        --user-data-dir="$HOME/agent-profile"

Log into Gmail, LinkedIn, etc. in that window, then close Chrome completely
before running this script.

Usage:
    python export_profile.py [--profile-dir ~/agent-profile] [--name my-gmail-linkedin]
"""

import argparse
import os
import zipfile
from pathlib import Path

import requests
from dotenv import load_dotenv
from hai_agents import Client

HERE = Path(__file__).parent
ENV_PATH = HERE.parent / ".env"


def zip_profile(profile_dir: Path, zip_path: Path) -> None:
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _dirs, files in os.walk(profile_dir):
            for file in files:
                full = Path(root) / file
                zf.write(full, full.relative_to(profile_dir))


def upload(zip_path: Path, name: str) -> str:
    client = Client()

    upload_info = client.browser_profiles.initiate_browser_profile_upload()

    with zip_path.open("rb") as f:
        resp = requests.post(
            upload_info.upload_url,
            data=upload_info.upload_fields,
            files={"file": ("profile.zip", f, "application/zip")},
        )
        resp.raise_for_status()

    profile = client.browser_profiles.complete_browser_profile_upload(
        profile_id=upload_info.profile_id,
        name=name,
        browser_name="chromium",
        browser_version="131",
    )
    return profile.id


def save_profile_id(profile_id: str) -> None:
    lines = []
    if ENV_PATH.exists():
        lines = [
            l for l in ENV_PATH.read_text().splitlines() if not l.startswith("HOLO_BROWSER_PROFILE_ID=")
        ]
    lines.append(f"HOLO_BROWSER_PROFILE_ID={profile_id}")
    ENV_PATH.write_text("\n".join(lines) + "\n")


def main() -> None:
    load_dotenv(ENV_PATH)

    parser = argparse.ArgumentParser()
    parser.add_argument("--profile-dir", default=str(Path.home() / "agent-profile"))
    parser.add_argument("--name", default="zach-gmail-linkedin")
    args = parser.parse_args()

    if not os.environ.get("HAI_API_KEY"):
        raise SystemExit("HAI_API_KEY not set — copy .env.example to .env and fill it in")

    profile_dir = Path(args.profile_dir).expanduser()
    if not profile_dir.exists():
        raise SystemExit(
            f"{profile_dir} doesn't exist — launch Chrome with --user-data-dir first "
            "and log in, per this file's docstring."
        )

    zip_path = HERE / "profile.zip"
    print(f"Zipping {profile_dir} -> {zip_path}")
    zip_profile(profile_dir, zip_path)
    print(f"Zip size: {zip_path.stat().st_size / 1e6:.1f} MB")

    print("Uploading...")
    profile_id = upload(zip_path, args.name)
    print(f"Uploaded. profile_id = {profile_id}")

    save_profile_id(profile_id)
    print(f"Saved HOLO_BROWSER_PROFILE_ID to {ENV_PATH}")

    zip_path.unlink()
    print("Cleaned up local zip.")


if __name__ == "__main__":
    main()
