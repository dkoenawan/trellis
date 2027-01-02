"""The one change outside ~/.trellis/: the stand-ins come first on PATH."""

import os
import re
from pathlib import Path

OPEN, CLOSE = "# >>> trellis guard >>>", "# <<< trellis guard <<<"
BLOCK = re.compile(rf"\n?{OPEN}\n.*?{CLOSE}\n", re.S)
NAMES = ("git", "gh")


def block(bin_folder):
    return (f"{OPEN}\n"
            f'case "$PATH" in "{bin_folder}:"*) ;; *) export PATH="{bin_folder}:$PATH" ;; esac\n'
            f"{CLOSE}\n")


def shell_files(home):
    """(file, whether the block also goes at its top). .bashrc stops early for a shell nobody types in."""
    files = [(home / ".bashrc", True), (home / ".profile", False)]
    files += [(home / name, False) for name in (".bash_profile", ".bash_login", ".zshenv", ".zshrc")
              if (home / name).exists()]
    return files


def add(home, bin_folder):
    for file, top in shell_files(home):
        text = BLOCK.sub("", file.read_text()) if file.exists() else ""
        if text and not text.endswith("\n"):
            text += "\n"
        ours = block(bin_folder)
        file.write_text((ours if top and text else "") + text + ours)


def remove(home):
    for file, _ in shell_files(home):
        if file.exists():
            text = file.read_text()
            if OPEN in text:
                file.write_text(BLOCK.sub("", text))


def link(bin_folder, system):
    """For a cloud environment, whose shells may read none of those files. Returns what was linked."""
    linked = []
    for name in NAMES:
        target, ours = system / name, bin_folder / name
        if target.is_symlink() and os.readlink(target) == str(ours):
            linked.append(target)
        elif not target.exists() and not target.is_symlink():
            target.symlink_to(ours)
            linked.append(target)
        else:
            print(f"trellis guard: {target} is already there, so it was left alone")
    return linked


def unlink(record, bin_folder):
    if not record.exists():
        return
    for line in record.read_text().splitlines():
        target = Path(line)
        if target.is_symlink() and os.readlink(target) == str(bin_folder / target.name):
            target.unlink()
    record.unlink()
