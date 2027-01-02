"""gh: a write to a public place has every word it would send checked before gh runs.

Reads are passed straight on. Anything not known to be a read counts as a write. Rather than knowing
every flag of every command, the guard reads more than gh would send: every argument, and every file or
standard input that any argument could name. A file it is sure of is copied first, and gh is given the
copy, so what is checked is what is sent.
"""

import base64
import binascii
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

from . import scan
from .system import (PROOF, CannotCheck, destination, git, is_closed, real_program, remote_repositories,
                     text_of, visibility)

# Commands that publish nothing: they stay on this machine, or send what only the owner can read.
LOCAL = ("auth", "config", "alias", "completion", "help", "version", "status", "search", "browse",
         "secret", "variable", "ssh-key", "gpg-key", "codespace", "project", "org", "attestation",
         "ruleset", "cache", "preview", "extension")
KNOWN = LOCAL + ("api", "gist", "pr", "issue", "repo", "release", "label", "run", "workflow")
READS = ("list", "ls", "view", "status", "diff", "checks", "checkout", "clone", "download", "watch", "get",
         "verify", "verify-asset", "set-default", "check", "search")
ADDRESS_FLAGS = ("-R", "--repo", "--hostname")
PROMPTS_OFF = ("trellis guard: prompts and editors are off for a public repository, as what is typed there "
               "could not be checked. Give the text in a flag or a file.")

# gh api's own flags, all of them: one it does not know is refused, as it could not tell what is sent.
API_SWITCHES = ("-i", "--include", "--paginate", "--silent", "--verbose", "--slurp",
                "--allow-escape-sequences")
API_VALUED = {"-X": "method", "--method": "method", "-f": "raw", "--raw-field": "raw", "-F": "typed",
              "--field": "typed", "--input": "input", "-H": None, "--header": None, "-q": None, "--jq": None,
              "-t": None, "--template": None, "--hostname": "host", "-p": None, "--preview": None,
              "--cache": None}

# The GraphQL changes that only touch a board, which is private. Turning a draft into an issue is not one.
BOARD_CHANGES = {f"{verb}ProjectV2{what}" for verb, what in (
    ("create", ""), ("update", ""), ("delete", ""), ("copy", ""), ("create", "Field"), ("update", "Field"),
    ("delete", "Field"), ("create", "View"), ("create", "StatusUpdate"), ("update", "StatusUpdate"),
    ("delete", "StatusUpdate"), ("delete", "Item"), ("archive", "Item"), ("unarchive", "Item"),
    ("update", "ItemFieldValue"), ("clear", "ItemFieldValue"), ("update", "ItemPosition"),
    ("update", "DraftIssue"))} | {"addProjectV2ItemById", "addProjectV2DraftIssue",
                                  "linkProjectV2ToRepository", "unlinkProjectV2FromRepository",
                                  "linkProjectV2ToTeam", "unlinkProjectV2FromTeam"}


def words_of(args):
    """The command words, and where they are."""
    words, at = [], 0
    while at < len(args) and len(words) < 2:
        if args[at] in ADDRESS_FLAGS:
            at += 1
        elif not args[at].startswith("-"):
            words.append((at, args[at]))
        at += 1
    return words


def unquoted(value):
    """gh lists an alias that holds quotes inside quotes of its own, as YAML does."""
    if len(value) > 1 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    if len(value) > 1 and value[0] == value[-1] == '"':
        try:
            return json.loads(value)
        except ValueError:
            return value[1:-1]
    return value


def expand_alias(gh, args):
    """A short name of the maintainer's own, as the command it stands for."""
    words = words_of(args)
    if not words or words[0][1] in KNOWN:
        return args
    listed = subprocess.run([gh, "alias", "list"], capture_output=True, text=True)
    for line in listed.stdout.splitlines():
        name, colon, value = line.partition(":")
        value = unquoted(value.strip())
        if colon and name == words[0][1] and not value.startswith("!"):
            rest = args[words[0][0] + 1:]
            expanded, used = [], set()
            for part in shlex.split(value):
                for number in map(int, re.findall(r"\$(\d+)", part)):
                    if 0 < number <= len(rest):
                        part, used = part.replace(f"${number}", rest[number - 1]), used | {number}
                expanded.append(part)
            kept = [each for number, each in enumerate(rest, 1) if number not in used]
            return args[:words[0][0]] + expanded + kept
    return args


