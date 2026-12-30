#!/usr/bin/env python3
"""Check a repository's docs against the Trellis documentation standard, and where a pull request goes.

The rules, exceptions and setup are described in docs/reference/docs-check.md.
"""

import argparse
import html
import json
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

STANDARD = Path(__file__).resolve().parent.parent / "docs/reference/solution-design-standard.md"
GOOD_CODE = Path(__file__).resolve().parent.parent / "docs/reference/good-code.md"
WORKFLOW = ".github/workflows/trellis.yml"
DESIGN = "docs/explanation/solution-design"
ARCHITECTURE = f"{DESIGN}/05-architecture.md"
NO_TYPE = "none of the architecture types"
EVERY_TYPE = "Every type"
FOLDERS = ("tutorials", "how-to", "reference", "explanation")
MARKER = "Not agreed yet"
STANDARD_PATHS = ("docs/index.md", DESIGN, *(f"docs/{f}" for f in FOLDERS))

RULES = {
    1: "pages sit in the right folder",
    2: "all design files are there",
    3: "no unfinished template text",
    4: "every link leads somewhere",
    5: "a pull request targets the default branch",
}


class SetupError(Exception):
    """The check cannot run, so it can neither pass nor fail the docs."""


class Report:
    def __init__(self):
        self.failures = []  # (rule, path, line, message)
        self.warnings = []  # (path, message)

    def fail(self, rule, path, message, line=None):
        self.failures.append((rule, path, line, message))

    def warn(self, path, message):
        self.warnings.append((path, message))


def git(root, *args):
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    if done.returncode:
        raise SetupError(done.stderr.decode(errors="replace").strip())
    return done.stdout.decode(errors="surrogateescape")


def repo_files(root):
    """Every file git would commit, or every file on disk outside a repository."""
    try:
        names = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    except (SetupError, FileNotFoundError):
        names = [
            p.relative_to(root).as_posix()
            for p in root.rglob("*")
            if ".git" not in p.relative_to(root).parts
        ]
    return sorted({n for n in names if n and (root / n).is_file()})


def read(root, name):
    return (root / name).read_text(encoding="utf-8-sig", errors="replace")


def design_files(standard=STANDARD):
    names = re.findall(r"^\|\s*`(\d\d-[a-z0-9-]+\.md)`\s*\|", standard.read_text(encoding="utf-8"), re.M)
    if not names:
        raise SetupError(f"no design file names found in {standard}")
    return names


def type_names(page=None):
    """The architecture types, from the table on the good code page."""
    page = page or GOOD_CODE
    table = sections(page).get("Architecture types", "")
    names = re.findall(r"^\|\s*\[([^\]]+)\]\(#[^)]*\)\s*\|", table, re.M)
    if not names:
        raise SetupError(f"no architecture types found in {page}")
    return names


def sections(page):
    """Each second-level section of a page, by its heading."""
    parts = re.split(r"^## (.+)\n", page.read_text(encoding="utf-8"), flags=re.M)
    return {heading.strip(): body.strip() for heading, body in zip(parts[1::2], parts[2::2])}


def project_types(text, names):
    """The types a design's architecture page names, each as a link to the good code page."""
    text = without_comments(without_code(text))
    linked = set()
    for label, target in re.findall(r"\[([^\[\]]+)\]\(\s*<?([^()\s>]+)", text):
        if re.search(r"(^|/)good-code\.md(#|$)", target):
            linked.add(" ".join(label.strip(" *_").split()).lower())
    return [name for name in names if name.lower() in linked]


def says_no_type(text):
    text = re.sub(r"\[([^\[\]]*)\]\([^()]*\)", r"\1", without_comments(without_code(text)))
    return NO_TYPE in " ".join(re.sub(r"[*_]", "", text).split()).lower()


