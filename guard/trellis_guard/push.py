"""git: pushes are checked by a pre-push hook the stand-in adds for that one command.

git itself then says which refs are sent and to which address, however the push was typed. Every other
command is passed straight on. Where a command can push from inside another program, such as a project's
hook or a shell alias, the same hooks go with it, and they run the project's own hooks.
"""

import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

from . import scan
from .system import (BIN, HOOKS, PROOF, CannotCheck, destination, git, is_closed, real_program, text_of,
                     visibility)

# The hooks git runs on this side of a push. A hook added here must be harmless when it does nothing.
CLIENT_HOOKS = (
    "applypatch-msg", "pre-applypatch", "post-applypatch", "pre-commit", "pre-merge-commit",
    "prepare-commit-msg", "commit-msg", "post-commit", "pre-rebase", "post-checkout", "post-merge",
    "pre-push", "pre-auto-gc", "post-rewrite", "reference-transaction", "post-index-change",
    "sendemail-validate",
)
# Commands that run other programs, which may push.
RUNNERS = ("rebase", "submodule", "subtree", "bisect", "for-each-repo", "filter-branch")
# Commands that run a project's hooks, which may push.
HOOKED = ("commit", "merge", "am", "cherry-pick", "revert", "pull", "checkout", "switch", "worktree", "reset")
# git's own commands that can do neither: passed on as they are, without a look for aliases.
PLAIN = (
    "add", "apply", "archive", "blame", "branch", "bundle", "cat-file", "clean", "clone", "config",
    "describe", "diff", "diff-tree", "fetch", "for-each-ref", "format-patch", "gc", "grep", "hash-object",
    "help", "init", "log", "ls-files", "ls-remote", "ls-tree", "merge-base", "mv", "notes", "range-diff",
    "reflog", "remote", "restore", "rev-list", "rev-parse", "rm", "show", "show-ref", "sparse-checkout",
    "stash", "status", "symbolic-ref", "tag", "update-index", "update-ref", "version", "whatchanged",
    "write-tree", "commit-tree", "read-tree", "mktag", "mktree", "pack-refs", "prune", "repack", "fsck",
    "count-objects", "name-rev", "shortlog", "verify-commit", "verify-tag", "check-ignore", "check-attr",
    "check-ref-format", "var", "merge-tree", "merge-file", "index-pack", "pack-objects", "unpack-objects",
)
UNSENT = ("send-pack", "http-push")
TAKES_VALUE = ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env",
               "--attr-source")
NO_VERIFY = "TRELLIS_GUARD_NO_VERIFY"


def split(argv):
    """git's own options, the command, and the command's arguments."""
    at = 0
    while at < len(argv) and argv[at].startswith("-"):
        at += 2 if argv[at] in TAKES_VALUE else 1
    return argv[:at], argv[at] if at < len(argv) else None, argv[at + 1:]


def expand(globals_, command, rest):
    """Follow aliases to the command they stand for. A shell alias stays as it is."""
    for _ in range(10):
        if command in PLAIN + RUNNERS + HOOKED + UNSENT + ("push",):
            break
        found = git("config", "--get", f"alias.{command}", globals_=globals_, check=False)
        value = found.stdout.decode(errors="replace").strip()
        if not value or value.startswith("!"):
            break
        inner, command, more = split(shlex.split(value))
        globals_, rest = globals_ + inner, more + rest
    return globals_, command, rest


def has_hooks(globals_):
    found = git("rev-parse", "--path-format=absolute", "--git-path", "hooks", globals_=globals_, check=False)
    folder = Path(text_of(found.stdout))
    return found.returncode == 0 and any(os.access(folder / name, os.X_OK) for name in CLIENT_HOOKS)


def asks_no_verify(rest):
    options = rest[:rest.index("--")] if "--" in rest else rest
    return any(option.startswith("--no-veri") and "--no-verify".startswith(option) for option in options)


def with_our_hooks(globals_, command, rest):
    # Last of the -c options, so it wins over the project's settings and the caller's.
    return [*globals_, "-c", f"core.hooksPath={HOOKS}", command, *rest]


def plan(argv):
    """The arguments to hand to the real git."""
    globals_, command, rest = split(argv)
    if command is None:
        return argv
    globals_, command, rest = expand(globals_, command, rest)
    if command == "push":
        if not os.access(HOOKS / "pre-push", os.X_OK):
            raise CannotCheck("its push hook is missing")
        if asks_no_verify(rest):
            os.environ[NO_VERIFY] = "1"  # skips the project's hook as asked, never the guard
        else:
            os.environ.pop(NO_VERIFY, None)
        end = rest.index("--") if "--" in rest else len(rest)
        return with_our_hooks(globals_, command, rest[:end] + ["--verify"] + rest[end:])
    if command in UNSENT:
        refuse_unsent(command, rest)
    if command in PLAIN:
        return [*globals_, command, *rest]
    if command in HOOKED and not has_hooks(globals_):
        return [*globals_, command, *rest]
    return with_our_hooks(globals_, command, rest)