def is_read(words):
    """A command that publishes nothing. `label clone` is the one clone that writes."""
    group, verb = words[0][1], words[1][1] if len(words) > 1 else None
    return verb in READS and (group, verb) != ("label", "clone")


def option(args, at, names):
    """(value, how many arguments it took) when args[at] is one of these options, else (None, 0)."""
    argument = args[at]
    for name in names:
        if argument == name:
            return (args[at + 1], 2) if at + 1 < len(args) else ("", 1)
        if name.startswith("--") and argument.startswith(name + "="):
            return argument[len(name) + 1:], 1
        if not name.startswith("--") and argument.startswith(name) and len(argument) > len(name):
            return argument[len(name):].removeprefix("="), 1
    return None, 0


def values_of(args, *names):
    found = []
    for at in range(len(args)):
        value, took = option(args, at, names)
        if took:
            found.append(value)
    return found


def value_of(args, *names):
    found = values_of(args, *names)
    return found[-1] if found else None


def has_flag(args, *names):
    return any(each == name or each.startswith(name + "=") for each in args for name in names)


def has_letter(args, letter):
    """A one-letter flag, also when it is bunched with others, as in -df."""
    return any(re.match(rf"-[A-Za-z]*{letter}", each) for each in args)


def repositories_named(args):
    """Every -R or --repo value, also where the R is bunched with other letters."""
    found = values_of(args, "--repo")
    for at, argument in enumerate(args):
        bunched = re.match(r"-[a-zA-Z]*?R(.*)", argument)
        if bunched:
            found.append(bunched.group(1).removeprefix("=") or (args[at + 1] if at + 1 < len(args) else ""))
    return [each for each in found if each]


class Call:
    """One gh command that writes: what it says, and the arguments gh is then given."""

    def __init__(self, args, folder):
        self.args = list(args)
        self.folder = folder
        self.outgoing = scan.Outgoing()
        self.input = None
        self.copies = 0
        self.seen = set()

    def standard_input(self):
        if self.input is None:
            if sys.stdin.isatty():
                raise CannotCheck("it cannot read what you type, so give the text in a flag or a file")
            self.input = sys.stdin.buffer.read()
        return self.input

    def read(self, path):
        """(content, what to hand to gh) for a file or "-"."""
        if path == "-":
            return self.standard_input(), "-"
        try:
            content = Path(path).read_bytes()
        except OSError:
            raise CannotCheck("it cannot read a file that is going out") from None
        self.copies += 1
        copy = self.folder / str(self.copies) / (Path(path).name or "file")
        copy.parent.mkdir()
        copy.write_bytes(content)
        return content, str(copy)

    def say_file(self, path, content):
        if (path, content) in self.seen:
            return
        self.seen.add((path, content))
        name = "standard input" if path == "-" else Path(path).name
        self.outgoing.file(name, content, f"file {name}")

    def text_file(self, path):
        content, handed = self.read(path)
        self.say_file(path, content)
        return handed

    def upload(self, path):
        """A file that is published under its own name."""
        if path != "-":
            self.outgoing.say(f"file name {Path(path).name}", Path(path).name)
        return self.text_file(path)


# where it goes


def repository_in(text):
    """(kind, owner/name) from "[HOST/]OWNER/NAME" or a URL."""
    if "://" in text or text.startswith("git@"):
        return destination(text)
    parts = text.strip("/").split("/")
    if len(parts) == 3:
        return ("github", "/".join(parts[1:])) if parts[0] == "github.com" else ("other", None)
    if len(parts) != 2:
        return "unknown", None
    if os.environ.get("GH_HOST", "github.com") != "github.com":
        return "other", None
    return "github", text.strip("/")


