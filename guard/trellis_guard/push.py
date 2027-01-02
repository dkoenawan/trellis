"""git: pushes are checked by a pre-push hook the stand-in adds for that one command.

git itself then says which refs are sent and to which address, however the push was typed. Every other
command is passed straight on, with one setting: GIT_EXEC_PATH points to a copy of git's own folder in
which `git` is the stand-in. git puts that folder first on PATH for whatever it starts, so a push made
by a hook, a shell alias or a script that git runs comes back through here.
"""

import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

from . import scan
from .system import (EXEC, HOOKS, PROOF, CannotCheck, destination, git, guarded_exec, is_closed,
                     real_program, remote_repositories, text_of, visibility)

# The hooks a push can run. The stand-in's folder holds these and passes them on to the project's.
CLIENT_HOOKS = ("pre-push", "reference-transaction")
# git's own commands that cannot be an alias: no look at the settings is needed for them.
BUILTIN = (
    "add", "am", "apply", "archive", "bisect", "blame", "branch", "bundle", "cat-file", "check-attr",
    "check-ignore", "check-ref-format", "checkout", "cherry-pick", "clean", "clone", "commit",
    "commit-tree", "config", "count-objects", "describe", "diff", "diff-tree", "fetch", "for-each-ref",
    "for-each-repo", "format-patch", "fsck", "gc", "grep", "hash-object", "help", "index-pack", "init",
    "log", "ls-files", "ls-remote", "ls-tree", "merge", "merge-base", "merge-file", "merge-tree", "mktag",
    "mktree", "mv", "name-rev", "notes", "pack-objects", "pack-refs", "prune", "pull", "push",
    "range-diff", "read-tree", "rebase", "reflog", "remote", "repack", "reset", "restore", "rev-list",
    "rev-parse", "revert", "rm", "shortlog", "show", "show-ref", "sparse-checkout", "stash", "status",
    "submodule", "switch", "symbolic-ref", "tag", "unpack-objects", "update-index", "update-ref", "var",
    "verify-commit", "verify-tag", "version", "whatchanged", "worktree", "write-tree",
)
UNSENT = ("send-pack", "http-push")
SERVED = ("receive-pack", "upload-pack", "upload-archive")  # the far end of someone's push or fetch
MANY = 200  # more new commits than this, and it pays to fetch before reading them all
TAKES_VALUE = ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env",
               "--attr-source", "--shallow-file")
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
        if command in BUILTIN + UNSENT + SERVED:
            break
        found = git("config", "--get", f"alias.{command}", globals_=globals_, check=False)
        value = found.stdout.decode(errors="replace").strip()
        if not value or value.startswith("!"):
            break
        inner, command, more = split(shlex.split(value))
        globals_, rest = globals_ + inner, more + rest
    return globals_, command, rest


def asks_no_verify(rest):
    options = rest[:rest.index("--")] if "--" in rest else rest
    return any(option.startswith("--no-veri") and "--no-verify".startswith(option) for option in options)


def plan(argv):
    """The arguments to hand to the real git."""
    globals_, command, rest = split(argv)
    if command is None or "--help" in globals_ or rest[:1] in (["-h"], ["--help"]):
        return argv
    globals_, command, rest = expand(globals_, command, rest)
    if command == "push":
        if not os.access(HOOKS / "pre-push", os.X_OK) or not os.access(EXEC / "git", os.X_OK):
            raise CannotCheck("a part of it is missing, so install it again")
        if asks_no_verify(rest):
            os.environ[NO_VERIFY] = "1"  # skips the project's hook as asked, never the guard
        else:
            os.environ.pop(NO_VERIFY, None)
        end = rest.index("--") if "--" in rest else len(rest)
        # Last of the -c options, so it wins over the project's settings and the caller's.
        return [*globals_, "-c", f"core.hooksPath={HOOKS}", command, *rest[:end], "--verify", *rest[end:]]
    if command in UNSENT:
        refuse_unsent(command, rest)
    if command not in BUILTIN + UNSENT and re.fullmatch(r"[A-Za-z][\w.-]*", command):
        # git would run a mistyped "psuh" inside itself, past the stand-in.
        return [*globals_, "-c", "help.autocorrect=never", command, *rest]
    return [*globals_, command, *rest]


