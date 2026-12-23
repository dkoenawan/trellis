"""The skill's templates and its gate stay in step with the standard and the check."""

import json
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


class Manifests(unittest.TestCase):
    def test_the_repository_is_the_plugin_and_carries_a_version(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual([(p["name"], p["source"]) for p in market["plugins"]], [(plugin["name"], "./")])
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
