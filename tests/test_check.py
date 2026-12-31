"""A good sample repository, and broken ones for each rule."""

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "check"))

import trellis_check  # noqa: E402

DESIGN = trellis_check.DESIGN
NAMES = trellis_check.design_files()
ARCHITECTURE = trellis_check.ARCHITECTURE
TYPES = trellis_check.type_names()  # from the good code page, so a new type is tested with no change here
GOOD_CODE = "https://github.com/dkoenawan/trellis/blob/main/docs/reference/good-code.md"


def good_sample():
    files = {
        "README.md": "# acme-app\n\n[Docs](docs/index.md)\n",
        "docs/index.md": "# Map\n\n[About](explanation/solution-design/01-about.md#1-about)\n",
        "docs/how-to/deploy.md": "# Deploy\n\nA blank template says `Not agreed yet`.\n",
        "src/app.py": "print('hello')\n",
    }
    for name in NAMES:
        files[f"{DESIGN}/{name}"] = f"# {name[:2].lstrip('0')}. {name[3:-3].title()}\n\nSomething real.\n"
    files[ARCHITECTURE] = f"# 5. Architecture\n\n**A [static site]({GOOD_CODE}):** something real.\n"
    return files


class Sample(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.write(good_sample())

    def write(self, files):
        for name, text in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def workflow(self, block):
        lines = "".join(f"            {line}\n" for line in block)
        self.write({trellis_check.WORKFLOW: f"jobs:\n  docs:\n    steps:\n      - with:\n          exceptions: |\n{lines}"})

    def git(self, *args):
        subprocess.run(
            ["git", "-C", str(self.root), "-c", "user.name=a", "-c", "user.email=a@example.com",
             "-c", "commit.gpgsign=false", *args],
            check=True, capture_output=True,
        )

    def failed(self):
        return sorted({(rule, path) for rule, path, _, _ in trellis_check.check(self.root).failures})

    def warnings(self, base=None):
        return [message for _, message in trellis_check.check(self.root, base).warnings]


class Rules(Sample):
    def test_good_sample_passes(self):
        self.assertEqual(self.failed(), [])
        self.assertEqual(self.warnings(), [])

    def test_the_standard_names_nine_files(self):
        self.assertEqual([n[:2] for n in NAMES], [f"0{i}" for i in range(1, 10)])

    def test_rule_1_page_outside_the_four_folders(self):
        self.write({"docs/notes/deploy.md": "# x\n", "docs/loose.md": "# x\n", "docs/runs/a.tsv": "1\n"})
        self.assertEqual(self.failed(), [(1, "docs/loose.md"), (1, "docs/notes/deploy.md"), (1, "docs/runs/a.tsv")])

    def test_rule_1_extra_page_in_the_design_folder(self):
        self.write({f"{DESIGN}/10-extra.md": "# x\n", f"{DESIGN}/drawings/arch-light.svg": "<svg/>"})
        self.assertEqual(self.failed(), [(1, f"{DESIGN}/10-extra.md")])

    def test_rule_2_missing_and_empty_design_files(self):
        (self.root / DESIGN / NAMES[5]).unlink()
        self.write({f"{DESIGN}/{NAMES[8]}": "\n"})
        self.assertEqual(self.failed(), [(2, f"{DESIGN}/{NAMES[5]}"), (2, f"{DESIGN}/{NAMES[8]}")])

    def test_rule_3_unfinished_template_text(self):
        self.write({"docs/how-to/deploy.md": "# Deploy\n\n```\nNot agreed yet\n```\n\n| G1 | Not agreed yet |\n"})
        report = trellis_check.check(self.root)
        self.assertEqual([(r, p, line) for r, p, line, _ in report.failures], [(3, "docs/how-to/deploy.md", 7)])

    def test_rule_4_broken_links(self):
        broken = [
            "[a](old-decisions.md)",
            "[b](../index.md#no-such-heading)",
            "![c](missing-light.svg)",
            '<picture><source srcset="missing-dark.svg"><img src="../index.md"></picture>',
            "[d][ref]\n\n[ref]: gone.md",
            "[e](../../../outside.md)",
            "[f](Deploy.md)",
            "<a href=gone.md>g</a>",
            '<img alt="a > b" src="gone.png">',
        ]
        for text in broken:
            with self.subTest(text):
                self.write({"docs/how-to/deploy.md": f"# Deploy\n\n{text}\n"})
                self.assertEqual(self.failed(), [(4, "docs/how-to/deploy.md")])

    def test_a_fence_on_a_list_line_hides_only_its_own_code(self):
        text = "# Deploy\n\n1. ```sh\n   [x](example.md)\n   ```\n\n## Later\n\n[a](#later) [b](gone.md)\n\nNot agreed yet\n"
        self.write({"docs/how-to/deploy.md": text})
        report = trellis_check.check(self.root)
        self.assertEqual(sorted((r, line) for r, _, line, _ in report.failures), [(3, 11), (4, 9)])

    def test_rule_2_a_design_file_holding_only_a_comment(self):
        self.write({f"{DESIGN}/{NAMES[1]}": "<!-- later -->\n"})
        self.assertEqual(self.failed(), [(2, f"{DESIGN}/{NAMES[1]}")])

    def test_rule_4_covers_the_instructions_claude_reads(self):
        self.write({"CLAUDE.md": "[x](docs/gone.md)\n"})
        self.assertEqual(self.failed(), [(4, "CLAUDE.md")])

    def test_rule_4_links_that_lead_somewhere(self):
        good = """# Deploy the `app`: v1.0 (beta)

## Again
## Again
<a id="here"></a>

## The `__init__` file &amp; more
> ## Quoted
<h2>Raw <code>html</code></h2>

\\[not a link](nope.md) [l](my\\_file.md) [m](#the-__init__-file--more) [n](#quoted) [o](#raw-html) [p](#top)
- a stray ` backtick
- then `[code](nope.md)`

[a](../index.md) [b](/README.md) [c](../../src/) [d](../../src/app.py#L1) [e](#again-1)
[f](#deploy-the-app-v10-beta) [g](https://example.com/x) [h](mailto:a@example.com) [i](#here)
[j](<my page.md>) [k](my%20page.md "title") [![badge](https://example.com/b.svg)](../index.md)
`[not a link](nope.md)` <!-- [nor this](nope.md) -->

```
[nor this](nope.md)
```
"""
        self.write({"docs/how-to/deploy.md": good, "docs/how-to/my page.md": "# x\n", "docs/how-to/my_file.md": "# x\n"})
        self.assertEqual(self.failed(), [])


class TargetBranch(Sample):
    """Rule 5: a pull request targets the default branch."""

    def run_main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = trellis_check.main([str(self.root), *args])
        return code, out.getvalue()

    def test_the_default_branch_passes_and_another_one_fails(self):
        self.assertEqual(self.run_main("--into", "trunk", "--default-branch", "trunk")[0], 0)
        code, said = self.run_main("--into", "build/1-thing", "--default-branch", "main")
        self.assertEqual(code, 1)
        self.assertIn("rule 5, a pull request targets the default branch: this pull request targets 'build/1-thing', "
                      "not the default branch 'main'", said)

    def test_a_push_or_a_local_run_has_no_target_to_test(self):
        self.assertEqual(self.run_main()[0], 0)
        self.assertEqual(self.run_main("--default-branch", "main")[0], 0)

    def test_a_target_with_no_known_default_cannot_be_judged(self):
        self.assertEqual(self.run_main("--into", "main")[0], 2)
        self.assertEqual(self.run_main("--into", "main", "--default-branch", "")[0], 2)

    def test_the_annotation_has_no_file_to_point_at(self):
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}):
            said = self.run_main("--into", "other", "--default-branch", "main")[1]
        self.assertIn("::error ::rule 5, ", said)

    def action(self, into, default):
        """The command the action runs, with GitHub's expressions already filled in."""
        text = (ROOT / "check/action.yml").read_text()
        command = re.search(r"^ +run: (.*)$", text, re.M).group(1)
        env = {**os.environ, "GITHUB_ACTION_PATH": str(ROOT / "check"), "GITHUB_WORKSPACE": str(self.root),
               "BASE": "", "INTO": into, "DEFAULT": default}
        return subprocess.run(["bash", "-c", command], env=env, capture_output=True, text=True)

    def test_the_action_passes_the_target_on_a_pull_request_only(self):
        self.assertEqual(self.action("main", "main").returncode, 0)
        self.assertEqual(self.action("", "main").returncode, 0)
        self.assertEqual(self.action("feat; echo hi", "main").returncode, 1)
        text = (ROOT / "check/action.yml").read_text()
        self.assertIn("INTO: ${{ github.event_name == 'pull_request' && github.base_ref || '' }}", text)
        self.assertIn("DEFAULT: ${{ github.event.repository.default_branch }}", text)


