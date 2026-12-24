"""The skills' commands, templates and gate stay in step with the standard and the check."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_check import DESIGN, NAMES, ROOT, Sample, trellis_check

SKILL = ROOT / "skills/document"
TEMPLATES = SKILL / "assets/solution-design"


class Templates(Sample):
    def use_templates(self, fill=None):
        for name in NAMES:
            shutil.copy(TEMPLATES / name, self.root / DESIGN / name)
            if fill:
                path = self.root / DESIGN / name
                path.write_text(path.read_text().replace(trellis_check.MARKER, fill))

    def test_one_template_for_each_design_file(self):
        self.assertEqual(sorted(p.name for p in TEMPLATES.iterdir()), sorted(NAMES))

    def test_a_blank_template_fails_as_unfinished_and_nothing_else(self):
        self.use_templates()
        self.assertEqual(self.failed(), [(3, f"{DESIGN}/{name}") for name in sorted(NAMES)])

    def test_filled_templates_pass(self):
        self.use_templates(fill="Something real")
        self.assertEqual(self.failed(), [])


class Gate(unittest.TestCase):
    """The command the skill runs to decide whether a project is onboarded."""

    def answer(self, workflow=None):
        command = re.search(r"^grep -qsE .*$", (SKILL / "SKILL.md").read_text(), re.M).group(0)
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(["git", "init", "-q", folder], check=True)
            if workflow is not None:
                path = Path(folder) / trellis_check.WORKFLOW
                path.parent.mkdir(parents=True)
                path.write_text(workflow)
            done = subprocess.run(["bash", "-c", command], cwd=folder, capture_output=True, text=True)
            return done.stdout.strip()

    def test_the_workflow_the_docs_tell_a_project_to_add(self):
        page = (ROOT / "docs/reference/docs-check.md").read_text()
        self.assertEqual(self.answer(re.search(r"```yaml\n(name: trellis.*?)```", page, re.S).group(1)), "onboarded")

    def test_trellis_itself(self):
        self.assertEqual(self.answer((ROOT / trellis_check.WORKFLOW).read_text()), "onboarded")

    def test_the_ways_the_line_can_be_written(self):
        for uses in ('"dkoenawan/trellis/check@main"', "'dkoenawan/trellis/check@v1'", "./check # local", "./check\r"):
            with self.subTest(uses):
                self.assertEqual(self.answer(f"    steps:\n      - uses: {uses}\n"), "onboarded")
        self.assertEqual(self.answer("      # - uses: dkoenawan/trellis/check@main\n"), "not onboarded")

    def test_other_projects(self):
        self.assertEqual(self.answer(), "not onboarded")
        # Another tool called Trellis can have a workflow of the same name.
        self.assertEqual(self.answer("name: trellis\njobs:\n  deploy:\n    steps:\n      - uses: roots/setup-trellis-cli@v1\n"),
                         "not onboarded")


class Onboard(Sample):
    """The commands the onboard skill runs."""

    SKILL = ROOT / "skills/onboard/SKILL.md"

    def block(self, contains, skill=None):
        blocks = re.findall(r"^```bash\n(.*?)^```$", (skill or self.SKILL).read_text(), re.M | re.S)
        found = [b for b in blocks if contains in b]
        self.assertEqual(len(found), 1, contains)
        return found[0]

    def run_block(self, script):
        done = subprocess.run(["bash", "-c", script], cwd=self.root, capture_output=True, text=True,
                              env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(ROOT)})
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_it_asks_the_same_question_about_being_onboarded_as_document(self):
        line = re.compile(r"^grep -qsE .*$", re.M)
        self.assertEqual(line.search(self.SKILL.read_text()).group(0), line.search((SKILL / "SKILL.md").read_text()).group(0))

    def test_it_maps_with_the_same_tool_as_document(self):
        tool = re.compile(r"^if command -v graphify .*$", re.M)
        self.assertEqual(tool.search(self.SKILL.read_text()).group(0), tool.search((SKILL / "SKILL.md").read_text()).group(0))

    def test_the_workflow_it_adds_is_the_documented_one_and_is_never_overwritten(self):
        script = self.block("> .github/workflows/trellis.yml")
        self.run_block(script)
        written = (self.root / trellis_check.WORKFLOW).read_text()
        page = (ROOT / "docs/reference/docs-check.md").read_text()
        self.assertEqual(written, re.search(r"```yaml\n(name: trellis.*?)```", page, re.S).group(1))
        self.write({trellis_check.WORKFLOW: "name: something else\n"})
        subprocess.run(["bash", "-c", script], cwd=self.root, capture_output=True, env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(ROOT)})
        self.assertEqual((self.root / trellis_check.WORKFLOW).read_text(), "name: something else\n")

    def test_the_lines_for_claude_are_added_once(self):
        self.write({"CLAUDE.md": "# acme-app\n"})
        script = self.block(">> CLAUDE.md")
        self.run_block(script)
        self.run_block(script)
        text = (self.root / "CLAUDE.md").read_text()
        self.assertEqual(text.count("trellis:document"), 1)
        self.assertTrue(text.startswith("# acme-app\n\n## Docs\n"))
        self.assertEqual(self.failed(), [])

    def test_it_lists_every_gap_the_check_would_fail(self):
        listed = self.run_block(self.block('grep -n "Not agreed yet"'))
        for name in NAMES:
            self.assertIn(f"{name}:", listed)

    def test_a_new_session_reads_the_rounds_that_were_saved(self):
        self.git("init", "-q")
        self.run_block(self.block("cat > \"$(git rev-parse --git-path"))
        saved = self.block("git branch --show-current").splitlines()[-1]
        self.assertRegex(self.run_block(saved + "\n"), r"^## Round 1\n\(the whole message")
        self.assertNotIn("## Answers", self.run_block(saved + "\n"))
        self.run_block(self.block("cat >> \"$(git rev-parse --git-path"))
        headings = re.findall(r"^## .*$", self.run_block(saved + "\n"), re.M)
        self.assertEqual(headings, ["## Round 1", "## Answers 1"])
        self.assertNotIn("trellis-onboard", subprocess.run(["git", "-C", str(self.root), "status", "--porcelain"], capture_output=True, text=True).stdout)
        self.run_block(self.block('rm -f "$(git rev-parse --git-path'))
        self.assertEqual(self.run_block(saved + " || true\n"), "")

    def test_it_counts_only_the_words_a_reader_sees(self):
        self.write({f"{DESIGN}/{name}": "" for name in NAMES})
        self.write({f"{DESIGN}/01-about.md": "# One two\n\n| three | four |\n|---|:--:|\n| **five** | [six](https://a.b/c d) |\n"
                                             '<img alt="not seen" src="x.svg">\n\n- **seven**, `eight`\n',
                    f"{DESIGN}/08-decisions.md": "decisions are not counted\n"})
        self.assertEqual(self.run_block(self.block("| wc -w")).strip(), "9")

    def test_it_reads_the_merge_rule_back(self):
        after = self.block("rulesets").split("\nEOT\n")[1]
        find, read = re.findall(r"--jq '([^']*)'", after)
        rules = [{"id": 1, "name": "other"}, {"id": 2, "name": "trellis-docs"}]
        rule = {"enforcement": "active", "rules": [{"type": "deletion"}, {"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": "docs"}]}}]}
        for filtered, sample, printed in ((find, rules, "2\n"), (read, rule, "active\ndocs\n")):
            done = subprocess.run(["jq", "-r", filtered], input=json.dumps(sample), capture_output=True, text=True)
            self.assertEqual(done.stdout, printed, done.stderr)

    def test_an_open_pull_request_is_looked_for_before_a_branch(self):
        text = (ROOT / "skills/onboard/SKILL.md").read_text()
        self.assertLess(text.index("- **An open pull request is titled"), text.index("- **A `trellis-onboard` branch is listed"))

    def test_the_merge_rule_it_sends_is_json(self):
        script = self.block("rulesets")
        body = json.loads(script.split("<<'EOT'\n")[1].split("\nEOT")[0])
        self.assertEqual(body["rules"][0]["parameters"]["required_status_checks"], [{"context": "docs"}])


class Evals(unittest.TestCase):
    """The tasks run before a release. Running them calls a model, so only their setup is tested here."""

    def test_each_case_builds_its_repository_and_has_graders(self):
        cases = sorted(p.parent for p in (ROOT / "evals").glob("*/case.yaml"))
        self.assertEqual(len(cases), 5)
        for case in cases:
            with self.subTest(case.name), tempfile.TemporaryDirectory() as folder:
                self.assertIn(f"name: {case.name}\n", (case / "case.yaml").read_text())
                self.assertTrue(list((case / "graders").glob("*.md")))
                subprocess.run(["bash", str(case / "fixture.sh")], cwd=folder, check=True, capture_output=True,
                               env={**os.environ, "HOME": folder})
                status = subprocess.run(["git", "-C", folder, "status", "--porcelain"], capture_output=True, text=True)
                self.assertEqual(status.stdout, "")


class Manifests(unittest.TestCase):
    def test_the_repository_is_the_plugin_and_carries_a_version(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual([(p["name"], p["source"]) for p in market["plugins"]], [(plugin["name"], "./")])
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
