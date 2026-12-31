#!/usr/bin/env python3
"""Portable, additive backups of URB personal files. No shell configuration."""
import argparse
import os
import re
import stat
import sys
import tempfile
import zipfile
import zlib
from collections import Counter
from datetime import datetime
from pathlib import Path

FORMAT = b"URB personal files v1"
MAX_BYTES = 64 * 1024 * 1024
MAX_FILES = 10000
NAME = r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}"
GROUP = rf"(?:_general|{NAME})"
RULES = {
    "Workspaces": rf"data/workspaces/{NAME}\.ws",
    "Notes": rf"data/(?:workspaces/notes/{NAME}\.md|productivity/{GROUP}/(?:notebook|Notes/{NAME})\.md)",
    "Tasks": rf"data/productivity/{GROUP}/Tasks/(?:task|done)\.[A-Za-z0-9]+",
    "Snippets": rf"data/productivity/{GROUP}/Snippets/{NAME}\.md",
    "Preferences": r"(?:config/(?:theme|style)(?:-(?:red|blue|god))?|config/themes/[a-z0-9][a-z0-9-]{0,39}\.(?:theme|logo)|data/palette/(?:favorites|recent))",
}
PATTERNS = ("config/theme", "config/theme-*", "config/style", "config/style-*", "config/themes/*", "data/palette/*", "data/workspaces/*.ws",
            "data/workspaces/notes/*.md", "data/productivity/*/notebook.md",
            "data/productivity/*/Notes/*.md", "data/productivity/*/Snippets/*.md",
            "data/productivity/*/Tasks/*")


def category(key):
    for label, rule in RULES.items():
        if re.fullmatch(rule, key):
            return label
    raise ValueError("Invalid archive entry. No files restored.")


def target(roots, key):
    group, *parts = key.split("/")
    path = roots[group]
    for part in parts:
        path = path / part
        if path.is_symlink():
            raise ValueError("Cannot use linked files or subfolders.")
        if part != parts[-1] and path.exists() and not path.is_dir():
            raise ValueError("A file blocks a destination directory.")
    if path.exists() and not path.is_file():
        raise ValueError("Expected a regular file.")
    return path


def files(roots):
    total = 0
    count = 0
    for pattern in PATTERNS:
        group, glob = pattern.split("/", 1)
        for path in sorted(roots[group].glob(glob)):
            key = group + "/" + path.relative_to(roots[group]).as_posix()
            try:
                category(key)
            except ValueError:
                continue
            path = target(roots, key)
            total += path.stat().st_size
            count += 1
            if count > MAX_FILES or total > MAX_BYTES:
                raise ValueError("Personal files exceed 10,000 files or 64 MiB.")
            yield key, path


def create(roots, archive):
    if archive.suffix.lower() != ".zip":
        raise ValueError("Choose a filename ending in .zip.")
    if archive.exists() or archive.is_symlink():
        raise ValueError("Backup already exists. Choose a different filename.")
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=archive.parent) as tmp:
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as out:
            out.comment = FORMAT
            for key, path in files(roots):
                out.write(path, key)
            if not out.filelist:
                raise ValueError("Nothing to back up yet.")
        tmp.flush()
        os.fsync(tmp.fileno())
        entries = read_archive(Path(tmp.name))
        os.link(tmp.name, archive)
    noun = "file" if len(entries) == 1 else "files"
    print(f"Created {archive} ({len(entries)} {noun})")
    print("Private, unencrypted ZIP. Store a copy outside this computer.")


def read_archive(path):
    if not path.is_file() or path.stat().st_size > MAX_BYTES + 4 * 1024 * 1024:
        raise ValueError("Expected a local URB backup within the size limit.")
    contents = {}
    total = 0
    with zipfile.ZipFile(path) as src:
        if src.comment != FORMAT or not 1 <= len(src.filelist) <= MAX_FILES:
            raise ValueError("Not a supported URB personal backup.")
        for entry in src.infolist():
            key = entry.orig_filename
            category(key)
            total += entry.file_size
            if (key in contents or total > MAX_BYTES or key != entry.filename
                    or stat.S_ISLNK(entry.external_attr >> 16)
                    or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
                raise ValueError("Duplicate, oversized or unsupported entry.")
            # Read and verify every CRC before changing a single destination.
            contents[key] = src.read(entry)
    return contents


def task_alternate(path):
    if path.parent.name == "Tasks":
        state, identity = path.name.split(".", 1)
        return path.with_name(("done." if state == "task" else "task.") + identity)
    return None


def inspect_or_restore(roots, archive, apply):
    contents = read_archive(archive)
    counts = Counter(category(key) for key in contents)
    paths = {target(roots, key): data for key, data in contents.items()}
    missing = {}
    for path, data in paths.items():
        # Toggling a task changes its prefix but not its identity.
        other = task_alternate(path)
        if other in paths:
            raise ValueError("Two states for one task. Create a fresh backup.")
        if path.exists() or (other and (other.exists() or other.is_symlink())):
            continue
        missing[path] = data
    print("  ".join(f"{label}: {counts[label]}" for label in RULES if counts[label]))
    print(f"Missing: {len(missing)}   Existing (kept): {len(paths)-len(missing)}")
    if not apply:
        return
    restored = 0
    for path, data in missing.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent) as temp:
            temp.write(data)
            temp.flush()
            try:
                os.link(temp.name, path)
                restored += 1
            except FileExistsError:
                continue
    print(f"Restored {restored} files. Existing files were not replaced.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("config", type=Path)
    parser.add_argument("action", choices=["create", "list", "show", "restore"])
    parser.add_argument("archive", nargs="?", type=Path)
    args = parser.parse_args()
    roots = {"data": args.data, "config": args.config}
    folder = args.data / "backups"
    if args.action == "list":
        for path in sorted(folder.glob("*.zip"), reverse=True):
            if path.is_file() and not path.is_symlink():
                print(path)
    elif args.action == "create":
        name = datetime.now().strftime("urb-%Y%m%d-%H%M%S-%f.zip")
        create(roots, args.archive or folder / name)
    elif args.archive is not None:
        inspect_or_restore(roots, args.archive, args.action == "restore")
    else:
        parser.error("Provide the path to the backup ZIP.")


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except (OSError, ValueError, RuntimeError, EOFError, zipfile.BadZipFile, zlib.error) as exc:
        print(f"Backup: {exc}", file=sys.stderr)
        sys.exit(1)
