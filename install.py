#!/usr/bin/env python3
"""Install or verify the local Deepu Roblox package. Python 3.10+, standard library."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile


NAME = "deepu-roblox"
REPO = Path(__file__).resolve().parent
SKILL = Path("skills") / NAME
COMMAND = Path("commands") / (NAME + ".md")


def checksum(file):
    sha = hashlib.sha256()
    with file.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk)
    return sha.hexdigest()


def inventory(client):
    manifest = REPO / SKILL / "release.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if (data["skill"] != NAME or data["version"] != "7.2.1-blender" or
            (REPO / SKILL / "template/VERSION").read_text().strip() != data["version"]):
        raise ValueError("Unexpected skill or release version.")
    files = {SKILL / "release.json": checksum(manifest)}
    for filename, entry in data["files"].items():
        rel = Path(filename)
        if rel.anchor or ".." in rel.parts or "\\" in filename or ":" in filename:
            raise ValueError(f"Unsafe manifest path: {filename}")
        files[SKILL / rel] = entry["sha256"]
    for required in ("prevention.md","tools/check_performance.py","template/glide.py","template/portrait.py","SKILL.md", "template/studio.py", "template/VERSION", "LICENSE",
                     "scene-prompts.md", "template/scene_prompts.py", "word-shots.md", "template/word_cuts.py", "template/pace.py", "template/ball_contact.py",
                     "template/sightlines.py", "template/pitch.py", "template/prop_detail.py",
                     "assets/Word-Shots-6.4.blend", "assets/Deepu-6.4-Phone.html", "tests/word_lab.py"):
        if SKILL / required not in files:
            raise ValueError(f"Missing manifest entry: {required}")
    if client == "opencode":
        files[COMMAND] = checksum(REPO / COMMAND)
    return files


def check_file(root, rel, digest):
    file = root / rel
    if (file.is_symlink() or not file.is_file() or
            not file.resolve().is_relative_to(root) or checksum(file) != digest):
        raise ValueError(f"Missing or changed file: {file}")


def verify(root, files):
    for rel, digest in files.items():
        check_file(root, rel, digest)


def install(root, files, targets, upgrade):
    existing = [rel for rel in targets if (root / rel).exists()]
    if existing and not upgrade:
        if len(existing) == len(targets):
            try:
                verify(root, files)
                return
            except ValueError:
                pass
        raise ValueError(f"Existing installation at {root / existing[0]}. "
                         "Use --upgrade to back it up before replacement.")

    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".deepu-stage-", dir=root) as tmp:
        stage = Path(tmp)
        for rel, digest in files.items():
            check_file(REPO, rel, digest)
            (stage / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / rel, stage / rel)
        verify(stage, files)

        moved, added = [], []
        if existing:
            backup = Path(tempfile.mkdtemp(prefix=".deepu-backup-", dir=root))
            print("Previous installation backup:", backup)
        try:
            for rel in existing:
                (backup / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).rename(backup / rel)
                moved.append(rel)
            for rel in targets:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                if os.path.lexists(root / rel):
                    raise ValueError(f"Destination in use: {root / rel}")
                (stage / rel).rename(root / rel)
                added.append(rel)
            verify(root, files)
        except BaseException:
            for rel in reversed(added):
                (root / rel).rename(stage / rel)
            for rel in reversed(moved):
                (backup / rel).rename(root / rel)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", choices=["opencode", "claude"], default="opencode")
    parser.add_argument("--root", type=Path, help="Override the client's config directory")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--verify", action="store_true", help="Check installed files without changing them")
    action.add_argument("--upgrade", action="store_true", help="Back up and replace an existing installation")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.error("Use Python 3.10 or newer.")
    default = (Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "opencode"
               if args.client == "opencode" else Path.home() / ".claude")
    root = (args.root or default).expanduser().resolve()
    targets = [SKILL, COMMAND] if args.client == "opencode" else [SKILL]
    for rel in targets:
        target = root / rel
        if target.is_symlink() or not target.resolve().is_relative_to(root):
            parser.error(f"Refusing a linked destination: {target}")
        if REPO.is_relative_to(target) or target.is_relative_to(REPO / SKILL):
            parser.error("Install outside the source skill directory.")
    files = inventory(args.client)
    if args.verify:
        verify(root, files)
    else:
        install(root, files, targets, args.upgrade)
    print(f"Verified {len(files)} files for {args.client}: {root / SKILL}")
    print("Try /deepu-roblox in your chat.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"Install check failed: {error}")