class Exceptions(Sample):
    def test_an_exception_skips_rules_1_and_4_only(self):
        self.write({"docs/sessions/a.md": "[x](gone.md)\n\nNot agreed yet\n"})
        self.workflow(["docs/sessions/ #12"])
        self.assertEqual(self.failed(), [(3, "docs/sessions/a.md")])

    def test_an_exception_needs_an_issue_and_stays_in_docs(self):
        for entry in ["docs/sessions/", "docs/sessions/ soon", "docs/ #1", "docs// #1", "docs/how-to/ #1", "src/ #1", "docs/../src #1"]:
            with self.subTest(entry):
                self.workflow([entry])
                with self.assertRaises(trellis_check.SetupError):
                    trellis_check.check(self.root)

    def test_exceptions_on_one_line_are_refused(self):
        self.write({trellis_check.WORKFLOW: "with:\n  exceptions: docs/sessions/\n"})
        with self.assertRaises(trellis_check.SetupError):
            trellis_check.check(self.root)

    def test_the_block_ends_where_the_indent_does(self):
        self.write({"docs/sessions/a.md": "# x\n"})
        self.write({trellis_check.WORKFLOW: "with:\n  exceptions: |\n    # old\n    docs/sessions/ #12\n  other: 1\n"})
        self.assertEqual(self.failed(), [])

    def test_exceptions_passed_in_another_workflow_are_not_dropped_quietly(self):
        with mock.patch.dict(os.environ, {"TRELLIS_EXCEPTIONS": "docs/sessions/ #12"}):
            with self.assertRaises(trellis_check.SetupError):
                trellis_check.check(self.root)

    def test_a_stale_exception_warns(self):
        self.workflow(["docs/adr/ https://github.com/acme/app/issues/3"])
        self.assertEqual(self.warnings(), ["exception 'docs/adr' matches nothing; remove it"])