def web_address(text):
    return re.fullmatch(r"https?://github\.com/[\w.-]+/[\w.-]+(/\S*)?", text)


def remotes_or_unknown():
    """The folder's GitHub remotes. One whose remotes are all elsewhere has gh write elsewhere too."""
    found = [("github", each) for values in remote_repositories().values() for each in values]
    if found:
        return found
    listed = text_of(git("remote", "-v", check=False).stdout).splitlines()
    kinds = {destination(line.partition("\t")[2].rsplit(" ", 1)[0])[0] for line in listed}
    return [("other", None)] if kinds == {"other"} else [("unknown", None)]


def targets(args, words):
    """The repositories a command may write to. Any one of them being public has it checked."""
    at, group = words[-1][0], words[0][1]
    if len(words) > 1 and at + 1 < len(args) and web_address(args[at + 1]):
        return [repository_in(args[at + 1])]
    chosen = repositories_named(args) or [each for each in [os.environ.get("GH_REPO")] if each]
    if group == "repo" and not chosen:
        chosen = [each for each in args[at + 1:] if re.fullmatch(r"[\w.-]+/[\w.-]+", each)][:1]
    base = [repository_in(each) for each in chosen] if chosen else remotes_or_unknown()
    return base + [repository_in(each) for each in args if web_address(each)]


def judge(found):
    """(has to be checked, the repository whose allowed terms count, how to say why)."""
    open_ones, unsaid = [], []
    for kind, repository in found:
        if kind == "other":
            continue
        seen = visibility(repository) if kind == "github" else None
        if not is_closed(seen):
            (open_ones if seen else unsaid).append(repository)
    if open_ones:
        return True, open_ones[0], f"{open_ones[0]} is public"
    if unsaid:
        if not unsaid[0]:
            return True, None, ("it cannot tell which repository this writes to. Use a command or address "
                                "that names it, such as gh api repos/OWNER/NAME/...")
        return True, unsaid[0], f"GitHub did not say that {unsaid[0]} is private"
    return False, None, ""


def make_public_refusal():
    return ("trellis guard refused this gh command: it has not read the history, so it will not make a "
            "repository public. Do that on github.com.")


# gh api


def api_arguments(args, start):
    """(endpoint, [(kind, value, argument number, what comes before the value)]) of `gh api ...`."""
    endpoint, found, at = None, [], start
    while at < len(args):
        token = args[at]
        if token.startswith("--") and token != "--":
            name, equals, value = token.partition("=")
            if name in API_SWITCHES:
                pass
            elif name in API_VALUED:
                if not equals:
                    at += 1
                    value = args[at] if at < len(args) else ""
                found.append((API_VALUED[name], value, at, name + equals if equals else ""))
            else:
                raise CannotCheck(f"it does not know the gh api flag {name}")
        elif token.startswith("-") and len(token) > 1 and token != "--":
            for letter in range(1, len(token)):
                name = "-" + token[letter]
                if name in API_SWITCHES:
                    continue
                if name not in API_VALUED:
                    raise CannotCheck(f"it does not know the gh api flag {name}")
                value = token[letter + 1:]
                if value:
                    value = value.removeprefix("=")
                    found.append((API_VALUED[name], value, at, token[:len(token) - len(value)]))
                else:
                    at += 1
                    found.append((API_VALUED[name], args[at] if at < len(args) else "", at, ""))
                break
        elif token != "--" and endpoint is None:
            endpoint = token
        at += 1
    return endpoint or "", found


