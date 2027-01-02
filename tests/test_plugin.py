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


class ArchitectureSteps(Sample):
    """The commands that put the types and the agreed type's opinions in front of the model."""

    DOCUMENT = SKILL / "SKILL.md"
    ONBOARD = ROOT / "skills/onboard/SKILL.md"
    DESIGN_SKILL = ROOT / "skills/design/SKILL.md"

    def run_line(self, skill, command, **swap):
        """Run a command the skill writes on a line of its own."""
        self.assertIn(f"\n{command}\n", skill.read_text())
        for old, new in swap.items():
            command = command.replace(old, new)
        done = subprocess.run(["bash", "-c", command], cwd=self.root, capture_output=True, text=True,
                              env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(ROOT)})
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_both_skills_print_every_type(self):
        for skill in (self.DOCUMENT, self.ONBOARD):
            printed = self.run_line(skill, 'cat "${CLAUDE_PLUGIN_ROOT}/docs/reference/good-code.md"')
            for name in trellis_check.type_names():
                self.assertIn(f"## {name}\n", printed)

    def test_no_skill_template_or_check_counts_the_types(self):
        files = [*ROOT.glob("skills/**/*.md"), *ROOT.glob("check/*.py"), ROOT / "docs/reference/good-code.md",
                 ROOT / "docs/reference/docs-check.md", ROOT / "docs/reference/solution-design-standard.md",
                 ROOT / "docs/how-to/choose-the-architecture.md"]
        count = re.compile(r"(none of the|one of) (four|4)\b|\b(four|4) (architecture )?types\b", re.I)
        self.assertEqual([str(f) for f in files if count.search(f.read_text())], [])

    def test_both_skills_print_the_agreed_types_opinions(self):
        command = 'python3 "${CLAUDE_PLUGIN_ROOT}/check/trellis_check.py" . --opinions "TYPE"'
        for skill in (self.DOCUMENT, self.ONBOARD):
            self.assertIn("## Knowledge vault", self.run_line(skill, command, TYPE="knowledge vault"))

    def test_document_prints_the_projects_opinions_before_writing(self):
        command = 'python3 "${CLAUDE_PLUGIN_ROOT}/check/trellis_check.py" . --opinions'
        text = self.DOCUMENT.read_text()
        self.assertLess(text.index(f"\n{command}\n"), text.index("## 5. Write"))
        self.assertIn("This project's type", self.run_line(self.DOCUMENT, command))

    def test_each_opinions_command_has_a_block_to_itself(self):
        """A command joined to others can be refused as a whole, and the opinions are then never printed."""
        for skill in (self.DOCUMENT, self.ONBOARD, self.DESIGN_SKILL):
            blocks = re.findall(r"^ *```bash\n(.*?)^ *```$", skill.read_text(), re.M | re.S)
            found = [b.strip().splitlines() for b in blocks if "--opinions" in b]
            self.assertTrue(found)
            self.assertEqual([len(lines) for lines in found], [1] * len(found))

    def test_an_everyday_change_reads_the_type_without_github(self):
        everyday = self.DOCUMENT.read_text().split("## 3. The architecture type")[1].split("\n### ")[0]
        self.assertIn('trellis_check.py" . --opinions\n', everyday)
        self.assertNotIn("gh api", everyday)
        self.assertIn("always [go by the issue](#when-this-pull-request-moves-the-code)", everyday)

    def test_a_waiting_types_opinions_are_printed_before_it_is_written(self):
        step = self.DOCUMENT.read_text().split("### When this pull request moves the code")[1].split("\n### ")[0]
        command = '--opinions "TYPE"\n'
        self.assertLess(step.index("gh api --paginate"), step.index(command))
        self.assertLess(step.index("**If there is such an issue, always run this next,**"), step.index(command))
        self.assertLess(step.index(command), step.index("write that type into the design"))

    def test_the_waiting_type_is_taken_only_from_a_writers_issue(self):
        filtered = re.search(r"^gh api --paginate .* --jq '(.*)'$", self.DOCUMENT.read_text(), re.M).group(1)
        issue = {"number": 7, "title": "Architecture type", "body": "Type: Static site", "author_association": "OWNER"}
        others = [{**issue, "number": 8, "author_association": "NONE"}, {**issue, "number": 9, "title": "Architecture types"},
                  {**issue, "number": 10, "pull_request": {}}]
        done = subprocess.run(["jq", "-r", filtered], input=json.dumps([issue, *others]), capture_output=True, text=True)
        self.assertEqual(done.stdout, "#7\nType: Static site\n", done.stderr)

    def test_only_a_writers_pull_request_for_the_type_is_changed(self):
        filtered = re.search(r"^gh api --paginate \S*pulls\S* --jq '(.*)'$", self.DOCUMENT.read_text(), re.M).group(1)
        pull = {"title": "Architecture type", "html_url": "u/7", "head": {"ref": "type"}, "author_association": "OWNER"}
        others = [{**pull, "html_url": "u/8", "author_association": "NONE"}, {**pull, "html_url": "u/9", "title": "Add a page"}]
        done = subprocess.run(["jq", "-r", filtered], input=json.dumps([pull, *others]), capture_output=True, text=True)
        self.assertEqual(done.stdout, "u/7 type\n", done.stderr)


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


