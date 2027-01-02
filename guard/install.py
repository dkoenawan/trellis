#!/usr/bin/env python3
"""Install or update the privacy guard in ~/.trellis/.

    python3 guard/install.py            on a machine
    python3 guard/install.py --system   in a cloud environment's setup script: also links git and gh
                                        into /usr/local/bin, for shells that read no profile
"""

import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from trellis_guard import betterleaks, path, system  # noqa: E402
from trellis_guard.push import CLIENT_HOOKS  # noqa: E402
from trellis_guard.system import MARK  # noqa: E402

def python():
    """A Python that stays: not one from a project's own environment. It needs 3.10 or newer."""
    found = "/usr/bin/python3" if os.access("/usr/bin/python3", os.X_OK) else sys.executable
    if subprocess.run([found, "-c", "import sys; sys.exit(sys.version_info < (3, 10))"]).returncode:
        raise SystemExit(f"trellis guard: {found} is older than Python 3.10, not installed")
    return found


def script(file, library, module, call):
    """A stand-in. -I keeps a project's own files from being loaded in place of Python's."""
    file.write_text(f"#!{python()} -I\n"
                    f"# {MARK}\n"
                    "import sys\n"
                    f"sys.path.insert(0, {str(library)!r})\n"
                    f"from trellis_guard import {module}\n"
                    f"sys.exit({module}.{call})\n")
    file.chmod(0o700)


# git's own commands that send something out, which the stand-in has to see.
SENDS = ("push", "send-pack", "http-push")


def commands(real):
    """Every command of git's own. None of them can be an alias, so they need no look."""
    listed = subprocess.run([real, "--list-cmds=main,builtins"], capture_output=True, text=True, check=True)
    return sorted(set(listed.stdout.split()) - set(SENDS))


def exec_folder(folder, real):
    """A copy of git's own folder, made of links, in which `git` is the stand-in."""
    environment = {k: v for k, v in os.environ.items() if k != "GIT_EXEC_PATH"}
    source = Path(subprocess.run([real, "--exec-path"], env=environment, capture_output=True,
                                 text=True, check=True).stdout.strip())
    shutil.rmtree(folder / "git-core", ignore_errors=True)
    (folder / "git-core").mkdir()
    wrapper = folder / "git-core/git"
    # Python starts only for what may send. git's children run its other commands as quickly as before.
    straight = "|".join([*commands(real), "--shallow-file"])  # git gives this option on a shallow clone
    wrapper.write_text("#!/bin/sh\n"
                       f"# {MARK}\n"
                       f'case "${{0##*/}}" in git-push) exec {shlex.quote(str(folder / "bin/git"))} push "$@" ;; esac\n'
                       f'case "$1" in {straight}) exec {shlex.quote(str(source / "git"))} "$@" ;; esac\n'
                       f'exec {shlex.quote(str(folder / "bin/git"))} "$@"\n')
    wrapper.chmod(0o700)
    (folder / "git-core/git-push").symlink_to("git")
    system.mirror(source)


def install(home, system_folder=None):
    folder = home / ".trellis"
    folder.mkdir(mode=0o700, exist_ok=True)
    folder.chmod(0o700)
    (folder / ".gitignore").write_text("*\n")
    betterleaks.install(folder / "betterleaks")
    library = folder / "lib"
    library.mkdir(exist_ok=True)
    new = library / "trellis_guard.new"
    shutil.rmtree(new, ignore_errors=True)
    shutil.copytree(HERE / "trellis_guard", new, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.rmtree(library / "trellis_guard", ignore_errors=True)
    new.rename(library / "trellis_guard")
    for name in ("bin", "hooks"):
        (folder / name).mkdir(exist_ok=True)
    script(folder / "bin/git", library, "push", "main(sys.argv[1:])")
    script(folder / "bin/gh", library, "gh", "main(sys.argv[1:])")
    for name in CLIENT_HOOKS:
        script(folder / "hooks" / name, library, "push", f"hook({name!r}, sys.argv[1:])")
    script(folder / "guard", library, "cli", "main(sys.argv[1:])")
    real = system.real_program("git")
    if not real:
        raise SystemExit("trellis guard: git is not installed")
    system.EXEC = folder / "git-core"
    exec_folder(folder, real)
    plugin = json.loads((HERE.parent / ".claude-plugin/plugin.json").read_text())
    (folder / "VERSION").write_text(plugin["version"] + "\n")
    path.add(home, folder / "bin", folder / "created")
    if system_folder:
        linked = path.link(folder / "bin", system_folder)
        (folder / "links").write_text("".join(f"{each}\n" for each in linked))
    return folder


def main(argv):
    if argv not in ([], ["--system"]):
        print(__doc__, file=sys.stderr)
        return 2
    folder = install(Path.home(), Path("/usr/local/bin") if argv else None)
    print(f"trellis guard installed in {folder}. Start Claude, and remote control, again from a new terminal, "
          f"then run: {folder}/guard check")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