def api_request(call):
    """(method, endpoint, fields, JSON body, host) of a gh api call, with its files read."""
    endpoint, flags = api_arguments(call.args, words_of(call.args)[0][0] + 1)
    method, fields, body, host, sends = None, [], None, None, False
    for kind, value, at, before in flags:
        if kind == "method":
            method = value.upper()
        elif kind == "host":
            host = value
        elif kind in ("raw", "typed"):
            sends = True
            key, equals, text = value.partition("=")
            if kind == "typed" and equals and text.startswith("@"):
                content, handed = call.read(text[1:])
                call.say_file(text[1:], content)
                text = content.decode("utf-8", errors="replace")
                call.args[at] = f"{before}{key}=@{handed}"
            fields.append((key, text))
        elif kind == "input":
            sends = True
            content, handed = call.read(value)
            call.args[at] = before + handed
            call.say_file(value, content)
            try:
                body = json.loads(content)
            except ValueError:
                body = None
    return method or ("POST" if sends else "GET"), endpoint, fields, body, host


def top_level_fields(query):
    """The names of what a GraphQL mutation does."""
    names, depth, brackets = [], 0, 0
    for match in re.finditer(r"[{}()]|[A-Za-z_]\w*", query):
        token = match.group(0)
        if token in "{}":
            depth += 1 if token == "{" else -1
        elif token in "()":
            brackets += 1 if token == "(" else -1
        elif depth == 1 and not brackets and not query[match.end():].lstrip().startswith(":"):
            names.append(token)  # not an alias, which has a colon after it
    return names


def graphql_only_reads_or_boards(query):
    bare = re.sub(r'"""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|#[^\n]*', '""', query)
    if not re.search(r"\bmutation\b", bare):
        return True
    for operation in re.split(r"\b(?=mutation\b)", bare)[1:]:
        head = operation.split("{")[0]
        start = operation.find("{", operation.find(")") + 1 if "(" in head else 0)
        names = top_level_fields(operation[start:])
        if not names or not set(names) <= BOARD_CHANGES:
            return False
    return True


def strings_in(value, key=""):
    """Every text in a JSON body, with the key it sits under."""
    if isinstance(value, dict):
        for name, each in value.items():
            yield name, name
            yield from strings_in(each, name)
    elif isinstance(value, list):
        for each in value:
            yield from strings_in(each, key)
    elif isinstance(value, str):
        yield key, value


def say_encoded(call, pairs, path):
    """A file sent through the API arrives as base64: read what is inside."""
    for key, text in pairs:
        if key.split("[")[0] not in ("content", "contents"):
            continue
        try:
            content = base64.b64decode(re.sub(r"\s", "", text), validate=True)
        except (binascii.Error, ValueError):
            continue
        name = Path(path).name or "uploaded content"
        call.outgoing.file(name, content, f"file {name}")


def check_api(call):
    """None to let it run unchecked, else the repositories it writes to."""
    method, endpoint, fields, body, host = api_request(call)
    address = re.sub(r"^https?://api\.github\.com", "", endpoint).strip("/")
    path, _, query = address.partition("?")
    host = host or os.environ.get("GH_HOST", "github.com")
    if host != "github.com" and not endpoint.startswith("https://api.github.com"):
        return None
    if method in ("GET", "HEAD"):
        return None
    flat = dict(fields)
    if isinstance(body, dict):
        flat |= {key: value for key, value in body.items() if not isinstance(value, (dict, list))}
    asked = str(flat.get("query", ""))
    if path == "graphql":
        if graphql_only_reads_or_boards(asked):
            return None
        if "cloneTemplateRepository" in asked:
            raise CannotCheck(make_public_refusal())
        if "convertProjectV2DraftIssueItemToIssue" in asked:
            raise CannotCheck("it cannot read the draft this would publish, so convert it on github.com")
    parts = path.split("/")
    of_repository = parts[0] == "repos" and len(parts) >= 3
    public_asked = (str(flat.get("visibility", "")).lower() == "public"
                    or str(flat.get("private", "")).lower() == "false")
    if public_asked and of_repository and (len(parts) == 3 and method == "PATCH" or parts[3:] == ["generate"]):
        raise CannotCheck(make_public_refusal())
    for key, text in fields:
        call.outgoing.say(f"field {key}", text, numbered="\n" in text)
    decoded = list(strings_in(body)) if body is not None else []
    for key, text in decoded:
        call.outgoing.say(f"request body, {key}", text, numbered="\n" in text)
    if "contents" in parts or "createCommitOnBranch" in asked or str(flat.get("encoding", "")) == "base64":
        say_encoded(call, fields + decoded, path)
    call.outgoing.say("address", "/".join(parts[3:] if of_repository else parts) + " " + query)
    if of_repository:
        owner, name = parts[1], parts[2]
        if owner in ("{owner}", ":owner") or name in ("{repo}", ":repo"):
            chosen = os.environ.get("GH_REPO")
            return [repository_in(chosen)] if chosen else remotes_or_unknown()
        return [("github", f"{owner}/{name}")]
    return [("unknown", None)]