class Design(Sample):
    """The design skill keeps the agreed gates, and its commands match the other skills'."""

    SKILL = ROOT / "skills/design/SKILL.md"

    def test_it_runs_the_same_commands_as_document(self):
        document = (ROOT / "skills/document/SKILL.md").read_text()
        for line in (r"^grep -qsE .*$", r"^if command -v graphify .*$"):
            with self.subTest(line):
                pattern = re.compile(line, re.M)
                self.assertEqual(pattern.search(self.SKILL.read_text()).group(0), pattern.search(document).group(0))

    def test_it_prints_the_projects_opinions_and_never_picks_a_type(self):
        text = self.SKILL.read_text()
        command = 'python3 "${CLAUDE_PLUGIN_ROOT}/check/trellis_check.py" . --opinions'
        self.assertIn(f"\n{command}\n", text)
        self.assertLess(text.index(f"\n{command}\n"), text.index("## 4. The problem first"))
        self.assertIn("**Never choose or change the type.**", text)

    def test_saving_changes_only_the_brief_of_a_freshly_read_body(self):
        text = self.SKILL.read_text()
        self.assertLess(text.index("--jq .visibility"), text.index("## 4. The problem first"))
        save = text.split("## Save on the issue")[1]
        self.assertNotIn("body=@FOLDER/brief.md", save)
        self.assertLess(save.index("> FOLDER/body.md"), save.index("-F body=@FOLDER/body.md"))

    def test_its_folder_stays_after_the_session(self):
        text = self.SKILL.read_text()
        command = "mkdir -p ~/trellis-designs/REPO/FEATURE && echo ~/trellis-designs/REPO/FEATURE"
        self.assertIn(f"\n{command}\n", text)
        self.assertLess(text.index("gh api repos/REPOSITORY/issues/NUMBER"), text.index(command))
        self.assertLess(text.index(command), text.index("## 3. Read"))

    def test_a_change_of_mind_reopens_then_reviews_then_asks(self):
        steps = self.SKILL.read_text().split("## 10. A change of mind")[1].split("\n## ")[0]
        order = [steps.index(words) for words in ("in a [save]", "start one fresh subagent", "ask for the yes")]
        self.assertEqual(order, sorted(order))

    def test_a_level_is_reviewed_once_unless_it_changes(self):
        step = self.SKILL.read_text().split("## 7. Argue against it")[1].split("\n## ")[0]
        self.assertIn("**One review for each level,", step)
        self.assertIn("`FOLDER/reviewed.md`", step)
        self.assertNotIn("start one again on what changed", step)

    def test_the_number_of_approvals_is_set_in_one_place(self):
        self.assertEqual(len(re.findall(r"\*\*Approvals: (two|one)\.\*\*", self.SKILL.read_text())), 1)

    def test_the_brief_has_its_labels_in_order(self):
        brief = re.search(r"^```markdown\n(## Brief\n.*?)^```$", self.SKILL.read_text(), re.M | re.S).group(1)
        self.assertEqual(re.findall(r"^\*\*([^*:]+):?\*\*", brief, re.M), [
            "High level", "Low level", "Problem", "You can", "Capability", "Needs", "How it works", "You decided",
            "What if", "Core changes", "Exact shape", "Done when", "Proof", "Left out", "Docs to change", "Design page"])

    def test_onboarding_and_design_share_the_grilling_text(self):
        shared = "skills/onboard/references/grilling.md"
        self.assertIn("## Grilling", (ROOT / shared).read_text())
        for skill in ("design", "onboard"):
            self.assertIn(f'cat "${{CLAUDE_PLUGIN_ROOT}}/{shared}"', (ROOT / f"skills/{skill}/SKILL.md").read_text())

    def test_the_files_it_names_are_there(self):
        text = self.SKILL.read_text()
        named = re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text)
        for name in named:
            self.assertTrue((ROOT / name).is_file(), name)
        for target in re.findall(r"\]\(([\w./-]+\.md)\)", text):
            self.assertTrue((self.SKILL.parent / target).is_file(), target)

    def test_every_type_says_what_its_design_shows(self):
        for name in trellis_check.type_names():
            with self.subTest(name):
                printed = trellis_check.opinions(self.root, name)
                self.assertIn("**High level:**", printed)
                self.assertIn("**Low level,**", printed)