def refuse_unsent(command, rest):
    """send-pack and http-push send without running a hook, so there is nothing to check them with."""
    targets = [each for each in rest if not each.startswith("-")]
    if "--stateless-rpc" in rest or targets and destination(targets[0])[0] == "other":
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
    if split(argv)[1] in SERVED:
        os.execv(real, ["git", *argv])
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
    if guarded_exec():
        os.environ["GIT_EXEC_PATH"] = str(EXEC)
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
    """The branches and tags at an address. Not its pull request refs, of which there can be very many."""
    listed = git("ls-remote", "--heads", "--tags", "--", url, check=False)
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
        git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", "--stdin", "--", url,
            data="".join(f"{name}\n" for name in names).encode(), check=False)
    return present(wanted)


def public_elsewhere(destination_url):
    """Commits another public remote holds, such as a fork's upstream: they are public already.

    What is read is the address a remote fetches from, which need not be the one it pushes to, so it is
    that address GitHub has to call public.
    """
    found = set()
    for name in text_of(git("remote", check=False).stdout).split():
        address = text_of(git("remote", "get-url", "--", name, check=False).stdout)
        kind, repository = destination(address) if address else (None, None)
        if kind == "github" and address != destination_url and visibility(repository) == "public":
            found |= already_there(address, destination_refs(address), [])
    return found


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


def decoded(raw):
    """A commit or tag in the encoding it says it has."""
    named = re.search(rb"^encoding (\S+)$", raw.partition(b"\n\n")[0], re.M)
    try:
        return raw.decode(named.group(1).decode() if named else "utf-8", errors="replace")
    except LookupError:
        return raw.decode("utf-8", errors="replace")


def blobs_of(commits):
    rows = b"".join(git("ls-tree", "-r", "-z", commit) for commit in commits).split(b"\x00")
    return {row.split()[2].decode() for row in rows if row}


def new_commits(commits, there):
    if not commits:
        return []
    wanted = "".join(f"{c}\n" for c in commits) + "".join(f"^{c}\n" for c in sorted(there))
    return git("rev-list", "--ignore-missing", "--stdin", data=wanted.encode()).decode().split()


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
        head, _, message = decoded(raw).partition("\n\n")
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
        held = None
        for path in set(changes[0]).intersection(*changes):
            olds = [change[path][0] for change in changes]
            _, mode, new = changes[0][path]
            if all(is_nothing(old) for old in olds):
                self.outgoing.say(f"file name {path}", path)
            if mode == "160000" or (new, *olds) in self.blobs:
                continue
            if parents and all(is_nothing(old) for old in olds):
                held = blobs_of(parents) if held is None else held
                if new in held:
                    continue  # renamed or copied: the text is in the parent already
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
            head, _, message = decoded(content).partition("\n\n")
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

    def collect(self, url, updates, widely):
        """`widely` also downloads what the destination and other public remotes hold and this
        repository does not, so that less counts as new. It is done only to clear a finding, as it
        can be most of a large project's history."""
        refs = destination_refs(url)
        commits = []
        for _, local, remote_ref, _ in updates:
            if remote_ref not in refs:
                self.name(remote_ref)
            commit = self.tip(local)
            if commit:
                commits.append(commit)
        olds = [old for *_, old in updates if not is_nothing(old)]
        there = present({*refs.values(), *olds})
        listed = new_commits(commits, there)
        if listed and (widely or len(listed) > MANY):
            there = already_there(url, refs, olds) | public_elsewhere(url)
            listed = new_commits(commits, there)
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
        for widely in (False, True):
            outgoing = Push().collect(url, updates, widely)
            report, allowable = scan.check(outgoing, repository)
            if not report:
                break
        for note in scan.notes(outgoing):
            print(note, file=sys.stderr)
        if not report:
            return 0
        who = repository or "the destination"
        reason = f"{who} is public" if found else f"GitHub did not say that {who} is private"
        print(scan.refusal("push", reason, report, allowable), file=sys.stderr)
    except CannotCheck as problem:
        print(f"trellis guard refused this push: {problem}", file=sys.stderr)
    except Exception as problem:
        print(f"trellis guard refused this push: it could not read what is going out "
              f"({type(problem).__name__})", file=sys.stderr)
    return 1


def restore_environment():
    """Take our hooks setting back out, so the project's hook sees its own."""
    ours = re.compile(rf"\s*'core\.hookspath'(='|=)?'?{re.escape(str(HOOKS))}'", re.I)
    if "GIT_CONFIG_PARAMETERS" in os.environ:
        os.environ["GIT_CONFIG_PARAMETERS"] = ours.sub("", os.environ["GIT_CONFIG_PARAMETERS"]).strip()


def hook(name, args):
    data = sys.stdin.buffer.read()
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
