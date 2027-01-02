"""gh: a write to a public place has every word it would send checked before gh runs.

Reads are passed straight on. Anything not known to be a read counts as a write. Each file or stdin text
is copied first, and gh is given the copy, so what is checked is what is sent.
"""

import base64
import binascii
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from . import scan
from .system import (PROOF, CannotCheck, destination, is_closed, main_repository, real_program,
                     remote_repositories, visibility)

# Commands that publish nothing: they stay on this machine, or send what only the owner can read.
LOCAL = ("auth", "config", "alias", "completion", "help", "version", "status", "search", "browse",
         "secret", "variable", "ssh-key", "gpg-key", "codespace", "project", "org", "attestation",
         "ruleset", "cache", "preview", "extension")
KNOWN = LOCAL + ("api", "gist", "pr", "issue", "repo", "release", "label", "run", "workflow")
READS = ("list", "ls", "view", "status", "diff", "checks", "checkout", "clone", "download", "watch", "get",
         "verify", "verify-asset", "set-default", "check", "search")
VALUED = ("-R", "--repo", "--hostname")
BODY_COMMANDS = ("pr", "issue")


def words_of(args):
    """The command words, and where they are."""
    words, at = [], 0
    while at < len(args) and len(words) < 2:
        if args[at] in VALUED:
            at += 1
        elif not args[at].startswith("-"):
            words.append((at, args[at]))
        at += 1
    return words


def expand_alias(gh, args):
    """A short name of the maintainer's own, as the command it stands for."""
    words = words_of(args)
    if not words or words[0][1] in KNOWN:
        return args
    listed = subprocess.run([gh, "alias", "list"], capture_output=True, text=True)
    for line in listed.stdout.splitlines():
        name, colon, value = line.partition(":")
        value = value.strip().strip("'\"")
        if colon and name == words[0][1] and not value.startswith("!"):
            rest = args[words[0][0] + 1:]
            expanded = []
            for part in value.split():
                part = part.strip("'\"")
                slot = re.fullmatch(r"\$(\d+)", part)
                if slot and 0 < int(slot.group(1)) <= len(rest):
                    expanded.append(rest[int(slot.group(1)) - 1])
                else:
                    expanded.append(part)
            used = {int(n) for n in re.findall(r"\$(\d+)", value)}
            kept = [each for number, each in enumerate(rest, 1) if number not in used]
            return args[:words[0][0]] + expanded + kept
    return args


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


def value_of(args, *names):
    found = None
    for at in range(len(args)):
        value, took = option(args, at, names)
        if took:
            found = value
    return found


def has_flag(args, *names):
    return any(each == name or each.startswith(name + "=") for each in args for name in names)


class Call:
    """One gh command that writes: what it says, and the arguments gh is then given."""

    def __init__(self, args, folder):
        self.args = list(args)
        self.folder = folder
        self.outgoing = scan.Outgoing()
        self.input = None
        self.copies = 0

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


def repository_in(text):
    """owner/name from "[HOST/]OWNER/NAME" or a URL: (kind, slug)."""
    if "://" in text or text.startswith("git@"):
        return destination(text)
    parts = text.strip("/").split("/")
    if len(parts) == 3:
        return ("github", "/".join(parts[1:])) if parts[0] == "github.com" else ("other", None)
    return ("github", text.strip("/")) if len(parts) == 2 else ("unknown", None)


def targets(args, command_words):
    """The repositories a command writes to, as (kind, slug)."""
    chosen = value_of(args, "-R", "--repo") or os.environ.get("GH_REPO")
    urls = [repository_in(each) for each in args if re.match(r"https?://[^/]+/[^/]+/[^/]+", each)]
    if command_words[:1] == ["repo"] and command_words[1:] != ["create"]:
        named = [each for each in args[2:] if re.fullmatch(r"[\w.-]+/[\w.-]+", each)]
        chosen = chosen or (named[0] if named else None)
    if chosen:
        return [repository_in(chosen), *urls]
    if urls:
        return urls
    remotes = remote_repositories()
    return [("github", each) for values in remotes.values() for each in values] or [("unknown", None)]


def judge(found):
    """(has to be checked, the repository whose allowed terms count, how to say why)."""
    if os.environ.get("GH_HOST", "github.com") != "github.com":
        return False, None, ""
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
        who = unsaid[0] or "the destination"
        return True, unsaid[0], f"GitHub did not say that {who} is private"
    return False, None, ""