class Guard(unittest.TestCase):
    """Each skill that writes to a public repository is sent to the guard rule first."""

    RULE = "skills/build/references/guard.md"

    def test_the_four_skills_name_the_rule(self):
        for skill in ("onboard", "document", "design", "build"):
            with self.subTest(skill):
                self.assertIn("${CLAUDE_PLUGIN_ROOT}/" + self.RULE, (ROOT / f"skills/{skill}/SKILL.md").read_text())

    def test_the_rule_checks_installs_and_allows_with_commands_that_are_there(self):
        rule = (ROOT / self.RULE).read_text()
        self.assertIn("\n~/.trellis/guard check\n", rule)
        self.assertTrue((ROOT / re.search(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", rule).group(1)).is_file())
        for command in ("private", "allow", "forget", "update", "remove"):
            self.assertIn(f"`{command}", rule)


class Build(unittest.TestCase):
    """The build skill keeps the agreed steps and stays short."""

    SKILL = ROOT / "skills/build/SKILL.md"
    LIST = ROOT / "skills/build/references/general-list.md"

    def step(self, number):
        return self.SKILL.read_text().split(f"\n## {number}. ")[1].split("\n## ")[0]

    def test_it_stays_under_its_word_limit_without_the_copied_list(self):
        self.assertLess(len(self.SKILL.read_text().split()), 1500)

    def test_it_asks_the_same_question_about_being_onboarded_as_document(self):
        line = re.compile(r"^grep -qsE .*$", re.M)
        self.assertEqual(line.search(self.SKILL.read_text()).group(0),
                         line.search((ROOT / "skills/document/SKILL.md").read_text()).group(0))

    def test_the_files_it_names_are_there(self):
        text = self.SKILL.read_text()
        named = re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text)
        self.assertIn("skills/build/references/general-list.md", named)
        for name in named:
            self.assertTrue((ROOT / name).is_file(), name)

    def test_the_general_list_keeps_the_twelve_smells_and_its_credit(self):
        text = self.LIST.read_text()
        smells = text.split("## Code smells")[1]
        self.assertEqual(len(re.findall(r"^\| \*\*", smells, re.M)), 12)
        self.assertIn("by Matt Pocock", text)
        self.assertIn("general-list.md", (ROOT / "THIRD_PARTY_NOTICES.md").read_text())

    def test_the_card_moves_before_any_branch_and_the_mark_after_it(self):
        text = self.SKILL.read_text()
        self.assertLess(text.index("**No card, no build:**"), text.index("git switch --no-track -c BRANCH origin/MAIN"))
        hand_over = self.step(8)
        self.assertLess(hand_over.index("**In review**"), hand_over.index("gh pr ready PULL"))
        self.assertIn("Finished, waiting only for its card", hand_over)

    def test_the_review_comes_before_the_run_that_proves_it(self):
        text = self.SKILL.read_text()
        self.assertLess(text.index("## 6. Argue against it"), text.index("## 7. Run it for real"))

    def test_what_the_run_or_the_review_starts_is_stopped(self):
        run = self.step(7)
        self.assertIn("**Stop what you started,** even when cut short, and nothing else.", run)
        self.assertIn("Use a free port, and see it free again after", run)
        self.assertIn("stop what you start", self.step(6))

    def test_privacy_is_read_before_a_push_to_a_public_repository(self):
        self.assertIn("Before every push and every write to GitHub", self.step(5))
        self.assertIn('cat "${CLAUDE_PLUGIN_ROOT}/docs/explanation/privacy.md"', self.step(5))

    def test_only_the_repositorys_own_build_and_fix_branches_count(self):
        command = re.search(r"^gh api --paginate \S*pulls\S* --jq '(.*)'$", self.SKILL.read_text(), re.M).group(1)
        def pull(ref, repo="Acme/App", state="open", merged=None, draft=False, into="main"):
            return {"head": {"ref": ref, "repo": repo and {"full_name": repo}}, "base": {"ref": into}, "state": state,
                    "merged_at": merged, "draft": draft, "html_url": "u"}
        pulls = [pull("build/1-a", draft=True), pull("fix/2-b"),
                 pull("build/3-c", state="closed", merged="2026-01-01", into="build/1-a"),
                 pull("build/4-d", state="closed"), pull("build/5-fork", repo="stranger/app"),
                 pull("build/6-gone", repo=None), pull("build/design-skill"), pull("feat/7-x")]
        done = subprocess.run(["jq", "-r", command.replace("REPOSITORY", "acme/app")], input=json.dumps(pulls),
                              capture_output=True, text=True)
        # A merge into another pull request's branch shows where it went.
        self.assertEqual(done.stdout.splitlines(), ["build/1-a into main: draft u", "fix/2-b into main: ready u",
                                                    "build/3-c into build/1-a: merged u",
                                                    "build/4-d into main: closed u"], done.stderr)

    def test_only_a_writers_comment_sends_it_back_with_its_line_and_date(self):
        command = re.search(r"--jq '(\.\[\] \| select\(\.author_association.*?)'; done$", self.SKILL.read_text(), re.M).group(1)

        def said(who, **more):
            return {"author_association": who, "body": who, "created_at": "2026-01-01T00:00:00Z", **more}

        comments = [said("OWNER", path="src/a.py", line=None, original_line=7), said("MEMBER", state="APPROVED", submitted_at="d"),
                    said("COLLABORATOR"), said("NONE"), said("CONTRIBUTOR")]
        done = subprocess.run(["jq", "-r", command], input=json.dumps(comments), capture_output=True, text=True)
        self.assertEqual([line.split() for line in done.stdout.splitlines()],
                         [["2026-01-01T00:00:00Z", "src/a.py", "7", "OWNER"], ["d", "APPROVED", "MEMBER"],
                          ["2026-01-01T00:00:00Z", "COLLABORATOR"]], done.stderr)

    def test_the_first_push_cannot_land_on_the_default_branch(self):
        """A branch made from origin/main tracks it, and a plain push could then go there."""
        command = re.search(r"^git fetch origin && git switch --no-track -c BRANCH origin/MAIN$", self.SKILL.read_text(), re.M)
        with tempfile.TemporaryDirectory() as folder:
            def git(*args, at="work"):
                return subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@example.com", "-c",
                                       "commit.gpgsign=false", "-c", "init.defaultBranch=main", "-c",
                                       "push.default=upstream", *args], cwd=Path(folder) / at, capture_output=True, text=True)

            git("init", "-q", "--bare", "origin.git", at=".")
            git("clone", "-q", "origin.git", "work", at=".")
            git("commit", "-q", "--allow-empty", "-m", "start")
            git("push", "-q", "origin", "HEAD:main")
            line = command.group(0).replace("BRANCH", "build/1-a").replace("MAIN", "main")
            self.assertEqual(subprocess.run(["bash", "-c", line], cwd=Path(folder) / "work", capture_output=True).returncode, 0)
            self.assertNotEqual(git("rev-parse", "--abbrev-ref", "build/1-a@{upstream}").returncode, 0)
        self.assertIn("`git push -u origin BRANCH`", self.SKILL.read_text())

    def test_design_hands_over_to_it(self):
        design = (ROOT / "skills/design/SKILL.md").read_text()
        self.assertIn("A yes starts the build.", design.split("## 8. Ask for the yes")[1].split("\n## ")[0])
        self.assertIn("`trellis:build`", design.split("\n## End")[1].split("\n## ")[0])
        self.assertNotIn("This skill does not build", design)