# every other command


def named_in(argument):
    """What an argument could name as a file: itself, or what a flag, @ or # in it points at."""
    if argument.startswith("--"):
        values = [argument.split("=", 1)[1]] if "=" in argument else []
    elif argument.startswith("-") and len(argument) > 1:
        # -Fbody.md, -cF=body.md: the letters before the value are not known, so try each start.
        values = [argument[at:].removeprefix("=") for at in range(2, min(len(argument), 8))]
    else:
        values = [argument]
    for value in values:
        for each in (value, value.partition("@")[2], value.partition("#")[0], value.partition("=@")[2]):
            if each:
                yield each


def reads_stdin(argument):
    return argument == "-" or argument.endswith(("=-", "@-")) or \
        bool(re.fullmatch(r"-[a-zA-Z]+-", argument))


def only_names(argument, name):
    """Whether the argument is nothing but a file's name, with the flag or key that takes it."""
    if not argument.endswith(name):
        return False
    before = argument[:len(argument) - len(name)]
    return bool(re.fullmatch(r"|-[A-Za-z]{1,6}=?|--[\w-]+=|(?:-[A-Za-z]{1,6}|--[\w-]+=)?(?:[\w.\[\]-]+=)?@", before))


def say_argument(call, argument, label, unknown):
    """One argument whose use is not known: its words, and any file it could name."""
    if reads_stdin(argument):
        call.text_file("-")
        return
    for name in named_in(argument):
        try:
            found = Path(name)
            if found.is_file():
                content = found.read_bytes()
                # A value that only happens to be a program's name is not sent: refuse only what
                # plainly is a file that is read.
                plainly = unknown or argument.startswith("-") or "@" in argument
                if as_sent := scan.as_text(content) is not None or plainly:
                    call.say_file(name, content)
                if as_sent:
                    if only_names(argument, name):
                        return
                    break
            elif found.exists() and not found.is_dir():
                raise CannotCheck("it cannot read a pipe or a device named by that flag, so use a file")
        except OSError:
            continue
    if argument.startswith("--"):
        if "=" in argument:
            call.outgoing.say(label, argument.split("=", 1)[1])
        return
    call.outgoing.say(label, argument, numbered="\n" in argument)
    if argument.startswith("-"):
        for at in range(2, min(len(argument), 6)):  # -tTITLE, -dtTITLE
            call.outgoing.say(label, argument[at:].removeprefix("="))