def make_public_refusal():
    return ("trellis guard refused this gh command: it has not read the history, so it will not make a "
            "repository public. Do that on github.com.")


# gh api


def api_request(call):
    """(method, endpoint, fields, JSON body) of a gh api call, with its files read."""
    args = call.args
    method, endpoint, fields, body = None, None, [], None
    at = args.index("api") + 1
    while at < len(args):
        value, took = option(args, at, ("-X", "--method"))
        if took:
            method, at = value.upper(), at + took
            continue
        value, took = option(args, at, ("-f", "--raw-field", "-F", "--field"))
        if took:
            typed = args[at].startswith(("-F", "--field"))
            key, equals, text = value.partition("=")
            if typed and equals and text.startswith("@"):
                content, handed = call.read(text[1:])
                call.say_file(text[1:], content)
                text = content.decode("utf-8", errors="replace")
                if handed != "-":
                    prefix = args[at][:args[at].index(value)] if value in args[at] else ""
                    args[at + took - 1] = f"{prefix}{key}=@{handed}"
            fields.append((key, text))
            at += took
            continue
        value, took = option(args, at, ("--input",))
        if took:
            content, handed = call.read(value)
            args[at + took - 1] = handed if took == 2 else f"--input={handed}"
            call.say_file(value, content)
            try:
                body = json.loads(content)
            except ValueError:
                body = None
            fields.append(("", ""))
            at += took
            continue
        value, took = option(args, at, ("-H", "--header", "-q", "--jq", "-t", "--template", "--hostname",
                                        "-p", "--preview", "--cache"))
        if took:
            at += took
            continue
        if not args[at].startswith("-") and endpoint is None:
            endpoint = args[at]
        at += 1
    method = method or ("POST" if fields else "GET")
    return method, endpoint or "", [each for each in fields if each != ("", "")], body


def top_level_fields(query):
    """The names of what a GraphQL mutation does."""
    names, depth, brackets = [], 0, 0
    for match in re.finditer(r"[{}()]|[A-Za-z_]\w*(?=\s*:)|[A-Za-z_]\w*", query):
        token = match.group(0)
        if token in "{}":
            depth += 1 if token == "{" else -1
        elif token in "()":
            brackets += 1 if token == "(" else -1
        elif depth == 1 and not brackets and not query[match.end():].lstrip().startswith(":"):
            names.append(token)
    return names


def graphql_only_reads_or_boards(query):
    bare = re.sub(r'"""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|#[^\n]*', '""', query)
    if not re.search(r"\bmutation\b", bare):
        return True
    for operation in re.split(r"\b(?=mutation\b)", bare)[1:]:
        start = operation.find("{", operation.find(")") + 1 if "(" in operation.split("{")[0] else 0)
        names = top_level_fields(operation[start:])
        if not names or not all("ProjectV2" in name for name in names):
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
    method, endpoint, fields, body = api_request(call)
    endpoint = re.sub(r"^https?://api\.github\.com", "", endpoint).strip("/")
    path, _, query = endpoint.partition("?")
    if value_of(call.args, "--hostname") not in (None, "github.com") or method in ("GET", "HEAD"):
        return None
    flat = dict(fields)
    if isinstance(body, dict):
        flat |= {key: value for key, value in body.items() if not isinstance(value, (dict, list))}
    if path == "graphql":
        if graphql_only_reads_or_boards(str(flat.get("query", ""))):
            return None
        if "cloneTemplateRepository" in str(flat.get("query", "")):
            raise CannotCheck(make_public_refusal())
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
    if "contents" in parts or "createCommitOnBranch" in str(flat.get("query", "")) \
            or str(flat.get("encoding", "")) == "base64":
        say_encoded(call, fields + decoded, path)
    call.outgoing.say("address", "/".join(parts[3:] if of_repository else parts) + " " + query)
    if of_repository:
        owner, name = parts[1], parts[2]
        if owner in ("{owner}", ":owner") or name in ("{repo}", ":repo"):
            chosen = os.environ.get("GH_REPO")
            mine = main_repository(remote_repositories())
            return [repository_in(chosen) if chosen else ("github", mine) if mine else ("unknown", None)]
        return [("github", f"{owner}/{name}")]
    return [("unknown", None)]


# every other command