@unittest.skipUnless(shutil.which("node"), "needs Node")
class Processes(unittest.TestCase):
    """The BPMN script's checks, with nothing downloaded and no browser: `true` stands in for Chrome."""

    SCRIPT = ROOT / "skills/document/scripts/bpmn.mjs"

    def draw(self, source):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.json"
            path.write_text(source if isinstance(source, str) else json.dumps(source))
            done = subprocess.run(["node", str(self.SCRIPT), str(path), str(Path(folder) / "p")], capture_output=True,
                                  text=True, env={**os.environ, "BPMN_JS": os.devnull, "CHROME": shutil.which("true")})
            self.assertEqual(done.returncode, 1)
            return done.stderr

    def example(self):
        tools = (ROOT / "skills/document/references/tools.md").read_text()
        return json.loads(re.search(r"^```json\n(.*?)^```$", tools, re.M | re.S).group(1))

    def test_the_documented_example_and_every_process_drawing_reach_the_browser(self):
        sources = [self.example()]
        sources += [json.loads(p.read_text()) for p in ROOT.glob("docs/**/drawings/*.json")
                    if json.loads(p.read_text()).get("diagram_type") == "process"]
        self.assertGreater(len(sources), 1)
        for source in sources:
            with self.subTest(source["title"]):
                self.assertIn("Chrome drew nothing", self.draw(source))

    def test_a_mistake_is_named(self):
        def broken(change):
            source = self.example()
            change(source)
            return self.draw(source)

        self.assertIn('there is no lane "desk"', broken(lambda p: p["steps"][0].update(lane="desk")))
        self.assertIn('there is no step "gone"', broken(lambda p: p["flows"].append(["ask", "gone"])))
        self.assertIn("already has a step", broken(lambda p: p["steps"][2].update(col=1)))
        in_the_way = {"id": "wait", "lane": "member", "col": 1, "kind": "task", "label": "Wait"}
        self.assertIn('crosses "wait"', broken(lambda p: p["steps"].append(in_the_way)))
        self.assertIn("Draw it with Archify", broken(lambda p: p.update(diagram_type="architecture")))
        self.assertIn('"label" is missing', broken(lambda p: p["steps"][0].pop("label")))
        self.assertIn("shorten the label", broken(lambda p: p["steps"][0].update(label="word " * 12)))
        self.assertIn("would share one line", broken(lambda p: p["flows"].append(["lend", "free"])))

    def test_each_process_picture_keeps_its_credit(self):
        for source in ROOT.glob("docs/**/drawings/*.json"):
            if json.loads(source.read_text()).get("diagram_type") == "process":
                for theme in ("light", "dark"):
                    self.assertIn("Drawn with bpmn.io", source.with_name(f"{source.stem}-{theme}.svg").read_text())