class Drawings(Sample):
    def drawing(self, *paths, kind="architecture"):
        parts = [{"id": "a", "sources": [{"path": p, "line": 1} for p in paths]}]
        self.write({f"{DESIGN}/drawings/arch.json": json.dumps({"diagram_type": kind, "components": parts})})

    def commit(self):
        self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("commit", "-qm", "start")
        self.git("checkout", "-qb", "change")

    def test_changed_code_warns_without_failing(self):
        self.drawing("src/app.py")
        self.commit()
        self.assertEqual(self.warnings("main"), [])
        self.write({"src/app.py": "print('changed')\n"})
        self.assertIn("src/app.py", self.warnings("main")[0])
        self.assertEqual(self.failed(), [])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(trellis_check.main([str(self.root), "--base", "main"]), 0)

    def test_a_redrawn_drawing_does_not_warn(self):
        self.drawing("src/app.py")
        self.commit()
        self.write({"src/app.py": "print('changed')\n"})
        self.drawing("src/app.py", "README.md")
        self.assertEqual(self.warnings("main"), [])

    def test_a_folder_source_and_a_moved_file(self):
        self.drawing("src", "lib/gone.py")
        self.commit()
        self.write({"src/new.py": "1\n"})
        self.git("add", "-A")
        messages = self.warnings("main")
        self.assertEqual(len(messages), 2)
        self.assertIn("lib/gone.py", messages[0])
        self.assertIn("src/new.py", messages[1])

    def test_other_drawings_are_left_alone(self):
        self.drawing("lib/gone.py", kind="workflow")
        self.assertEqual(self.warnings(), [])

    def test_a_shallow_checkout_says_so(self):
        self.drawing("src/app.py")
        self.commit()
        self.assertIn("fetch-depth", self.warnings("0" * 40)[0])


class Output(Sample):
    def run_main(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = trellis_check.main([str(self.root)])
        return code, out.getvalue()

    def test_exit_codes(self):
        self.assertEqual(self.run_main()[0], 0)
        self.write({"docs/loose.md": "# x\n"})
        self.assertEqual(self.run_main()[0], 1)
        self.workflow(["docs/sessions/"])
        self.assertEqual(self.run_main()[0], 2)

    def test_annotations_carry_the_rule_and_line(self):
        self.write({"docs/how-to/deploy.md": "[x](gone.md)\n"})
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}):
            out = self.run_main()[1]
        self.assertIn("::error file=docs/how-to/deploy.md,line=1::rule 4, every link leads somewhere: "
                      "docs/how-to/deploy.md:1: link 'gone.md' leads nowhere", out)

    def test_a_link_cannot_inject_a_workflow_command(self):
        self.assertEqual(trellis_check.escape("a\n::error::b%"), "a%0A::error::b%25")


