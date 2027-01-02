"""~/.trellis/guard: prove the guard is there, change the two lists, update it or take it away."""

import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

from . import betterleaks, lists, path, scan
from .system import (BIN, EXEC, HOME, HOOKS, PROOF, CannotCheck, guarded_exec, real_program,
                     remote_repositories)

SOURCE = "https://codeload.github.com/dkoenawan/trellis/tar.gz/refs/heads/main"
USAGE = """usage: ~/.trellis/guard COMMAND
  check            prove that git and gh go through the guard
  private "NAME"   add a private name
  allow "TEXT"     mark a false alarm, in this repository only
  forget "TEXT"    undo either of the two
  update [FOLDER]  bring in the newest guard
  remove           take the guard and its PATH change away, and keep the two lists"""


def version():
    try:
        return (HOME / "VERSION").read_text().strip()
    except OSError:
        return "unknown version"


def goes_through(name):
    """Whether typing `name` here reaches the stand-in."""
    found = shutil.which(name)
    if not found or Path(found).resolve() != (BIN / name).resolve():
        return False
    done = subprocess.run([name, PROOF], capture_output=True, text=True, timeout=30)
    return done.returncode == 0 and done.stdout == "trellis\n"


def problems():
    found = []
    for name in path.NAMES:
        if real_program(name) and not goes_through(name):
            found.append(f"{name} does not go through the guard: it is {shutil.which(name)}. "
                         f"{BIN} must come first on PATH. On your own machine, open a new terminal and "
                         f"start Claude or remote control again from it")
    if not os.access(HOOKS / "pre-push", os.X_OK):
        found.append("the push hook is missing")
    if not guarded_exec():
        found.append(f"{EXEC} is missing, so a push made by a hook or a script would not be checked")
    if not betterleaks.is_the_pinned_one(scan.BETTERLEAKS):
        found.append("Betterleaks is missing or is not the pinned version")
        return found
    proof = scan.Outgoing()
    proof.say("proof", "Made Up Name")
    try:
        if not scan.findings_in(proof, ["Made Up Name"], set()):
            found.append("Betterleaks does not find what it should")
    except CannotCheck as problem:
        found.append(str(problem))
    return found


def check():
    found = problems()
    for each in found:
        print(f"guard not ready: {each}")
    if found:
        return 1
    count = len(lists.private_names())
    names = f"{count} private name{'s' if count != 1 else ''}" if count else "no private names"
    print(f"guard ready, {version()}, {names}")
    if not real_program("gh"):
        print("gh is not installed, so GitHub cannot be asked, and a push to any GitHub repository is checked")
    return 0


def these_repositories():
    """Every GitHub repository this folder's remotes point to: in a fork, both."""
    found = list(dict.fromkeys(each for values in remote_repositories().values() for each in values))
    if not found:
        raise SystemExit("trellis guard: run this in a repository that has a GitHub remote")
    return found


def in_the_cloud(variable, entry):
    if os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        print(f"This thread only. To keep it, add to {variable} in the environment's settings: {entry}")


def add_private(term):
    lists.add(lists.NAMES, term)
    print(f"added to your private names: {term}")
    in_the_cloud(lists.NAMES_VARIABLE, term)


def allow(term):
    for repository in these_repositories():
        lists.add(lists.ALLOWED, f"{repository}: {term}")
        print(f"allowed in {repository}: {term}")
        in_the_cloud(lists.ALLOWED_VARIABLE, f"{repository}: {term}")


def forget(term):
    entries = [f"{each}: {term}" for values in remote_repositories().values() for each in values]
    removed = [lists.remove(lists.NAMES, term)]
    removed += [lists.remove(lists.ALLOWED, entry) for entry in entries]
    print(f"forgotten: {term}" if any(removed) else f"not in either list here: {term}")
    for variable, wanted in ((lists.NAMES_VARIABLE, [term]), (lists.ALLOWED_VARIABLE, entries)):
        if {each.lower() for each in wanted} & {each.lower() for each in lists.from_variable(variable)}:
            print(f"It is also in {variable}: take it out of the environment's settings.")


def update(folder=None):
    system = ["--system"] if (HOME / "links").exists() else []
    with tempfile.TemporaryDirectory(prefix="trellis-update-") as temporary:
        if folder is None:
            with urllib.request.urlopen(SOURCE, timeout=120) as response:
                with tarfile.open(fileobj=io.BytesIO(response.read()), mode="r:gz") as archive:
                    archive.extractall(temporary, filter="data")
            folder = next(Path(temporary).iterdir())
        installer = Path(folder) / "guard/install.py"
        return subprocess.run([sys.executable, "-I", str(installer), *system]).returncode


def remove():
    path.unlink(HOME / "links", BIN)
    path.remove(Path.home(), HOME / "created")
    for name in ("bin", "hooks", "git-core", "lib"):
        shutil.rmtree(HOME / name, ignore_errors=True)
    for name in ("guard", "betterleaks", "VERSION", "lock"):
        (HOME / name).unlink(missing_ok=True)
    print(f"removed. Your two lists are still in {HOME}. Open a new shell for PATH to change.")


def main(argv):
    command, rest = argv[0] if argv else None, argv[1:]
    term = rest[0].strip() if len(rest) == 1 else ""
    if command == "check" and not rest:
        return check()
    if command in ("private", "allow", "forget") and term and "\n" not in term and ";" not in term:
        {"private": add_private, "allow": allow, "forget": forget}[command](term)
        return 0
    if command == "update" and len(rest) <= 1:
        return update(*rest)
    if command == "remove" and not rest:
        remove()
        return 0
    print(USAGE, file=sys.stderr)
    return 2