class Evals(unittest.TestCase):
    """The tasks run before a release. Running them calls a model, so only their setup is tested here."""

    def test_each_case_builds_its_repository_and_has_graders(self):
        cases = sorted(p.parent for p in (ROOT / "evals").glob("*/case.yaml"))
        self.assertEqual(len(cases), 7)
        for case in cases:
            with self.subTest(case.name), tempfile.TemporaryDirectory() as folder:
                self.assertIn(f"name: {case.name}\n", (case / "case.yaml").read_text())
                self.assertTrue(list((case / "graders").glob("*.md")))
                subprocess.run(["bash", str(case / "fixture.sh")], cwd=folder, check=True, capture_output=True,
                               env={**os.environ, "HOME": folder})
                status = subprocess.run(["git", "-C", folder, "status", "--porcelain"], capture_output=True, text=True)
                self.assertEqual(status.stdout, "")


class Repository(unittest.TestCase):
    """A shell can be in another repository by the time it writes to GitHub, such as a home folder under git."""

    def test_no_skill_lets_the_current_folder_name_the_repository(self):
        for path in sorted(ROOT.glob("skills/**/*.md")):
            with self.subTest(str(path.relative_to(ROOT))):
                self.assertNotRegex(path.read_text(), r"\{owner\}|\{repo\}|:owner/:repo")

    def test_the_repository_is_named_before_it_is_used(self):
        for skill in ("design", "document"):
            text = (ROOT / f"skills/{skill}/SKILL.md").read_text()
            with self.subTest(skill):
                self.assertLess(text.index("git remote get-url origin"), text.index("repos/REPOSITORY"))
        self.assertIn("**Settle `OWNER/REPO` once,", (ROOT / "skills/board/SKILL.md").read_text())


class Headers(unittest.TestCase):
    # One line for each key. YAML reads " #" in a plain value as a comment and ": " as a new key,
    # and a second line can hide either.
    LINE = r"""^[\w-]+: ('([^']|'')*'|(?![-?"'\[\]{}>|&*!%@`#,\s])((?!\s#|:(\s|$)).)+)$"""

    def test_no_skill_header_is_cut_off_or_broken_as_yaml(self):
        rule = "write each header line as key: value, on one line, and put the value in single quotes if it has ' #' or ': '"
        for path in sorted(ROOT.glob("skills/*/SKILL.md")):
            for line in path.read_text().split("---\n")[1].splitlines():
                with self.subTest(skill=path.parent.name, line=line[:30]):
                    self.assertRegex(line, self.LINE, rule)


class Manifests(unittest.TestCase):
    def test_the_repository_is_the_plugin_and_carries_a_version(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual([(p["name"], p["source"]) for p in market["plugins"]], [(plugin["name"], "./")])
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