class ArchitectureType(Sample):
    MISSING = "names no architecture type; ask Claude to 'choose the architecture'"

    def architecture(self, body):
        self.write({ARCHITECTURE: f"# 5. Architecture\n\n{body}\n"})

    def test_every_type_on_the_good_code_page_has_its_opinions(self):
        self.assertLessEqual({"Static site", "N-tier app", "Knowledge vault", "Agent harness"}, set(TYPES))
        page = trellis_check.sections(trellis_check.GOOD_CODE)
        for heading in [*TYPES, trellis_check.EVERY_TYPE]:
            self.assertIn(heading, page, "a row in the types table has no section of its own")
            self.assertIn("| Part | Trellis's way | Status |", page[heading])
        # A section with no row, or a row whose name is not a link, would be a type the check cannot see.
        self.assertEqual(sorted(set(page) - {"Architecture types", trellis_check.EVERY_TYPE}), sorted(TYPES))
        rows = [line for line in page["Architecture types"].splitlines() if line.startswith("|")]
        self.assertEqual(len(rows) - 2, len(TYPES), "every row of the types table starts with a linked name")

    def test_a_linked_type_or_none_of_them_is_accepted(self):
        for body in (
            *(f"**A [{name}]({GOOD_CODE}):** x." for name in TYPES),
            f"A [**Knowledge Vault**](<{GOOD_CODE}>) of notes.",
            "This is none of the architecture\ntypes: a command-line tool.",
            f"**None** of the architecture [types]({GOOD_CODE}) fits.",
        ):
            with self.subTest(body):
                self.architecture(body)
                self.assertEqual(self.warnings(), [])

    def test_anything_else_warns_and_still_passes(self):
        for body in (
            "A static site.",
            "A [static site](https://example.com/other.md).",
            f"A [no such type]({GOOD_CODE}).",
            f"<!-- **A [static site]({GOOD_CODE}):** --> Something.",
            f"`[static site]({GOOD_CODE})` or:\n\n```\nnone of the architecture types\n```",
        ):
            with self.subTest(body):
                self.architecture(body)
                self.assertEqual(self.failed(), [])
                self.assertEqual(self.warnings(), [self.MISSING])

    def test_two_types_warn(self):
        self.architecture(f"A [static site]({GOOD_CODE}) and a [knowledge vault]({GOOD_CODE}).")
        self.assertEqual(self.warnings(), ["names more than one architecture type (Static site, Knowledge vault); a project has one"])

    def test_a_missing_page_is_only_reported_as_missing(self):
        (self.root / ARCHITECTURE).unlink()
        self.assertEqual(self.failed(), [(2, ARCHITECTURE)])
        self.assertEqual(self.warnings(), [])


class Opinions(Sample):
    def printed(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            code = trellis_check.main([str(self.root), "--opinions", *args])
        return code, out.getvalue()

    def headings(self, text):
        return [line[3:] for line in text.splitlines() if line.startswith("## ")]

    def test_the_type_the_design_names(self):
        code, text = self.printed()
        self.assertEqual((code, self.headings(text)), (0, ["Static site", "Every type"]))
        self.assertIn(f"from {ARCHITECTURE}: Static site", text)
        self.assertNotIn("Prisma", text)
        self.assertIn("A row applies only where the project has that part.", text)

    def test_the_type_asked_for_whatever_the_design_says(self):
        for name in TYPES:
            with self.subTest(name):
                code, text = self.printed(name.upper())
                self.assertEqual((code, self.headings(text)), (0, [name, "Every type"]))

    def test_none_of_the_types(self):
        code, text = self.printed("none of the architecture types")
        self.assertEqual((code, self.headings(text)), (0, ["Every type"]))
        self.write({ARCHITECTURE: "# 5. Architecture\n\nNone of the architecture types.\n"})
        self.assertEqual(self.headings(self.printed()[1]), ["Every type"])

    def test_no_type_or_no_design(self):
        (self.root / ARCHITECTURE).unlink()
        self.assertEqual(self.printed(), (0, f"No architecture type in {ARCHITECTURE}.\n"))

    def test_a_type_added_to_the_good_code_page_needs_no_other_change(self):
        page = trellis_check.GOOD_CODE.read_text(encoding="utf-8")
        row = "| [Made-up type](#made-up-type) | Only for this test | Proposed |"
        page, added_rows = re.subn(r"^\|---\|---\|---\|\n", lambda m: m.group(0) + row + "\n", page, count=1, flags=re.M)
        self.assertEqual(added_rows, 1)
        page += "\n## Made-up type\n\n| Part | Trellis's way | Status |\n|---|---|---|\n| Front end | Native | Proposed |\n"
        added = self.root / "good-code.md"
        added.write_text(page, encoding="utf-8")
        with mock.patch.object(trellis_check, "GOOD_CODE", added):
            self.assertIn("| Front end | Native | Proposed |", self.printed("made-up type")[1])
            self.write({ARCHITECTURE: f"# 5. Architecture\n\n**A [made-up type]({GOOD_CODE}):** x.\n"})
            self.assertEqual(self.warnings(), [])
            self.assertEqual(self.headings(self.printed()[1]), ["Made-up type", "Every type"])
            added.write_text(page.split("\n## Made-up type")[0], encoding="utf-8")
            self.assertEqual(self.printed()[0], 2)

    def test_an_unknown_type_is_refused(self):
        self.assertEqual(self.printed("no such type"), (2, ""))


if __name__ == "__main__":
    unittest.main()