def say_commits(call, words):
    """gh writes a pull request or release from git's messages, which no argument holds."""
    group, verb = words[0][1], words[1][1]
    args = call.args
    if group == "pr" and verb in ("create", "new") and \
            (has_flag(args, "--fill", "--fill-first", "--fill-verbose") or has_letter(args, "f")):
        head = (value_of(args, "-H", "--head") or "HEAD").rpartition(":")[2]
        base = value_of(args, "-B", "--base")
        looked = [f"refs/remotes/*/{each}" for each in ([base] if base else ["HEAD", "main", "master"])]
        bases = text_of(git("for-each-ref", "--format=%(refname)", *looked, check=False).stdout).split()
        listed = git("log", "--format=%B", head, "--not", *(bases or ["--remotes"]), "--", check=False)
        if listed.returncode:
            raise CannotCheck("it cannot read the commits --fill would send, so give --title and --body")
        call.outgoing.say("commit messages --fill sends", text_of(listed.stdout), numbered=True)
    if group == "release" and has_flag(args, "--notes-from-tag"):
        at = words[1][0] + 1
        tag = args[at] if at < len(args) and not args[at].startswith("-") else ""
        said = text_of(git("tag", "-l", "--format=%(contents)", tag, check=False).stdout) if tag else ""
        if not said:
            raise CannotCheck("it cannot read the tag's notes, so give --notes")
        call.outgoing.say("tag's notes", said, numbered=True)


def collect(call, words):
    """Read every argument and file of a write into `call.outgoing`."""
    group, verb = words[0][1], words[1][1] if len(words) > 1 else None
    args = call.args
    file_flags, upload_flags = (), ()
    if group in ("pr", "issue"):
        file_flags = ("-F", "--body-file", "--recover")
        upload_flags = ("--attach",)
        if group == "pr" and verb in ("create", "new"):
            file_flags += ("-T", "--template")
    elif group == "release" and verb in ("create", "edit", "new"):
        file_flags = ("-F", "--notes-file")
    elif group == "gist" and verb == "edit":
        upload_flags = ("-a", "--add")
    if group == "workflow" and has_flag(args, "--json"):
        call.text_file("-")
    if len(words) > 1:
        say_commits(call, words)
    skip = {at for at, _ in words}
    takes_files = group == "gist" and verb in ("create", "new", "edit") or \
        group == "release" and verb in ("create", "upload", "new")
    positionals = []
    label, at = "argument", 0
    while at < len(args):
        if at in skip:
            at += 1
            continue
        _, took = option(args, at, ADDRESS_FLAGS)
        if took:
            at += took
            continue
        for flags, is_upload in ((file_flags, False), (upload_flags, True)):
            value, took = option(args, at, flags)
            if took:
                path, mark, alt = value.partition("#") if is_upload else (value, "", "")
                call.outgoing.say("attached file's text", alt)
                handed = call.upload(path) + mark + alt if is_upload else call.text_file(path)
                last = at + took - 1
                args[last] = handed if took == 2 else args[last][:len(args[last]) - len(value)] + handed
                break
        else:
            argument = args[at]
            if takes_files and not argument.startswith("-") and args[at - 1] not in GIST_AND_RELEASE_VALUES:
                positionals.append(at)
            else:
                say_argument(call, argument, label, group not in KNOWN)
                label = argument.split("=")[0] if argument.startswith("-") and len(argument) > 1 else "argument"
            took = 1
        at += took
    publish(call, group, verb, positionals)


GIST_AND_RELEASE_VALUES = ("-d", "--desc", "-f", "--filename", "-r", "--remove", "-n", "--notes", "-t",
                           "--title", "--target", "--discussion-category", "--notes-start-tag", "--tag")


def publish(call, group, verb, positionals):
    """The files a gist or a release takes as plain arguments."""
    args = call.args
    if group == "release" and verb in ("create", "upload", "new") and positionals:
        call.outgoing.say("tag name", args[positionals[0]])
        for at in positionals[1:]:
            path, mark, title = args[at].partition("#")
            call.outgoing.say("asset label", title)
            args[at] = call.upload(path) + mark + title
    elif group == "gist" and verb in ("create", "new"):
        if not positionals:
            call.text_file("-")
        for at in positionals:
            args[at] = call.upload(args[at])
    elif group == "gist" and verb == "edit":
        for at in positionals[1:]:
            if Path(args[at]).is_file() or args[at] == "-":
                args[at] = call.upload(args[at])
            else:
                call.outgoing.say("argument", args[at])