def opinions(root, asked=None):
    """The opinions for one type: the one asked for, or else the one the project's design names."""
    names = type_names()
    known = {name.lower(): name for name in names}
    if asked:
        wanted = " ".join(asked.split()).lower()
        if wanted == NO_TYPE:
            found, lines = [], [f"For a project that is {NO_TYPE}:"]
        elif wanted in known:
            found = [known[wanted]]
            lines = [f"Opinions for this type: {found[0]}"]
        else:
            raise SetupError(f"'{asked}' is not one of: {', '.join(names)}, or '{NO_TYPE}'")
    else:
        path = Path(root) / ARCHITECTURE
        text = path.read_text(encoding="utf-8-sig", errors="replace") if path.is_file() else ""
        found = project_types(text, names)
        if len(found) > 1:
            return f"{ARCHITECTURE} names more than one type ({', '.join(found)}). A project has one."
        if found:
            lines = [f"This project's type, from {ARCHITECTURE}: {found[0]}"]
        elif says_no_type(text):
            lines = [f"This project is {NO_TYPE}, from {ARCHITECTURE}."]
        else:
            return f"No architecture type in {ARCHITECTURE}."
    page = sections(GOOD_CODE)
    lines.append("A row applies only where the project has that part. A row marked Proposed is a suggestion, not a rule.")
    for heading in [*found, EVERY_TYPE]:
        if heading not in page:
            raise SetupError(f"{GOOD_CODE} has no section headed '{heading}'")
        lines += ["", f"## {heading}", "", page[heading]]
    return "\n".join(lines)


def load_exceptions(root):
    """Paths listed under `exceptions: |` in the project's Trellis workflow."""
    if not (root / WORKFLOW).is_file():
        return []
    found = []
    block_indent = None
    for number, line in enumerate(read(root, WORKFLOW).splitlines(), 1):
        indent = len(line) - len(line.lstrip())
        if block_indent is not None:
            if not line.strip():
                continue
            if indent > block_indent:
                entry = line.strip()
                if entry.startswith("#"):
                    continue
                path, _, issue = entry.partition(" ")
                if not re.search(r"(^|\s)#\d+\b|/issues/\d+", issue):
                    raise SetupError(f"{WORKFLOW}:{number}: exception '{path}' needs an issue, as in '{path} #12'")
                clean = posixpath.normpath(path)
                if not clean.startswith("docs/") or ".." in path.split("/") or clean in STANDARD_PATHS:
                    raise SetupError(f"{WORKFLOW}:{number}: exception '{path}' must be an old file or folder inside docs/")
                found.append(clean)
                continue
            block_indent = None
        key = re.match(r"\s*exceptions:(.*)$", line)
        if key:
            if not re.fullmatch(r"\s*[|>][+-]?\s*(#.*)?", key.group(1)):
                raise SetupError(f"{WORKFLOW}:{number}: write exceptions as a block, 'exceptions: |', one per line")
            block_indent = indent
    return found


def excepted(name, exceptions):
    return any(name == e or name.startswith(e + "/") for e in exceptions)


def blank(match):
    """Replace a match with nothing, keeping its line breaks so line numbers hold."""
    return "\n" * match.group(0).count("\n")


def without_fences(text):
    lines = []
    fence = None
    for line in text.split("\n"):
        # A fence may open on a list item's line, but never closes on one.
        bare = re.sub(r"^(\s*>)*\s*" if fence else r"^\s*(?:(?:>|[-*+]\s|\d+[.)]\s)\s*)*", "", line)
        mark = re.match(r"(`{3,}|~{3,})(.*)$", bare)
        if fence:
            if mark and mark.group(1).startswith(fence) and not mark.group(2).strip():
                fence = None
            lines.append("")
        elif mark and not (mark.group(1)[0] == "`" and "`" in mark.group(2)):
            fence = mark.group(1)
            lines.append("")
        else:
            lines.append(line)
    return "\n".join(lines)


# A code span cannot run past a blank line, or into a list item, heading or table row.
SPAN = re.compile(r"(?<![`\\])(`+)(?!`)((?:(?!\n[ \t]*(?:\n|[-*+] |\d+[.)] |#{1,6} |\|)).)+?)(?<!`)\1(?!`)", re.S)


