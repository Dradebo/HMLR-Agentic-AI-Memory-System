#!/usr/bin/env python3
"""
Copy the HMLR socket client + Codex skill into a destination folder and
emit a sample manifest snippet so Codex CLI can be wired quickly.
"""

import argparse
import os
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_FILES = [
    ("integrations", "hmlr_socket_client.py"),
    ("integrations", "codex_skill.py"),
]

MANIFEST_TEMPLATE = """# Add this to your Codex CLI skill configuration
- name: hmlr-memory
  entry: {entry_path}
  hooks:
    before_request: hook_before
    after_response: hook_after
  env:
    HMLR_SOCKET: {socket_path}
    HMLR_SECRET: {secret}
"""


def install(dest: Path, socket_path: str, secret: str):
    dest.mkdir(parents=True, exist_ok=True)
    for folder, filename in SKILL_FILES:
        src = REPO_ROOT / folder / filename
        shutil.copy2(src, dest / filename)

    entry_path = dest / "codex_skill.py"
    manifest = MANIFEST_TEMPLATE.format(
        entry_path=str(entry_path),
        socket_path=socket_path or "/tmp/hmlr.sock",
        secret=secret or "CHANGE_ME"
    )
    manifest_path = dest / "hmlr_manifest.yaml"
    manifest_path.write_text(manifest)

    print(f"✅ Copied Codex skill files into {dest}")
    print(f"📄 Sample manifest snippet written to {manifest_path}")
    print("➡️  Add the snippet to your Codex CLI skill config to finish wiring.")


def main():
    parser = argparse.ArgumentParser(description="Install HMLR Codex skill files")
    parser.add_argument(
        "--dest",
        default=os.path.expanduser("~/.codex/skills/hmlr"),
        help="Destination folder for the skill files"
    )
    parser.add_argument(
        "--socket",
        default="/tmp/hmlr.sock",
        help="Socket path Codex CLI should use"
    )
    parser.add_argument(
        "--secret",
        default="CHANGE_ME",
        help="Shared secret for HMLR socket auth"
    )
    args = parser.parse_args()
    install(Path(args.dest), args.socket, args.secret)


if __name__ == "__main__":
    main()
