"""Hands what is going out to Betterleaks, and says what kind of thing was found, and where."""

import json
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import lists
from .system import HOME, CannotCheck

BETTERLEAKS = HOME / "betterleaks"
FOUND = 42  # Betterleaks' exit code for a match, set apart from 1, which it also uses for a failure
# A first line of our own, so a text that begins like a picture or an archive is still read.
HEADER = "trellis\n"
# Betterleaks reads a long file in parts, and can miss what lies across two. So we cut it ourselves,
# well under its size, and let the parts overlap by more than the longest secret.
PART, OVERLAP = 20_000, 6_000

PICTURES = {
    ".png": (b"\x89PNG",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".gif": (b"GIF87a", b"GIF89a"),
    ".webp": (b"RIFF",),
    ".bmp": (b"BM",),
    ".ico": (b"\x00\x00\x01\x00",),
    ".tif": (b"II*\x00", b"MM\x00*"),
    ".tiff": (b"II*\x00", b"MM\x00*"),
    ".avif": (b"\x00\x00\x00",),
    ".heic": (b"\x00\x00\x00",),
}

EMAIL = r"[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}"
HOME_PATH = (r"(?:^|[^A-Za-z0-9._-]|/mnt/[a-z]|/var)"
             r"(/(?:home|Users)/[A-Za-z0-9._-]+|[A-Za-z]:\\+Users\\+[A-Za-z0-9._-]+)")
# A home path with its slashes turned to dashes, as Claude Code names a project's folder.
FOLDED_HOME = r"""(?:^|[\s"'`=(:/\\])-home-([a-z][a-z0-9_]*)-"""
# The home folders a cloud machine or a build runner makes for nobody in particular.
CLOUD_HOMES = {"user", "runner", "ubuntu", "claude", "codespace", "vscode", "node", "linuxbrew"}
# Words written where a person's own name would go.
PLACEHOLDERS = {"username", "you", "yourname", "your-name"}
# What follows an @ in names that are not addresses: pictures, archives and systemd units.
NOT_A_DOMAIN = ("png", "jpg", "jpeg", "gif", "svg", "webp", "tgz", "service", "socket", "timer", "target",
                "mount", "slice")
# Domains kept for examples and tests (RFC 2606), which can be nobody's.
RESERVED = ("test", "example", "invalid", "localhost", "example.com", "example.org", "example.net")


@dataclass
class Piece:
    """One text that is going out. `added` holds the new line numbers, or None when all of it is new."""

    place: str
    text: str
    added: set | None = None
    numbered: bool = False


@dataclass
class Outgoing:
    pieces: list = field(default_factory=list)
    unreadable: list = field(default_factory=list)
    pictures: list = field(default_factory=list)

    def say(self, place, text, added=None, numbered=False):
        if text and text.strip():
            self.pieces.append(Piece(place, text, added, numbered))

    def file(self, path, content, place=None, added=None):
        """A file's content: read as text, looked at as a picture, or refused."""
        text = as_text(content)
        if text is not None:
            self.say(place or path, text, added, numbered=True)
        elif content.startswith(PICTURES.get(Path(path).suffix.lower(), ())):
            self.pictures.append(path)
        else:
            self.unreadable.append(path)


def as_text(content):
    """The content as text, or None for anything the guard cannot read."""
    if content.startswith((b"%PDF", b"version https://git-lfs.github.com/spec/")) or b"\x00" in content:
        return None
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None


# Between the words of a name: spaces, dashes, dots, Markdown's marks, and the mark a comment or quote
# starts its next line with.
BETWEEN = r"(?:[\s_.*~`-]|&nbsp;|\n[ \t]*(?://+|#+|>+|\*+|--|;+))*"


def name_pattern(name):
    """A regex for a private name: as whole words in any case, or as part of a CamelCase word."""
    words = [word for word in re.split(r"[\s_-]+", name) if word]
    joined = BETWEEN.join(map(re.escape, words))
    camel = BETWEEN.join(re.escape(word[0].upper() + word[1:]) for word in words)
    first, last = words[0][0], words[-1][-1]
    plain = re.compile(r"[A-Za-z0-9]")
    left = r"(?:\b|_)" if plain.match(first) else ""
    right = r"(?:\b|_)" if plain.match(last) else ""
    after = r"(?:[A-Z]|\b|_)" if plain.match(last) else ""
    pattern = f"(?i:{left}({joined}){right})"
    if first.upper() != first.lower() and any(c.islower() for c in name):
        pattern += f"|({camel}){after}"
    return pattern


def rules(names):
    """Our own rules, as a Betterleaks settings file."""
    found = [("email-address", EMAIL, None), ("home-path", HOME_PATH, 1), ("home-folder", FOLDED_HOME, 1)]
    found += [(f"private-name-{number}", name_pattern(name), None)
              for number, name in enumerate(names) if re.search(r"[^\s_-]", name)]
    text = ""
    for identifier, pattern, group in found:
        # A JSON string is also a TOML basic string, so nothing in a name can break out of it.
        quoted = json.dumps(pattern, ensure_ascii=False)  # TOML has no \\u pairs for an emoji
        text += f'[[rules]]\nid = "{identifier}"\ndescription = "{identifier}"\nregex = {quoted}\n'
        text += f"secretGroup = {group}\n" if group else ""
    return text


def betterleaks(folder, inputs, config=None):
    """One pass. Run from an empty folder, so no ignore file of the project's can hide a match."""
    empty = folder / "empty"
    empty.mkdir(exist_ok=True)
    report = folder / "report.json"
    report.unlink(missing_ok=True)
    command = [str(BETTERLEAKS), "dir", str(inputs), "--no-banner", "--ignore-gitleaks-allow",
               "-i", str(empty), "-f", "json", "-r", str(report), "--exit-code", str(FOUND), "-l", "error"]
    command += ["--config", str(config)] if config else []
    environment = {k: v for k, v in os.environ.items() if not k.startswith(("BETTERLEAKS", "GITLEAKS"))}
    try:
        done = subprocess.run(command, cwd=empty, env=environment, capture_output=True, timeout=600)
        findings = json.loads(report.read_text())
    except (OSError, ValueError, subprocess.TimeoutExpired):
        raise CannotCheck("Betterleaks did not run") from None
    finally:
        report.unlink(missing_ok=True)  # it holds the matches
    if (done.returncode, bool(findings)) not in ((0, False), (FOUND, True)):
        raise CannotCheck("Betterleaks did not finish")
    return findings or []


def kind_of(rule):
    if rule.startswith("private-name"):
        return "private name"
    ours = {"email-address": "email address", "home-path": "home path", "home-folder": "home path"}
    return ours.get(rule, f"secret ({rule})")


def is_public_address(address):
    """An address that is made to be seen, and what only looks like an address."""
    local, _, domain = address.lower().rpartition("@")
    if local in ("noreply", "no-reply", "git", "this", "super"):  # git@host:path, and this@Label in code
        return True
    if domain.rsplit(".", 1)[-1] in NOT_A_DOMAIN:
        return True
    if any(domain == each or domain.endswith("." + each) for each in RESERVED):
        return True
    return domain in ("github.com", "users.noreply.github.com")


def is_nobodys_home(path):
    name = re.split(r"[/\\]+", path)[-1]
    return name.rstrip(".") in CLOUD_HOMES | PLACEHOLDERS or not name.strip(".")


def lets_through(kind, secret, allowed):
    if secret.strip() in allowed:
        return True
    if kind == "email address":
        return is_public_address(secret)
    if kind == "home path":
        return is_nobodys_home(secret)
    return False


def parts(text):
    """(first line, text) of each part of a text, cut at a line's end where there is one."""
    start, line = 0, 1
    while True:
        end = start + PART
        if end < len(text):
            end = text.rfind("\n", start + PART // 2, end) + 1 or end
        yield line, text[start:end]
        if end >= len(text):
            return
        line += text.count("\n", start, end - OVERLAP)
        start = end - OVERLAP


def line_of(piece, finding, first_line=1):
    """The first new line the match touches, or None when it only touches lines that were already there."""
    secret = finding.get("Secret") or ""
    spans = []
    start = piece.text.find(secret) if secret else -1
    line, counted = 1, 0
    while start >= 0:
        line, counted = line + piece.text.count("\n", counted, start), start
        spans.append(range(line, line + secret.rstrip("\n").count("\n") + 1))
        start = piece.text.find(secret, start + 1)
    if not spans:  # found inside something encoded: go by what Betterleaks says, less our first line
        before = first_line - 2
        spans = [range(max(1, finding["StartLine"] + before), max(1, finding["EndLine"] + before) + 1)]
    for span in spans:
        for line in span:
            if piece.added is None or line in piece.added:
                return line
    return None


def findings_in(outgoing, names, allowed):
    """[(kind, piece, line, secret)] for everything that may not go out."""
    if not outgoing.pieces:
        return []
    if not os.access(BETTERLEAKS, os.X_OK):
        raise CannotCheck("Betterleaks is missing")
    found, seen = [], set()
    with tempfile.TemporaryDirectory(prefix="trellis-guard-") as temporary:
        folder = Path(temporary)
        inputs = folder / "in"
        inputs.mkdir()
        written = []
        for piece in outgoing.pieces:
            for first_line, text in parts(piece.text):
                (inputs / f"{len(written):07d}").write_bytes((HEADER + text).encode("utf-8", errors="replace"))
                written.append((piece, first_line))
        config = folder / "rules.toml"
        config.write_text(rules(names))
        # Twice, as Betterleaks' own settings would hide some of what our rules are there to find.
        for settings in (None, config):
            for finding in betterleaks(folder, inputs, settings):
                piece, first_line = written[int(Path(finding["File"]).name)]
                kind, secret = kind_of(finding["RuleID"]), finding.get("Secret") or ""
                if lets_through(kind, secret, allowed):
                    continue
                # Once for each match in a piece: its line is found by searching the whole of it.
                key = (id(piece), kind, secret)
                if secret and secret in piece.text:
                    if key in seen:
                        continue
                    seen.add(key)
                line = line_of(piece, finding, first_line)
                if line is not None:
                    found.append((kind, piece, line, secret))
    return found


def hidden(label, secrets, names):
    """A place, with anything private in its own wording hidden."""
    for secret in sorted(secrets, key=len, reverse=True):
        if secret.strip():
            label = label.replace(secret, "***")
    for name in names:
        label = re.sub(name_pattern(name), "***", label)
    return re.sub(EMAIL, "***", label)


def check(outgoing, repository):
    """(the lines that refuse this, none when it may go; whether the maintainer could allow any)."""
    names = lists.private_names()
    found = findings_in(outgoing, names, lists.allowed_terms(repository))
    secrets = [secret for *_, secret in found]
    report = []
    for kind, piece, line, _ in found:
        where = hidden(piece.place, secrets, names)
        report.append(f"  {kind:<16} {where}" + (f", line {line}" if piece.numbered else ""))
    report += [f"  {'unreadable file':<16} {hidden(path, secrets, names)}" for path in outgoing.unreadable]
    return list(dict.fromkeys(report)), bool(found and repository)


def notes(outgoing):
    """What Claude has to hear even when the text passes."""
    names = lists.private_names()
    said = []
    if not names:
        said.append("trellis guard: no private names, so names are not checked")
    if outgoing.pictures:
        said.append("trellis guard: look at these pictures, as the guard cannot read them: "
                    + ", ".join(hidden(picture, [], names) for picture in outgoing.pictures))
    return said


def refusal(what, reason, report, allowable):
    shown = report[:40] + ([f"  and {len(report) - 40} more"] if len(report) > 40 else [])
    lines = [f"trellis guard refused this {what}: {reason}", *shown,
             "Take them out, also from commits not pushed yet, and try again. Nothing was sent."]
    if allowable:
        lines.append('If one is a false alarm, ask the maintainer to allow it: '
                     '~/.trellis/guard allow "THE EXACT TEXT"')
    if any("unreadable file" in each for each in report):
        lines.append("A file the guard cannot read cannot be allowed. The maintainer can add it on github.com.")
    return "\n".join(lines)