def without_code(text):
    return SPAN.sub(blank, without_fences(text))


def without_comments(text):
    return re.sub(r"<!--.*?-->", blank, text, flags=re.S)


def links(text):
    """(line, target) for every Markdown and HTML link outside code and comments."""
    text = without_comments(without_code(text))
    found = []

    def add(position, target):
        target = target.strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        if target:
            found.append((text.count("\n", 0, position) + 1, target))

    target = r"(<[^<>\n]*>|(?:[^()\s]|\((?:[^()\s]|\([^()\s]*\))*\))+)"
    title = r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^()]*\)))?"
    for m in re.finditer(r"\]\(\s*" + target + title + r"\s*\)", text):
        opening = text.rfind("[", 0, m.start())
        if opening > 0 and text[opening - 1] == "\\":
            continue  # an escaped bracket is plain text
        add(m.start(), m.group(1))
    for m in re.finditer(r"^ {0,3}\[[^\]^][^\]]*\]:[ \t]*(<[^<>\n]*>|\S+)", text, re.M):
        add(m.start(), m.group(1))
    for tag in re.finditer(r"<[a-zA-Z](?:\"[^\"]*\"|'[^']*'|[^<>\"'])*>", text):
        for m in re.finditer(r"\s(href|src|srcset)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s\"'=<>`]+)", tag.group(0)):
            value = m.group(2).strip("\"'")
            if m.group(1) == "srcset":
                for part in value.split(","):
                    add(tag.start(), (part.split() or [""])[0])
            else:
                add(tag.start(), value)
    return found


def slug(heading):
    """The anchor GitHub gives a heading."""
    code = []

    def keep(match):
        code.append(match.group(2))
        return f"\0{len(code) - 1}\0"

    heading = SPAN.sub(keep, heading)
    heading = re.sub(r"!?\[([^\]]*)\](\([^()]*(\([^()]*\))?[^()]*\)|\[[^\]]*\])", r"\1", heading)
    heading = re.sub(r"<[^<>]*>", "", heading)
    heading = re.sub(r"(?<!\w)(_{1,3})(?=\S)(.+?)(?<=\S)\1(?!\w)", r"\2", heading)
    heading = re.sub("\0(\\d+)\0", lambda m: code[int(m.group(1))], html.unescape(heading))
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def anchors(text):
    text = without_comments(without_fences(text))
    text = re.sub(r"\A---\n.*?\n---\n", blank, text, flags=re.S)
    text = re.sub(r"^(?: {0,3}> ?)+", "", text, flags=re.M)
    found = {"top"}
    found.update(re.findall(r"<[a-zA-Z][^<>]*\s(?:id|name)\s*=\s*[\"']([^\"']+)[\"']", text))
    headings = []
    lines = text.split("\n")
    for index, line in enumerate(lines):
        atx = re.match(r" {0,3}#{1,6}[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$", line)
        if atx:
            headings.append(atx.group(1))
        elif (
            index + 1 < len(lines)
            and re.fullmatch(r" {0,3}(=+|-+)[ \t]*", lines[index + 1])
            and re.match(r" {0,3}[^\s>#|*+-]", line)
        ):
            headings.append(line)
        else:
            headings.extend(m[1] for m in re.findall(r"<h([1-6])[^<>]*>(.*?)</h\1>", line))
    seen = {}
    for heading in headings:
        name = slug(heading)
        count = seen.get(name, 0)
        seen[name] = count + 1
        found.add(f"{name}-{count}" if count else name)
    return found


def check_folders(files, exceptions, names, report):
    for name in files:
        parts = name.split("/")
        if parts[0] != "docs" or any(p.startswith(".") for p in parts) or excepted(name, exceptions):
            continue
        if name != "docs/index.md" and not (len(parts) > 2 and parts[1] in FOLDERS):
            report.fail(1, name, "is outside docs/tutorials, how-to, reference and explanation")
        elif name.startswith(DESIGN + "/") and name.lower().endswith(".md"):
            if name[len(DESIGN) + 1 :] not in names:
                report.fail(1, name, "is not one of the design files the standard names")