def refuse_unsent(command, rest):
    """send-pack and http-push send without running a hook, so there is nothing to check them with."""
    targets = [each for each in rest if not each.startswith("-")]
    if targets and destination(targets[0])[0] == "other":
        return
    raise CannotCheck(f"git {command} sends without saying what, so use git push")


def main(argv):
    if argv == [PROOF]:
        print("trellis")
        return 0
    real = real_program("git")
    if not real:
        print("trellis guard: git is not installed", file=sys.stderr)
        return 127
    try:
        args = plan(argv)
    except CannotCheck as problem:
        print(f"trellis guard refused this push: {problem}", file=sys.stderr)
        return 1
    except Exception:
        # Never in the way of everyday git, and never letting a push through unread.
        if any(each in ("push", *UNSENT) for each in argv):
            print("trellis guard refused this push: it could not read the command", file=sys.stderr)
            return 1
        args = argv
    os.execv(real, ["git", *args])


# The hooks


class Objects:
    """git's objects, read one after another from one process."""

    def __init__(self):
        self.process = subprocess.Popen(
            [real_program("git"), "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            env={**os.environ, "GIT_NO_REPLACE_OBJECTS": "1"})

    def read(self, name):
        self.process.stdin.write(name.encode() + b"\n")
        self.process.stdin.flush()
        header = self.process.stdout.readline().split()
        if len(header) != 3:
            raise CannotCheck("an object is missing from this repository")
        content = self.process.stdout.read(int(header[2]))
        self.process.stdout.read(1)
        return header[1].decode(), content


def is_nothing(oid):
    return set(oid) == {"0"}


def destination_refs(url):
    listed = git("ls-remote", "--", url, check=False)
    if listed.returncode:
        return {}
    rows = (line.split("\t") for line in listed.stdout.decode(errors="replace").splitlines())
    return {name: oid for oid, name in (row for row in rows if len(row) == 2)}


def present(oids):
    """Those of these objects that are here."""
    if not oids:
        return set()
    answers = git("cat-file", "--batch-check", data="".join(f"{o}\n" for o in oids).encode()).decode()
    return {line.split()[0] for line in answers.splitlines() if not line.endswith("missing")}


def already_there(url, refs, remote_oids):
    """Commits the destination holds now. Remote-tracking branches are not asked: an address can change."""
    wanted = {*refs.values(), *remote_oids}
    missing = wanted - present(wanted)
    names = [name for name, oid in refs.items() if oid in missing and not name.endswith("^{}")]
    if names:
        git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", "--", url, *names, check=False)
    return present(wanted)


def changed_paths(parent, commit):
    """{path: (old blob, new mode, new blob)} for what differs from one parent, or from nothing."""
    ends = [parent, commit] if parent else ["--root", commit]
    raw = git("diff-tree", "-r", "-z", "--no-renames", "--no-commit-id", *ends)
    parts = raw.split(b"\x00")
    changed = {}
    for meta, path in zip(parts[0::2], parts[1::2]):
        _, new_mode, old, new, status = meta.decode().lstrip(":").split()
        if status != "D":
            changed[path.decode("utf-8", errors="replace")] = (old, new_mode, new)
    return changed


def added_lines(old, new):
    """The line numbers of `new` that `old` does not have."""
    patch = git("diff", "--no-color", "--no-ext-diff", "--no-textconv", "--text", "-U0", old, new)
    added = set()
    for start, count in re.findall(rb"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", patch, re.M):
        added.update(range(int(start), int(start) + int(count or 1)))
    return added


class Push:
    """Everything one push would make public."""

    def __init__(self):
        self.outgoing = scan.Outgoing()
        self.objects = Objects()
        self.blobs = set()

    def name(self, ref):
        """A branch or tag name the destination does not have yet."""
        for prefix, what in (("refs/heads/", "branch name"), ("refs/tags/", "tag name")):
            if ref.startswith(prefix):
                self.outgoing.say(f"{what} {ref.removeprefix(prefix)}", ref.removeprefix(prefix))
                return
        self.outgoing.say(f"ref name {ref}", ref)

    def person(self, place, line):
        self.outgoing.say(place, line.rsplit(" ", 2)[0])  # without the time

    def commit(self, oid):
        _, raw = self.objects.read(oid)
        head, _, message = raw.decode("utf-8", errors="replace").partition("\n\n")
        short = oid[:7]
        parents, other, skipping = [], [], False
        for line in head.split("\n"):
            key, _, value = line.partition(" ")
            if skipping and line.startswith(" "):
                continue
            skipping = key in ("gpgsig", "gpgsig-sha256")
            if key == "parent":
                parents.append(value)
            elif key in ("author", "committer"):
                self.person(f"commit {short}, {key}", value)
            elif key != "tree" and not skipping:
                other.append(line)
        self.outgoing.say(f"commit {short}, header", "\n".join(other))
        self.outgoing.say(f"commit {short}, message", message, numbered=True)
        self.files(oid, parents)

    def files(self, oid, parents):
        """What the commit brings that none of its parents has."""
        changes = [changed_paths(parent, oid) for parent in parents or [None]]
        for path in set(changes[0]).intersection(*changes):
            olds = [change[path][0] for change in changes]
            _, mode, new = changes[0][path]
            if all(is_nothing(old) for old in olds):
                self.outgoing.say(f"file name {path}", path)
            if mode == "160000" or (new, *olds) in self.blobs:
                continue
            self.blobs.add((new, *olds))
            added = None
            for old in olds:
                if not is_nothing(old):
                    lines = added_lines(old, new)
                    added = lines if added is None else added & lines
            if added is None or added:
                self.outgoing.file(path, self.objects.read(new)[1], f"{path} (commit {oid[:7]})", added)

    def tip(self, oid):
        """What a ref points to: follow tags, and return the commit there, if it is one."""
        kind, content = self.objects.read(oid)
        while kind == "tag":
            head, _, message = content.decode("utf-8", errors="replace").partition("\n\n")
            fields = dict(line.partition(" ")[::2] for line in head.split("\n"))
            self.outgoing.say(f"tag {oid[:7]}, name", fields.get("tag", ""))
            self.person(f"tag {oid[:7]}, tagger", fields.get("tagger", ""))
            self.outgoing.say(f"tag {oid[:7]}, message", message, numbered=True)
            oid = fields["object"]
            kind, content = self.objects.read(oid)
        if kind == "commit":
            return oid
        if kind == "blob":
            self.outgoing.file(oid[:7], content)
        else:
            for row in git("ls-tree", "-r", "-z", oid).split(b"\x00"):
                if row:
                    meta, path = row.split(b"\t", 1)
                    name = path.decode("utf-8", errors="replace")
                    self.outgoing.say(f"file name {name}", name)
                    if meta.split()[1] == b"blob":
                        self.outgoing.file(name, self.objects.read(meta.split()[2].decode())[1])
        return None

    def collect(self, url, updates):
        refs = destination_refs(url)
        commits = []
        for _, local, remote_ref, _ in updates:
            if remote_ref not in refs:
                self.name(remote_ref)
            commit = self.tip(local)
            if commit:
                commits.append(commit)
        there = already_there(url, refs, [old for *_, old in updates if not is_nothing(old)])
        if commits:
            wanted = "".join(f"{c}\n" for c in commits) + "".join(f"^{c}\n" for c in sorted(there))
            listed = git("rev-list", "--ignore-missing", "--stdin", data=wanted.encode()).decode().split()
            for oid in listed:
                self.commit(oid)
        return self.outgoing


def check_push(url, lines):
    """0 to let the push go on, 1 to stop it. Says why on stderr."""
    try:
        kind, repository = destination(url)
        if kind == "other":
            return 0
        found = visibility(repository)
        if is_closed(found):
            return 0
        rows = [line.split() for line in lines.decode("utf-8", errors="replace").splitlines()]
        updates = [row for row in rows if len(row) == 4 and not is_nothing(row[1])]
        if not updates:
            return 0
        outgoing = Push().collect(url, updates)
        report = scan.check(outgoing, repository)
        for note in scan.notes(outgoing):
            print(note, file=sys.stderr)
        if not report:
            return 0
        who = repository or "the destination"
        reason = f"{who} is public" if found else f"GitHub did not say that {who} is private"
        print(scan.refusal("push", reason, report), file=sys.stderr)
    except CannotCheck as problem:
        print(f"trellis guard refused this push: {problem}", file=sys.stderr)
    except Exception as problem:
        print(f"trellis guard refused this push: it could not read what is going out "
              f"({type(problem).__name__})", file=sys.stderr)
    return 1


def restore_environment():
    """Take our hooks setting back out, and keep the stand-ins first for whatever the hook starts."""
    ours = re.compile(rf"\s*'core\.hookspath'(='|=)?'?{re.escape(str(HOOKS))}'", re.I)
    if "GIT_CONFIG_PARAMETERS" in os.environ:
        os.environ["GIT_CONFIG_PARAMETERS"] = ours.sub("", os.environ["GIT_CONFIG_PARAMETERS"]).strip()
    os.environ["PATH"] = f"{BIN}{os.pathsep}{os.environ.get('PATH', '')}"


def hook(name, args):
    data = sys.stdin.buffer.read() if name == "pre-push" else None
    skip = False
    if name == "pre-push":
        skip = os.environ.pop(NO_VERIFY, None) is not None
        if check_push(args[1] if len(args) > 1 else args[0], data):
            return 1
    restore_environment()
    found = git("rev-parse", "--git-path", f"hooks/{name}", check=False)
    path = Path(text_of(found.stdout)).absolute()
    if skip or found.returncode or not os.access(path, os.X_OK) or path.parent.resolve() == HOOKS.resolve():
        return 0
    command = [str(path), *args]
    try:
        return subprocess.run(command, input=data).returncode
    except OSError:
        return subprocess.run(["sh", *command], input=data).returncode  # a hook with no first line
