"""The one change outside ~/.trellis/: the stand-ins come first on PATH."""

import os
import re
from pathlib import Path

OPEN, CLOSE = "# >>> trellis guard >>>", "# <<< trellis guard <<<"
# Bytes, as a shell file need not be UTF-8, and only our own lines: removing leaves the rest as it was.
BLOCK = re.compile(rf"^{OPEN}\n.*?^{CLOSE}\n".encode(), re.M | re.S)
NAMES = ("git", "gh")


def block(bin_folder):
    return (f"{OPEN}\n"
            f'case "$PATH" in "{bin_folder}:"*) ;; *) export PATH="{bin_folder}:$PATH" ;; esac\n'
            f"{CLOSE}\n").encode()


def shell_files(home):
    """(file, whether the block also goes at its top). .bashrc stops early for a shell nobody types in."""
    files = [(home / ".bashrc", True), (home / ".profile", False)]
    files += [(home / name, False) for name in (".bash_profile", ".bash_login", ".zshenv", ".zshrc")
              if (home / name).exists()]
    return files


def add(home, bin_folder, created):
    """Add the block, and note in `created` each file that was not there before."""
    made = created.read_text().splitlines() if created.exists() else []
    for file, top in shell_files(home):
        if not file.exists():
            made.append(str(file))
        text = BLOCK.sub(b"", file.read_bytes()) if file.exists() else b""
        if text and not text.endswith(b"\n"):
            text += b"\n"
        ours = block(bin_folder)
        file.write_bytes((ours if top and text else b"") + text + ours)
    created.write_text("".join(f"{each}\n" for each in dict.fromkeys(made)))


def remove(home, created):
    made = created.read_text().splitlines() if created.exists() else []
    for file, _ in shell_files(home):
        if file.exists() and OPEN.encode() in file.read_bytes():
            text = BLOCK.sub(b"", file.read_bytes())
            if text or str(file) not in made:
                file.write_bytes(text)
            else:
                file.unlink()
    created.unlink(missing_ok=True)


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