def check_design_files(root, files, names, report):
    for name in names:
        path = f"{DESIGN}/{name}"
        if path not in files:
            report.fail(2, path, "is missing")
        elif not without_comments(read(root, path)).strip():
            report.fail(2, path, "is empty; if it does not apply, say why in a line")


def check_template_text(pages, report):
    for name, text in pages.items():
        for number, line in enumerate(without_code(text).split("\n"), 1):
            if MARKER in line:
                report.fail(3, name, f"still says '{MARKER}'", number)


def check_links(root, files, pages, exceptions, report):
    present = set(files)
    folders = {"."}
    for name in files:
        while "/" in name:
            name = name.rsplit("/", 1)[0]
            folders.add(name)
    cache = {}
    for name, text in pages.items():
        if excepted(name, exceptions):
            continue
        for line, link in links(text):
            if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|//", link):
                continue
            link = html.unescape(re.sub(r"\\(?=[!-/:-@\[-`{-~])", "", link))
            path, _, fragment = link.partition("#")
            path = unquote(path.split("?")[0])
            if not path:
                target = name
            elif path.startswith("/"):
                target = posixpath.normpath(path.lstrip("/") or ".")
            else:
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path))
            if target == ".." or target.startswith("../"):
                report.fail(4, name, f"link '{link}' leaves the repository; use a full URL", line)
            elif target not in present and target not in folders:
                report.fail(4, name, f"link '{link}' leads nowhere", line)
            elif fragment and target in present and target.lower().endswith(".md"):
                if re.fullmatch(r"L\d+(-L\d+)?", fragment):
                    continue
                if target not in cache:
                    cache[target] = anchors(read(root, target))
                if unquote(fragment) not in cache[target]:
                    report.fail(4, name, f"link '{link}' names a heading that is not there", line)