def collect(call, words):
    """Read every argument and file of a write into `call.outgoing`."""
    group, verb = words[0][1], words[1][1] if len(words) > 1 else None
    args = call.args
    file_options, upload_options = (), ()
    if group in BODY_COMMANDS:
        file_options = ("-F", "--body-file", "--recover")
        upload_options = ("--attach",)
        if group == "pr" and verb in ("create", "new"):
            file_options += ("-T", "--template")
    elif group == "release" and verb in ("create", "edit", "new"):
        file_options = ("-F", "--notes-file")
    elif group == "gist" and verb == "edit":
        upload_options = ("-a", "--add")
    elif group == "workflow":
        if has_flag(args, "--json"):
            call.text_file("-")
    skip = {at for at, _ in words}
    uploads = group == "gist" and verb in ("create", "new") or \
        group == "release" and verb in ("create", "upload", "new") or group == "gist" and verb == "edit"
    positionals = []
    label, at = "argument", 0
    while at < len(args):
        if at in skip:
            at += 1
            continue
        value, took = option(args, at, ("-R", "--repo", "--hostname"))
        if took:
            at += took
            continue
        value, took = option(args, at, file_options)
        if took:
            handed = call.text_file(value)
            args[at + took - 1] = handed if took == 2 else f"{args[at].split('=')[0]}={handed}" \
                if args[at].startswith("--") else args[at][:2] + handed
            at += took
            continue
        value, took = option(args, at, upload_options)
        if took:
            path, mark, alt = value.partition("#")
            call.outgoing.say("attached file's text", alt)
            handed = call.upload(path) + mark + alt
            args[at + took - 1] = handed if took == 2 else f"{args[at].split('=')[0]}={handed}"
            at += took
            continue
        argument = args[at]
        if argument.startswith("-") and len(argument) > 1:
            label = argument.split("=")[0]
            if argument.startswith("--") and "=" in argument:
                call.outgoing.say(label, argument.split("=", 1)[1])
            elif not argument.startswith("--") and len(argument) > 2:
                call.outgoing.say(argument[:2], argument[2:].removeprefix("="))  # -tTITLE
        elif uploads and not at_value(args, at):
            positionals.append(at)
        else:
            call.outgoing.say(label, argument, numbered="\n" in argument)
            label = "argument"
        at += 1
    publish(call, group, verb, positionals)


GIST_AND_RELEASE_VALUES = ("-d", "--desc", "-f", "--filename", "-r", "--remove", "-n", "--notes", "-t", "--title",
                           "--target", "--discussion-category", "--notes-start-tag", "--tag")


def at_value(args, at):
    """Whether args[at] is the value of the option before it."""
    return at > 0 and args[at - 1] in GIST_AND_RELEASE_VALUES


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
    """None when nothing is published, else (targets, whether gists: always checked)."""
    args = call.args
    words = words_of(args)
    if not words or has_flag(args, "--help") or words[0][1] in LOCAL:
        return None
    group, verb = words[0][1], words[1][1] if len(words) > 1 else None
    if group == "api":
        found = check_api(call)
        return None if found is None else found
    if verb is None and group in KNOWN or verb in READS:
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
        if verb == "sync" and value_of(args, "-s", "--source"):
            raise CannotCheck("it cannot read what a sync from another repository would publish")
    if group == "label" and verb == "clone":
        raise CannotCheck("it cannot read the labels a clone would publish")
    if has_flag(args, "-w", "--web") and verb in ("create", "comment", "new"):
        return None  # nothing is sent until the person submits it in their own browser
    if group == "gist" or (group == "repo" and verb in ("create", "new")):
        found = [("unknown", None)]
    else:
        found = targets(args, [group, verb])
    collect(call, words)
    return found


def run_checked(gh, args):
    """Check a write, and run it. Returns the exit code."""
    with tempfile.TemporaryDirectory(prefix="trellis-gh-") as temporary:
        call = Call(args, Path(temporary))
        found = classify(call)
        environment = dict(os.environ)
        if found is not None:
            must, repository, reason = judge(found)
            words = words_of(call.args)
            if words and words[0][1] == "gist":
                must, repository, reason = True, None, "anyone with a gist's link can read it"
            if must:
                report = scan.check(call.outgoing, repository)
                for note in scan.notes(call.outgoing):
                    print(note, file=sys.stderr)
                if report:
                    print(scan.refusal("gh command", reason, report), file=sys.stderr)
                    return 1
                # Nothing may be typed or edited after the check: gh would send what nobody read.
                environment |= {"GH_PROMPT_DISABLED": "1", "GH_EDITOR": "false"}
        return subprocess.run([gh, *call.args], input=call.input, env=environment).returncode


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
        if not words or words[0][1] in LOCAL or len(words) > 1 and words[1][1] in READS and words[0][1] != "api":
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