def classify(call):
    """None when nothing is published, else the repositories it writes to."""
    args = call.args
    words = words_of(args)
    if not words or has_flag(args, "--help") or words[0][1] in LOCAL:
        return None
    group, verb = words[0][1], words[1][1] if len(words) > 1 else None
    if group == "api":
        return check_api(call)
    if verb is None and group in KNOWN or is_read(words):
        return None
    if group == "repo":
        visible = (value_of(args, "--visibility") or "").lower()
        if verb == "edit" and visible == "public":
            raise CannotCheck(make_public_refusal())
        if verb in ("create", "new"):
            if not has_flag(args, "--public"):
                return None  # private and internal repositories publish nothing
            if has_flag(args, "--source", "--push", "--template") or value_of(args, "-s", "-p"):
                raise CannotCheck(make_public_refusal())
        if verb == "sync":
            named, at = [], words[1][0] + 1
            while at < len(args):
                took = option(args, at, ("-s", "--source", "-b", "--branch"))[1]
                if not took and not args[at].startswith("-"):
                    named.append(args[at])
                at += took or 1
            if not named:
                return None  # brings the clone on this machine up to date, and publishes nothing
            if value_of(args, "-s", "--source") and judge([repository_in(named[0])])[0]:
                raise CannotCheck("it cannot read what a sync from another repository would publish")
            return [repository_in(named[0])]
    if group in ("pr", "issue") and verb in ("create", "comment", "new") and has_flag(args, "-w", "--web"):
        return None  # nothing is sent until the person submits it in their own browser
    if group == "gist" or (group == "repo" and verb in ("create", "new")):
        found = [("unknown", None)]
    else:
        found = targets(args, words)
    if (group, verb) == ("label", "clone") and judge(found)[0]:
        raise CannotCheck("it cannot read the labels a clone would publish")
    if group != "gist" and not judge(found)[0]:
        return None  # it stays private, so nothing is read: gh gets what was typed, however large
    collect(call, words)
    return found


def run_checked(gh, args):
    """Check a write, and run it. Returns the exit code."""
    with tempfile.TemporaryDirectory(prefix="trellis-gh-") as temporary:
        call = Call(args, Path(temporary))
        found = classify(call)
        environment, checked = dict(os.environ), False
        if found is not None:
            must, repository, reason = judge(found)
            words = words_of(call.args)
            if words and words[0][1] == "gist":
                must, repository, reason = True, None, "anyone with a gist's link can read it"
            if must:
                report, allowable = scan.check(call.outgoing, repository)
                for note in scan.notes(call.outgoing):
                    print(note, file=sys.stderr)
                if report:
                    print(scan.refusal("gh command", reason, report, allowable), file=sys.stderr)
                    return 1
                # Nothing may be typed or edited after the check: gh would send what nobody read.
                environment |= {"GH_PROMPT_DISABLED": "1", "GH_EDITOR": "false"}
                checked = True
        code = subprocess.run([gh, *call.args], input=call.input, env=environment).returncode
        if code and checked and sys.stdin.isatty():
            print(PROMPTS_OFF, file=sys.stderr)
        return code if code >= 0 else 128 - code  # ended by a signal, as a shell would report it


def main(argv):
    if argv == [PROOF]:
        print("trellis")
        return 0
    gh = real_program("gh")
    if not gh:
        print("trellis guard: gh is not installed", file=sys.stderr)
        return 127
    try:
        args = expand_alias(gh, argv)
        words = words_of(args)
        if not words or words[0][1] in LOCAL or words[0][1] != "api" and is_read(words):
            os.execv(gh, ["gh", *argv])
        return run_checked(gh, args)
    except CannotCheck as problem:
        said = str(problem)
        print(said if said.startswith("trellis") else f"trellis guard refused this gh command: {said}",
              file=sys.stderr)
    except KeyboardInterrupt:
        return 130
    except Exception as problem:
        print(f"trellis guard refused this gh command: it could not read what is going out "
              f"({type(problem).__name__})", file=sys.stderr)
    return 1