def source_paths(node):
    """Every code path an Archify drawing cites."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("sources", "citations") and isinstance(value, list):
                for item in value:
                    if isinstance(item, dict) and isinstance(item.get("path"), str):
                        yield item["path"]
            else:
                yield from source_paths(value)
    elif isinstance(node, list):
        for value in node:
            yield from source_paths(value)


def changed_files(root, base):
    start = git(root, "merge-base", base, "HEAD").strip()
    return set(git(root, "diff", "--name-only", "--no-renames", "-z", start).split("\0")) - {""}


def check_drawings(root, files, base, report):
    """Warn when code under an architecture drawing has moved or changed."""
    drawings = {}
    for name in files:
        if name.startswith(DESIGN + "/") and name.endswith(".json"):
            try:
                drawing = json.loads(read(root, name))
                if isinstance(drawing, dict) and drawing.get("diagram_type") == "architecture":
                    drawings[name] = {posixpath.normpath(p) for p in source_paths(drawing)}
            except (ValueError, RecursionError):
                report.warn(name, "is not JSON the check can read")
    if not drawings:
        return
    present = set(files)
    changed = set()
    if base:
        try:
            changed = changed_files(root, base)
        except SetupError:
            report.warn(None, f"could not compare with {base}; check out more history (fetch-depth: 2 on a pull request)")
    for drawing, sources in drawings.items():
        for source in sorted(sources):
            if source not in present and not any(f.startswith(source + "/") for f in present):
                report.warn(drawing, f"points at '{source}', which is not there; redraw it")
        hits = sorted(c for c in changed if any(c == s or c.startswith(s + "/") for s in sources))
        if hits and drawing not in changed:
            report.warn(drawing, f"code under this drawing changed ({', '.join(hits)}); check it still holds")


def check_type(root, files, names, report):
    """Warn when the design does not say which architecture type the project is."""
    if ARCHITECTURE not in files:
        return
    text = read(root, ARCHITECTURE)
    found = project_types(text, names)
    if len(found) > 1:
        report.warn(ARCHITECTURE, f"names more than one architecture type ({', '.join(found)}); a project has one")
    elif not found and not says_no_type(text):
        report.warn(ARCHITECTURE, "names no architecture type; ask Claude to 'choose the architecture'")


def check_target(into, default, report):
    """A pull request into another branch can be merged and never reach the default one."""
    if into is None:
        return
    if not default:
        raise SetupError("the repository's default branch is not known")
    if into != default:
        report.fail(5, "", f"this pull request targets '{into}', not the default branch '{default}'. "
                    "Change its base, then push a commit")


def check(root, base=None, into=None, default=None):
    root = Path(root).resolve()
    if not root.is_dir():
        raise SetupError(f"{root} is not a folder")
    report = Report()
    check_target(into, default, report)
    files = repo_files(root)
    names = design_files()
    exceptions = load_exceptions(root)
    if os.environ.get("TRELLIS_EXCEPTIONS", "").strip() and not exceptions:
        raise SetupError(f"exceptions were passed to the action, but none are listed in {WORKFLOW}")
    pages = {
        name: read(root, name)
        for name in files
        if name == "README.md" or (name.startswith("docs/") and name.lower().endswith(".md"))
    }
    instructions = {name: read(root, name) for name in files if name == "CLAUDE.md"}
    check_folders(files, exceptions, names, report)
    check_design_files(root, set(files), names, report)
    check_type(root, set(files), type_names(), report)
    check_template_text(pages, report)
    check_links(root, files, {**pages, **instructions}, exceptions, report)
    check_drawings(root, files, base, report)
    for entry in exceptions:
        if not any(excepted(name, [entry]) for name in files):
            report.warn(WORKFLOW, f"exception '{entry}' matches nothing; remove it")
    return report


def escape(value, extra=False):
    """Keep file names and link text from being read as GitHub workflow commands."""
    value = value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    return value.replace(":", "%3A").replace(",", "%2C") if extra else value


def show(report, annotate):
    def emit(level, label, path, line, message):
        at = f"{path}:{line}" if line else path
        text = escape(f"{label}: {at}: {message}" if at else f"{label}: {message}")
        if annotate:
            where = [f"file={escape(path, True)}"] if path else []
            if line:
                where.append(f"line={line}")
            print(f"::{level} {','.join(where)}::{text}")
        else:
            print(f"{level.upper():7} {text}")

    for rule, path, line, message in sorted(report.failures, key=lambda f: (f[0], f[1], f[2] or 0)):
        emit("error", f"rule {rule}, {RULES[rule]}", path, line, message)
    for path, message in report.warnings:
        emit("warning", "note", path, None, message)
    print(f"{len(report.failures)} failure(s), {len(report.warnings)} warning(s)")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check docs against the Trellis documentation standard.")
    parser.add_argument("root", nargs="?", default=".", help="the repository to check")
    parser.add_argument("--base", help="commit or branch to compare with, for the drawing warning")
    parser.add_argument("--into", metavar="BRANCH", help="the branch a pull request targets")
    parser.add_argument("--default-branch", metavar="BRANCH", help="the repository's default branch, to hold --into to")
    parser.add_argument("--opinions", nargs="?", const="", metavar="TYPE",
                        help="print the opinions for TYPE, or for the type the project's design names, and check nothing")
    args = parser.parse_args(argv)
    try:
        if args.opinions is not None:
            print(opinions(args.root, args.opinions))
            return 0
        report = check(args.root, args.base, args.into, args.default_branch)
    except SetupError as error:
        print(f"The docs check could not run: {escape(str(error))}", file=sys.stderr)
        return 2
    show(report, os.environ.get("GITHUB_ACTIONS") == "true")
    return 1 if report.failures else 0


if __name__ == "__main__":
    sys.exit(main())
