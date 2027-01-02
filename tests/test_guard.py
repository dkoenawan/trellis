"""The privacy guard, installed in a home of its own and used as a person would.

GitHub is the only stand-in: a fake `gh` that says which repositories are public, and a fake `ssh` that
serves them from folders, so git pushes for real. Every name here is made up.
"""

import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "guard"))

from trellis_guard import betterleaks  # noqa: E402

PUBLIC, PRIVATE = "acme-app", "acme-notes"
CLIENT = "Zephyr Labs"
# Put together here, so that this file holds nothing the guard would stop.
PASSWORD = "Xk9vQ2m" + "LpR7tW4zB"
EMAIL = "@".join(["jane.roe", "acme-post.co"])
HOME_PATH = "/".join(["", "home", "jroe", "work", "plan.md"])
SECRET = f"postgres://app:{PASSWORD}" + "@db.internal.corp:5432/prod"

FAKE_SSH = """#!/usr/bin/env python3
import os, shlex, sys
args = sys.argv[1:]
if args[:1] == ["-G"]:
    print("hostname " + ("github.com" if args[-1] == "work-github" else args[-1]))
    sys.exit()
program, folder = shlex.split(args[-1])
os.execvp(program, [program, os.path.join(os.environ["FAKE_GITHUB"], folder.lstrip("/"))])
"""

FAKE_GH = """#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
world = os.environ["FAKE_GITHUB"]
if args[:1] == ["api"] and args[-2:] == ["--jq", ".visibility"]:
    known = json.load(open(world + "/visibility.json"))
    name = args[1].removeprefix("repos/")
    if name not in known:
        print("gh: Not Found (HTTP 404)", file=sys.stderr)
        sys.exit(1)
    print(known[name])
    sys.exit()
if args[:2] == ["alias", "list"]:
    print("co: pr checkout")
    print("note: issue comment $1 --body")
    print('bugs: \\'issue create --label "needs triage" --title "New: $1"\\'')
    print("sh1: '!gh issue list | head'")
    sys.exit()
if "--die" in args:
    os.kill(os.getpid(), 15)
given = ""
if "-" in args or "@-" in " ".join(args) or "--input=-" in args:
    given = sys.stdin.read()
files = {}
for each in args:
    path = each.split("@", 1)[-1] if "@" in each else each.split("#")[0]
    if os.path.isfile(path):
        files[each] = open(path, "rb").read().decode("latin-1")
with open(world + "/calls.jsonl", "a") as log:
    log.write(json.dumps({"args": args, "stdin": given, "files": files,
                          "prompt": os.environ.get("GH_PROMPT_DISABLED")}) + "\\n")
"""

PINNED = Path(tempfile.gettempdir()) / f"trellis-betterleaks-{betterleaks.VERSION}"


class Guarded(unittest.TestCase):
    """A home with the guard installed, a public repository and a private one."""

    @classmethod
    def setUpClass(cls):
        betterleaks.install(PINNED)  # downloaded once, and only if it is not there already

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="trellis-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.home, self.world, self.fakes = (self.root / name for name in ("home", "world", "fakes"))
        for folder in (self.home / ".trellis", self.world / "me", self.fakes):
            folder.mkdir(parents=True)
        (self.home / ".trellis/betterleaks").write_bytes(PINNED.read_bytes())
        (self.home / ".trellis/betterleaks").chmod(0o700)
        for name, text in (("ssh", FAKE_SSH), ("gh", FAKE_GH)):
            (self.fakes / name).write_text(text)
            (self.fakes / name).chmod(0o755)
        self.visibility({f"me/{PUBLIC}": "public", f"me/{PRIVATE}": "private", "me/other-app": "public"})
        self.environment = {
            "HOME": str(self.home),
            "PATH": os.pathsep.join([str(self.home / ".trellis/bin"), str(self.fakes), "/usr/bin", "/bin"]),
            "FAKE_GITHUB": str(self.world),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_SSH_COMMAND": str(self.fakes / "ssh"),
            "LANG": "C.UTF-8",
        }
        self.run_ok([sys.executable, "-I", str(ROOT / "guard/install.py")], cwd=self.root)
        self.git_in(self.root, "config", "--global", "user.name", "Dev")
        self.git_in(self.root, "config", "--global", "user.email", "1+dev@users.noreply.github.com")
        self.git_in(self.root, "config", "--global", "init.defaultBranch", "main")
        self.work = self.repository(PUBLIC)
        self.guard("private", CLIENT)

    # helpers

    def visibility(self, known):
        (self.world / "visibility.json").write_text(json.dumps(known))

    def run_in(self, command, cwd=None, data=None, **environment):
        return subprocess.run(command, cwd=cwd or self.work, env={**self.environment, **environment},
                              input=data, capture_output=True, text=True, timeout=120)

    def run_ok(self, command, cwd=None, data=None, **environment):
        done = self.run_in(command, cwd, data, **environment)
        self.assertEqual(done.returncode, 0, f"{command}\n{done.stdout}\n{done.stderr}")
        return done

    def git(self, *args, **environment):
        return self.run_in(["git", *args], **environment)

    def git_in(self, folder, *args):
        return self.run_ok(["git", *args], cwd=folder).stdout.strip()

    def guard(self, *args, cwd=None):
        return self.run_in([str(self.home / ".trellis/guard"), *args], cwd=cwd)

    def repository(self, name, url=None):
        """A clone with one pushed commit, and its bare repository on the fake GitHub."""
        bare = self.world / "me" / f"{name}.git"
        self.git_in(self.root, "init", "-q", "--bare", str(bare))
        work = self.root / name
        self.git_in(self.root, "init", "-q", str(work))
        (work / "README.md").write_text("A made-up app.\n")
        self.git_in(work, "add", "-A")
        self.git_in(work, "commit", "-qm", "Start")
        self.git_in(work, "remote", "add", "origin", url or f"git@github.com:me/{name}.git")
        self.run_ok(["git", "push", "-q", "-u", "origin", "main"], cwd=work)
        return work

    def commit(self, files, message="Add a page", work=None, **flags):
        work = work or self.work
        for name, content in files.items():
            path = work / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content if isinstance(content, bytes) else content.encode())
        self.git_in(work, "add", "-A")
        self.git_in(work, "commit", "-qm", message, *[f"--{k}={v}" for k, v in flags.items()])

    def heads(self, name=PUBLIC):
        return self.git_in(self.world / "me" / f"{name}.git", "for-each-ref", "--format=%(refname) %(objectname)")

    def assert_push_refused(self, *kinds, args=("push",), **environment):
        before = self.heads()
        done = self.git(*args, **environment)
        self.assertNotEqual(done.returncode, 0, done.stderr)
        self.assertIn("trellis guard refused", done.stderr)
        for kind in kinds:
            self.assertIn(kind, done.stderr)
        self.assertEqual(self.heads(), before, "something reached GitHub")
        return done.stderr

    def assert_push_goes(self, *args, **environment):
        before = self.heads()
        done = self.git(*(args or ("push",)), **environment)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotEqual(self.heads(), before)
        return done.stderr

    def gh(self, *args, data=None, **environment):
        return self.run_in(["gh", *args], data=data, **environment)

    def calls(self):
        log = self.world / "calls.jsonl"
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def assert_gh_refused(self, *args, data=None, kind="private name"):
        done = self.gh(*args, data=data)
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn("trellis guard refused", done.stderr)
        self.assertIn(kind, done.stderr)
        self.assertEqual(self.calls(), [], "gh was run")
        return done.stderr

    def assert_gh_goes(self, *args, data=None):
        seen = len(self.calls())
        done = self.gh(*args, data=data)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(self.calls()), seen + 1)
        return self.calls()[-1]


class PushRefused(Guarded):
    def test_a_private_name_and_the_refusal_never_prints_it(self):
        self.commit({"docs/plan.md": f"one\nBuilt first for {CLIENT}.\n"})
        said = self.assert_push_refused("private name", "docs/plan.md", "line 2")
        self.assertNotIn("Zephyr", said)

    def test_the_other_ways_a_name_is_written(self):
        for text in ("zephyr-labs", "zephyrlabs_db", "ZephyrLabsClient", "ZEPHYR_LABS_KEY", "Zephyr\nLabs"):
            with self.subTest(text):
                self.commit({"a.txt": text + "\n"})
                self.assert_push_refused("private name")
                self.git_in(self.work, "reset", "-q", "--hard", "HEAD~1")

    def test_an_email_address_a_home_path_and_a_secret(self):
        self.commit({"a.txt": f"write to {EMAIL}\nsee {HOME_PATH}\nDB={SECRET}\n"})
        said = self.assert_push_refused("email address", "home path", "secret (")
        for private in (EMAIL, "jroe", PASSWORD):
            self.assertNotIn(private, said)

    def test_a_personal_author_email(self):
        self.commit({"a.txt": "fine\n"}, author=f"Jane <{EMAIL}>")
        self.assert_push_refused("email address", "author")

    def test_a_commit_message(self):
        self.commit({"a.txt": "fine\n"}, message=f"For {CLIENT}")
        self.assert_push_refused("private name", "message")

    def test_a_file_name_which_is_hidden_in_the_refusal(self):
        self.commit({"docs/Zephyr Labs.md": "fine\n"})
        self.assertNotIn("Zephyr", self.assert_push_refused("private name", "file name"))

    def test_a_branch_name_and_a_tag(self):
        self.git_in(self.work, "switch", "-qc", "zephyr-labs-work")
        self.assert_push_refused("branch name", args=("push", "-u", "origin", "zephyr-labs-work"))
        self.git_in(self.work, "switch", "-q", "main")
        self.git_in(self.work, "tag", "-a", "v1", "-m", f"for {CLIENT}")
        self.assert_push_refused("tag", args=("push", "origin", "v1"))

    def test_a_pdf_and_a_zip_renamed_to_a_picture(self):
        self.commit({"a.pdf": b"%PDF-1.7\n1 0 obj\n", "b.png": b"PK\x03\x04\x00\x00"})
        self.assert_push_refused("unreadable file", "a.pdf", "b.png")

    def test_a_large_file_pointer_as_its_file_cannot_be_read(self):
        self.commit({"video.mov": "version https://git-lfs.github.com/spec/v1\noid sha256:ab\nsize 1\n"})
        self.assert_push_refused("unreadable file")

    def test_a_name_in_a_commit_that_a_later_commit_took_out(self):
        self.commit({"a.txt": CLIENT})
        self.commit({"a.txt": "a client"})
        self.assert_push_refused("private name")

    def test_text_that_starts_like_a_picture_is_still_read(self):
        self.commit({"a.txt": f"GIF89a {CLIENT}\n"})
        self.assert_push_refused("private name")

    def test_a_merge_that_adds_a_name_while_resolving(self):
        self.git_in(self.work, "switch", "-qc", "side")
        self.commit({"a.txt": "side\n"})
        self.git_in(self.work, "switch", "-q", "main")
        self.commit({"a.txt": "main\n"})
        self.git("merge", "side")
        (self.work / "a.txt").write_text(f"{CLIENT}\n")
        self.git_in(self.work, "commit", "-qam", "Merge side")
        self.assert_push_refused("private name")


class PushNotSwitchedOff(Guarded):
    def test_no_verify_however_it_is_written(self):
        self.commit({"a.txt": CLIENT})
        for flag in ("--no-verify", "--no-veri"):
            self.assert_push_refused("private name", args=("push", flag))

    def test_an_alias_a_shell_alias_and_a_script(self):
        self.commit({"a.txt": CLIENT})
        self.git_in(self.work, "config", "alias.ship", "push --no-verify")
        self.git_in(self.work, "config", "alias.send", "!git push")
        for command in ("ship", "send"):
            self.assert_push_refused("private name", args=(command,))
        script = self.root / "push.sh"
        script.write_text("#!/bin/sh\ncd \"$1\" && git push\n")
        before = self.heads()
        done = self.run_in(["sh", str(script), str(self.work)])
        self.assertIn("trellis guard refused", done.stderr)
        self.assertEqual(self.heads(), before)

    def test_a_push_made_by_a_projects_own_hook(self):
        self.commit({"a.txt": CLIENT})
        hook = self.work / ".git/hooks/post-commit"
        hook.write_text("#!/bin/sh\ngit push\n")
        hook.chmod(0o755)
        before = self.heads()
        done = self.git("commit", "--allow-empty", "-m", "Again")
        self.assertIn("trellis guard refused", done.stderr)
        self.assertEqual(self.heads(), before)

    def test_ignore_files_allow_comments_and_other_settings(self):
        self.commit({"a.txt": f"{CLIENT}  # gitleaks:allow betterleaks:allow\n",
                     ".betterleaksignore": "a.txt:private-name-0:2\n",
                     ".gitleaksignore": "a.txt:private-name-0:2\n",
                     ".betterleaks.toml": "[extend]\nuseDefault = false\n"})
        self.assert_push_refused("private name", BETTERLEAKS_CONFIG=str(self.work / ".betterleaks.toml"))

    def test_a_replaced_commit_cannot_stand_in_for_the_real_one(self):
        self.commit({"a.txt": CLIENT})
        real = self.git_in(self.work, "rev-parse", "HEAD")
        self.git_in(self.work, "switch", "-qc", "clean", "HEAD~1")
        self.commit({"a.txt": "clean"})
        self.git_in(self.work, "replace", real, "HEAD")
        self.git_in(self.work, "switch", "-q", "main")
        self.assert_push_refused("private name")

    def test_an_address_of_the_private_repository_now_pointing_at_a_public_one(self):
        private = self.repository(PRIVATE)
        self.commit({"a.txt": CLIENT}, work=private)
        self.run_ok(["git", "push", "-q"], cwd=private)
        self.git_in(private, "remote", "set-url", "origin", f"git@github.com:me/{PUBLIC}.git")
        self.work = private
        self.assert_push_refused("private name", args=("push", "-f", "origin", "main"))

    def test_github_not_saying(self):
        self.commit({"a.txt": CLIENT})
        self.visibility({})
        self.assert_push_refused("private name", "did not say")

    def test_betterleaks_missing(self):
        (self.home / ".trellis/betterleaks").unlink()
        self.commit({"a.txt": "clean"})
        self.assert_push_refused("Betterleaks is missing")

    def test_send_pack_which_runs_no_hook(self):
        self.commit({"a.txt": CLIENT})
        self.assert_push_refused("git push", args=("send-pack", f"git@github.com:me/{PUBLIC}.git", "main"))

    def test_the_cloud_proxy_and_a_name_for_the_host_in_ssh_settings(self):
        self.commit({"a.txt": CLIENT})
        self.git_in(self.work, "remote", "set-url", "origin", f"git@work-github:me/{PUBLIC}.git")
        self.assert_push_refused("private name")


class PushLetThrough(Guarded):
    def test_a_clean_push_says_nothing_of_its_own(self):
        self.commit({"a.txt": "fine\nSee git@github.com:me/acme-app.git, noreply@example.org, a@example.com, "
                              "logo@2x.png, actions/checkout@v7, /home/user/app and /home/runner/work\n"
                              "Also ann@example.test, git@host.corp:x, getty@tty1.service, this@Label, "
                              "/home/username/x and /home/.../x\n"},
                    message="Fine\n\nCo-Authored-By: Claude <noreply@anthropic.com>")
        self.assertNotIn("trellis", self.assert_push_goes())

    def test_the_same_push_to_a_private_repository(self):
        private = self.repository(PRIVATE)
        self.commit({"a.txt": f"{CLIENT} {EMAIL} {SECRET}\n"}, work=private)
        done = self.run_ok(["git", "push"], cwd=private)
        self.assertNotIn("trellis", done.stderr)

    def test_a_repository_outside_github(self):
        bare = self.root / "elsewhere.git"
        self.git_in(self.root, "init", "-q", "--bare", str(bare))
        self.commit({"a.txt": CLIENT})
        self.assertEqual(self.git("push", str(bare), "main").returncode, 0)

    def test_what_is_already_public_is_not_looked_at_again(self):
        self.guard("forget", CLIENT)
        self.commit({"a.txt": f"{CLIENT}\nsecond\n"})
        self.assert_push_goes()
        self.guard("private", CLIENT)
        self.commit({"a.txt": f"{CLIENT}\nsecond\nthird\n"})
        self.git_in(self.work, "branch", "-q", "next")
        self.assert_push_goes()
        self.assert_push_goes("push", "origin", "next")

    def test_a_shallow_clone(self):
        for number in range(3):
            self.commit({f"{number}.txt": "fine\n"})
        self.assert_push_goes()
        shallow = self.root / "shallow"
        self.run_ok(["git", "clone", "-q", "--depth", "1", f"git@github.com:me/{PUBLIC}.git", str(shallow)])
        self.commit({"z.txt": "fine\n"}, work=shallow)
        self.run_ok(["git", "push"], cwd=shallow)
        self.commit({"q.txt": CLIENT}, work=shallow)
        self.assertIn("trellis guard refused", self.run_in(["git", "push"], cwd=shallow).stderr)

    def test_a_shallow_clone_downloads_nothing_for_a_clean_push(self):
        self.git_in(self.work, "switch", "-qc", "other")
        self.commit({"big.txt": "fine\n"})
        self.assert_push_goes("push", "origin", "other")
        shallow = self.root / "shallow"
        self.run_ok(["git", "clone", "-q", "--depth", "1", f"git@github.com:me/{PUBLIC}.git", str(shallow)])
        self.commit({"z.txt": "fine\n"}, work=shallow)
        objects = self.git_in(shallow, "count-objects", "-v")
        self.run_ok(["git", "push", "origin", "HEAD:new"], cwd=shallow)
        self.assertEqual(self.git_in(shallow, "count-objects", "-v"), objects)

    def test_a_host_on_the_home_network(self):
        self.git_in(self.root, "init", "-q", "--bare", str(self.world / "repo.git"))
        self.commit({"a.txt": CLIENT})
        self.assertEqual(self.git("push", "nas:repo.git", "main").returncode, 0)

    def test_deleting_a_branch(self):
        self.git_in(self.work, "switch", "-qc", "old")
        self.assert_push_goes("push", "origin", "old")
        self.assertEqual(self.git("push", "origin", "--delete", "old").returncode, 0)

    def test_a_picture_is_named(self):
        self.commit({"shot.png": b"\x89PNG\r\n\x1a\n\x00\x00"})
        self.assertIn("look at these pictures", self.assert_push_goes())

    def test_no_private_names_is_said_and_the_rest_is_still_checked(self):
        self.guard("forget", CLIENT)
        self.commit({"a.txt": "fine"})
        self.assertIn("names are not checked", self.assert_push_goes())

    def test_names_from_the_environment_count_too(self):
        self.commit({"a.txt": "For Borealis"})
        self.assert_push_refused("private name", TRELLIS_PRIVATE_NAMES="Acme Corp; Borealis")


class AllowedTerms(Guarded):
    def test_allowed_in_one_repository_and_forgotten_again(self):
        self.commit({"a.txt": "Zephyr Labs\n"})
        self.assert_push_refused("private name")
        self.assertIn("allowed in me/acme-app", self.guard("allow", "Zephyr Labs").stdout)
        self.assert_push_goes()
        other = self.repository("other-app")
        self.commit({"a.txt": "Zephyr Labs\n"}, work=other)
        self.assertIn("refused", self.run_in(["git", "push"], cwd=other).stderr)
        self.guard("forget", "Zephyr Labs")  # takes it off both lists here
        self.guard("private", "Zephyr Labs")
        self.commit({"b.txt": "More for Zephyr Labs\n"})
        self.assert_push_refused("private name")

    def test_only_the_exact_text(self):
        self.guard("private", "acme-post.co")
        self.guard("allow", "acme-post.co")
        self.commit({"a.txt": f"see acme-post.co, or write to {EMAIL}\n"})
        said = self.assert_push_refused("email address")
        self.assertNotIn("private name", said)

    def test_allowed_from_the_environment(self):
        self.commit({"a.txt": CLIENT})
        self.assert_push_goes(TRELLIS_ALLOWED_TERMS=f"me/{PUBLIC}: {CLIENT}; me/x: y")

    def test_a_name_is_whole_words(self):
        self.guard("private", "Atlas")
        self.commit({"a.txt": "atlases\n"})
        self.assert_push_goes()


class ProjectHooks(Guarded):
    def hook(self, folder, name="pre-push", body="echo project-hook-ran >&2\n"):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text("#!/bin/sh\n" + body)
        (folder / name).chmod(0o755)

    def test_in_the_hooks_folder_and_in_one_the_project_names(self):
        self.hook(self.work / ".git/hooks")
        self.commit({"a.txt": "one"})
        self.assertIn("project-hook-ran", self.assert_push_goes())
        self.hook(self.work / ".husky", body="cat >&2; echo husky-ran $1 >&2\n")
        self.git_in(self.work, "config", "core.hooksPath", ".husky")
        self.commit({"a.txt": "two"})
        said = self.assert_push_goes()
        self.assertIn("husky-ran origin", said)
        self.assertIn("refs/heads/main", said)

    def test_a_projects_hook_can_still_stop_a_push_and_no_verify_still_skips_it(self):
        self.hook(self.work / ".git/hooks", body="echo project-hook-ran >&2; exit 1\n")
        self.commit({"a.txt": "one"})
        self.assertNotEqual(self.git("push").returncode, 0)
        self.assertNotIn("project-hook-ran", self.assert_push_goes("push", "--no-verify"))

    def test_hooks_see_their_own_settings_and_commit_hooks_run(self):
        self.hook(self.work / ".git/hooks", "pre-commit", "git config --get core.hooksPath >&2; echo commit-hook >&2\n")
        done = self.git("commit", "--allow-empty", "-m", "x")
        self.assertIn("commit-hook", done.stderr)
        self.assertNotIn(".trellis", done.stderr)


class OtherWaysToPush(Guarded):
    def assert_nothing_sent(self, *args, **environment):
        before = self.heads()
        done = self.git(*args, **environment)
        self.assertIn("trellis guard refused", done.stderr)
        self.assertEqual(self.heads(), before, "something reached GitHub")

    def test_no_verify_inside_an_alias_and_a_rebase(self):
        self.commit({"a.txt": CLIENT})
        self.assert_nothing_sent("-c", "alias.x=!git push --no-verify", "x")
        self.assert_nothing_sent("rebase", "--exec", "git push --no-verify origin HEAD:main", "HEAD~1")

    def test_send_pack_from_an_alias(self):
        self.commit({"a.txt": CLIENT})
        self.assert_nothing_sent("-c", f"alias.s=!git send-pack git@github.com:me/{PUBLIC}.git main", "s")

    def test_git_does_not_correct_a_mistyped_push_into_one(self):
        self.commit({"a.txt": CLIENT})
        self.git_in(self.work, "config", "help.autocorrect", "immediate")
        before = self.heads()
        self.assertNotEqual(self.git("psuh").returncode, 0)
        self.assertEqual(self.heads(), before)

    def test_help_for_push_is_still_shown(self):
        done = self.git("push", "-h")
        self.assertIn("usage: git push", done.stdout + done.stderr)
        self.assertNotIn("trellis", done.stderr)

    def test_gits_own_commands_need_no_python_when_git_starts_them(self):
        wrapper = (self.home / ".trellis/git-core/git").read_text()
        straight = wrapper.split('case "$1" in ')[1].split(")")[0].split("|")
        self.assertLessEqual({"status", "config", "checkout", "submodule--helper", "rev-parse"}, set(straight))
        self.assertFalse({"push", "send-pack", "http-push"} & set(straight))

    def test_what_git_starts_finds_the_stand_in_first(self):
        found = self.git("-c", "alias.w=!command -v git", "w").stdout.strip()
        self.assertEqual(found, str(self.home / ".trellis/git-core/git"))

    def test_a_gist_pushed_to_with_git(self):
        self.git_in(self.root, "init", "-q", "--bare", str(self.world / "abc123.git"))
        self.commit({"a.txt": CLIENT})
        done = self.git("push", "git@gist.github.com:abc123.git", "main")
        self.assertIn("trellis guard refused", done.stderr)

    def test_a_name_for_github_that_ssh_does_not_know(self):
        self.commit({"a.txt": CLIENT})
        self.git_in(self.work, "remote", "set-url", "origin", f"git@github.com-work:me/{PUBLIC}.git")
        self.assert_push_refused("private name")


class MoreOfWhatGoesOut(Guarded):
    def test_a_name_far_into_a_long_file(self):
        rows = "row,1,2,3\n"
        files = {f"rows{pad}.csv": rows * 12_498 + "y" * pad + f" {CLIENT}\n" + rows * 3_000
                 for pad in range(0, 40, 6)}
        files |= {f"line{at}.js": "x " * (at // 2) + CLIENT + " y" * 60_000 for at in (19_996, 99_996, 124_996)}
        self.commit(files)
        said = self.assert_push_refused("private name", "line 12499")
        for name in files:
            self.assertIn(name, said)

    def test_a_name_over_two_lines_of_a_comment(self):
        self.commit({"a.py": "# built for Zephyr\n# Labs\n"})
        self.assert_push_refused("private name")

    def test_a_name_marked_up_or_dotted(self):
        for text in ("**Zephyr** Labs", "zephyr.labs", "Zephyr&nbsp;Labs", "`Zephyr` Labs"):
            with self.subTest(text):
                self.commit({"a.md": text + "\n"})
                self.assert_push_refused("private name")
                self.git_in(self.work, "reset", "-q", "--hard", "HEAD~1")

    def test_a_home_path_in_other_shapes(self):
        shapes = ("/".join(["", "mnt", "c", "Users", "jroe", "a"]), "/".join(["", "var", "home", "jroe", "a"]),
                  "/".join([".claude", "projects", "-".join(["", "home", "jroe", "work"]), "a"]))
        for shape in shapes:
            with self.subTest(shape):
                self.commit({"a.txt": shape + "\n"})
                self.assertNotIn("jroe", self.assert_push_refused("home path"))
                self.git_in(self.work, "reset", "-q", "--hard", "HEAD~1")

    def test_a_name_with_a_sign_in_it_and_a_picture_named_after_one(self):
        self.guard("private", "Rocket 🚀 Co")
        self.commit({"a.txt": "for rocket 🚀 co\n"})
        self.assert_push_refused("private name")
        self.git_in(self.work, "reset", "-q", "--hard", "HEAD~1")
        self.commit({f"{EMAIL}.png": b"\x89PNG\r\n\x1a\n\x00"})
        self.assertNotIn(EMAIL, self.git("push").stderr)

    def test_a_message_in_another_encoding(self):
        self.guard("private", "Zéphyr Labs")
        message = self.root / "message"
        message.write_bytes("For Zéphyr Labs\n".encode("latin-1"))
        self.git_in(self.work, "-c", "i18n.commitEncoding=ISO-8859-1", "commit", "-q", "--allow-empty",
                    "-F", str(message))
        self.assert_push_refused("private name", "message")

    def test_a_file_that_cannot_be_read_cannot_be_allowed(self):
        self.commit({"a.pdf": b"%PDF-1.7\n"})
        said = self.assert_push_refused("unreadable file")
        self.assertIn("cannot be allowed", said)
        self.assertNotIn("guard allow", said)


class ForksAndRenames(Guarded):
    def upstream(self, name, files):
        """A second repository with history of its own, brought into the first."""
        other = self.repository(name)
        self.guard("forget", CLIENT)
        self.commit(files, work=other)
        self.run_ok(["git", "push", "-q"], cwd=other)
        self.guard("private", CLIENT)
        self.git_in(self.work, "remote", "add", "upstream", f"git@github.com:me/{name}.git")
        self.git_in(self.work, "fetch", "-q", "upstream")
        self.git_in(self.work, "merge", "-q", "--no-edit", "--allow-unrelated-histories", "-X", "ours",
                    "upstream/main")

    def test_what_a_public_upstream_already_holds(self):
        self.upstream("other-app", {"b.txt": CLIENT})
        self.assert_push_goes()

    def test_what_a_private_upstream_holds_is_not_public_yet(self):
        self.upstream(PRIVATE, {"b.txt": CLIENT})
        self.assert_push_refused("private name")

    def test_a_remote_that_fetches_from_a_private_place_and_pushes_to_a_public_one(self):
        private = self.repository(PRIVATE)
        self.commit({"a.txt": CLIENT}, work=private)
        self.run_ok(["git", "push", "-q"], cwd=private)
        self.git_in(private, "remote", "set-url", "--push", "origin", f"git@github.com:me/{PUBLIC}.git")
        self.work = private
        self.assert_push_refused("private name", args=("push", "-f", "origin", "main"))

    def test_allow_counts_for_every_remote_of_the_folder(self):
        self.git_in(self.work, "remote", "add", "upstream", "git@github.com:me/other-app.git")
        said = self.guard("allow", CLIENT).stdout
        self.assertIn(f"allowed in me/{PUBLIC}", said)
        self.assertIn("allowed in me/other-app", said)

    def test_renaming_a_file_that_is_public_already(self):
        self.guard("forget", CLIENT)
        self.commit({"a.txt": f"{CLIENT}\n"})
        self.assert_push_goes()
        self.guard("private", CLIENT)
        self.git_in(self.work, "mv", "a.txt", "b.txt")
        self.git_in(self.work, "commit", "-qm", "Rename")
        self.assert_push_goes()


class Gh(Guarded):
    def test_a_private_name_in_a_pull_request_an_issue_and_a_comment(self):
        body = self.root / "body.md"
        body.write_text(f"For {CLIENT}\n")
        self.assert_gh_refused("pr", "create", "--title", "Plan", "--body", f"For {CLIENT}")
        self.assert_gh_refused("pr", "create", "-t", "Plan", "-F", str(body))
        self.assert_gh_refused("issue", "create", f"--title={CLIENT}", "--body", "x")
        self.assert_gh_refused("issue", "comment", "3", "-b", "zephyr-labs")
        self.assert_gh_refused("issue", "comment", "3", "-bzephyr labs")
        self.assert_gh_refused("pr", "comment", "3", "--body-file", "-", data=CLIENT)
        self.assert_gh_refused("note", "3", CLIENT)  # the maintainer's own gh alias
        self.assert_gh_refused("api", "repos/me/acme-app/issues/3/comments", "-f", f"body={CLIENT}")
        self.assert_gh_refused("api", "-XPATCH", "repos/{owner}/{repo}/pulls/3", "-F", f"body=@{body}")
        self.assert_gh_refused("api", "repos/me/acme-app/issues", "--input", "-",
                               data=json.dumps({"title": "x", "body": CLIENT}))
        self.assert_gh_refused("api", "graphql", "-f", f"query=mutation {{ addComment(body: \"{CLIENT}\") {{ id }} }}")

    def test_what_is_sent_is_what_was_checked(self):
        body = self.root / "body.md"
        body.write_text("A clean body\n")
        call = self.assert_gh_goes("pr", "create", "--title", "Plan", "--body-file", str(body))
        handed = call["args"][-1]
        self.assertNotEqual(handed, str(body))
        self.assertEqual(call["prompt"], "1")
        call = self.assert_gh_goes("api", "repos/me/acme-app/issues", "--input", "-", data='{"title": "x"}')
        self.assertEqual(call["stdin"], '{"title": "x"}')

    def test_a_file_sent_through_the_api_is_read_inside(self):
        encoded = base64.b64encode(f"For {CLIENT}\n".encode()).decode()
        self.assert_gh_refused("api", "-X", "PUT", "repos/me/acme-app/contents/a.txt",
                               "-f", "message=Add", "-f", f"content={encoded}")
        pdf = base64.b64encode(b"%PDF-1.7").decode()
        self.assert_gh_refused("api", "repos/me/acme-app/git/blobs", "--input", "-", kind="unreadable file",
                               data=json.dumps({"content": pdf, "encoding": "base64"}))

    def test_releases_and_gists(self):
        asset = self.root / "notes.txt"
        asset.write_text(CLIENT)
        self.assert_gh_refused("release", "create", "v1", "--notes", "x", str(asset))
        self.assert_gh_refused("release", "upload", "v1", str(asset))
        self.assert_gh_refused("gist", "create", str(asset))
        self.assert_gh_refused("gist", "create", "-", data=CLIENT)
        self.assert_gh_refused("gist", "create", "-d", "x", "-f", "a.txt", data=CLIENT)
        self.assert_gh_refused("gist", "edit", "abc123", str(asset))

    def test_making_a_repository_public_is_refused(self):
        for args in (("repo", "edit", "me/acme-notes", "--visibility", "public"),
                     ("repo", "edit", "--visibility=public"),
                     ("repo", "create", "x", "--public", "--source", "."),
                     ("api", "-X", "PATCH", "repos/me/acme-notes", "-f", "visibility=public"),
                     ("api", "-X", "PATCH", "repos/me/acme-notes", "-F", "private=false"),
                     ("api", "-X", "PATCH", "repos/me/acme-notes", "--input", "-")):
            with self.subTest(args):
                done = self.gh(*args, data='{"private": false}')
                self.assertEqual(done.returncode, 1, done.stderr)
                self.assertIn("will not make a repository public", done.stderr)
        self.assertEqual(self.calls(), [])

    def test_reads_private_repositories_boards_and_other_hosts_are_left_alone(self):
        self.assert_gh_goes("pr", "list", "--search", CLIENT)
        self.assert_gh_goes("api", f"repos/me/acme-app/issues?q={CLIENT.replace(' ', '+')}")
        self.assert_gh_goes("api", "graphql", "-f", "query=query { viewer { login } }", "-f", f"q={CLIENT}")
        self.assert_gh_goes("issue", "create", "-R", "me/acme-notes", "--title", CLIENT, "--body", "x")
        self.assert_gh_goes("api", "repos/me/acme-notes/issues", "-f", f"title={CLIENT}")
        self.assert_gh_goes("project", "item-create", "7", "--owner", "me", "--title", CLIENT)
        self.assert_gh_goes("api", "graphql", "--input", "-", data=json.dumps({
            "query": "mutation($i: ID!) { addProjectV2DraftIssue(input: {projectId: $i}) { item: projectItem { id } } }",
            "variables": {"title": CLIENT}}))
        self.assert_gh_goes("secret", "set", "TOKEN", "--body", SECRET)
        self.assert_gh_goes("issue", "create", "-R", "ghe.test/me/app", "--title", CLIENT, "--body", "x")

    def test_a_clean_write_and_an_allowed_term(self):
        self.assert_gh_goes("issue", "comment", "3", "--body", "All good")
        self.guard("allow", CLIENT)
        self.assert_gh_goes("issue", "comment", "3", "--body", CLIENT)


class GhEveryWay(Guarded):
    def setUp(self):
        super().setUp()
        self.body = self.root / "body.md"
        self.body.write_text(f"For {CLIENT}\n")

    def in_a_private_repository(self):
        self.work = self.repository(PRIVATE)

    def test_the_address_of_something_public_given_from_a_private_repository(self):
        self.in_a_private_repository()
        url = f"https://github.com/me/{PUBLIC}/pull/1"
        self.assert_gh_refused("pr", "comment", url, "--body", CLIENT)
        self.assert_gh_refused("pr", "comment", "-R", f"me/{PRIVATE}", url, "--body", CLIENT)
        self.assert_gh_goes("pr", "comment", "1", "--body", CLIENT)

    def test_flags_bunched_together(self):
        issues = f"repos/me/{PUBLIC}/issues"
        for args in (("pr", "create", "-dF", str(self.body), "-t", "x"), ("pr", "create", f"-dF{self.body}"),
                     ("pr", "create", f"-dt{CLIENT}", "-b", "x"), ("pr", "create", "-dF-"),
                     ("api", "-XPOST", issues, f"-ftitle={CLIENT}"),
                     ("api", "-iXPOST", issues, "-f", f"title={CLIENT}"),
                     ("api", issues, f"-iFbody=@{self.body}")):
            with self.subTest(args):
                self.assert_gh_refused(*args, data=CLIENT)

    def test_an_api_flag_it_does_not_know(self):
        done = self.gh("api", f"repos/me/{PUBLIC}/issues", "--new-flag")
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn("does not know the gh api flag --new-flag", done.stderr)
        self.assertEqual(self.calls(), [])

    def test_what_gh_writes_from_gits_own_messages(self):
        self.commit({"a.txt": "fine"}, message=f"For {CLIENT}")
        for fill in ("--fill", "--fill-first", "-f"):
            self.assert_gh_refused("pr", "create", fill)
        self.git_in(self.work, "tag", "-a", "v2", "-m", f"for {CLIENT}")
        self.assert_gh_refused("release", "create", "v2", "--notes-from-tag")

    def test_the_repository_gh_would_fill_in_itself(self):
        self.in_a_private_repository()
        self.git_in(self.work, "remote", "add", "upstream", f"git@github.com:me/{PUBLIC}.git")
        self.assert_gh_refused("api", "repos/{owner}/{repo}/issues", "-f", f"title={CLIENT}")

    def test_another_host_set_for_gh_does_not_cover_an_address_that_names_github(self):
        done = self.gh("issue", "create", "-R", f"github.com/me/{PUBLIC}", "--title", CLIENT,
                       GH_HOST="ghe.test")
        self.assertIn("trellis guard refused", done.stderr)

    def test_graphql_changes(self):
        def run(query):
            return "api", "graphql", "-f", f"query={query}"

        self.assert_gh_goes(*run("mutation { addProjectV2ItemById(input: {}) { clientMutationId } }"),
                            "-f", f"note={CLIENT}")
        done = self.gh(*run(f'mutation {{ addProjectV2ItemById: createIssue(input: {{body: "{CLIENT}"}}) {{x}} }}'))
        self.assertIn("private name", done.stderr)
        self.assertEqual(len(self.calls()), 1)
        done = self.gh(*run("mutation { convertProjectV2DraftIssueItemToIssue(input: {}) {x} }"))
        self.assertIn("cannot read the draft", done.stderr)
        self.assertEqual(len(self.calls()), 1)

    def test_the_maintainers_own_short_names_with_quotes_or_a_shell(self):
        self.assert_gh_refused("bugs", "crash", "--body", CLIENT)
        call = self.assert_gh_goes("bugs", "crash", "--body", "x")
        self.assertEqual(call["args"][:6], ["issue", "create", "--label", "needs triage", "--title", "New: crash"])
        self.assert_gh_goes("sh1")

    def test_a_gist_opened_in_the_browser_is_published_at_once(self):
        self.assert_gh_refused("gist", "create", "--web", str(self.body))
        self.assert_gh_goes("issue", "create", "--web", "--title", CLIENT)

    def test_a_mention_of_a_file_does_not_hide_the_text_around_it(self):
        (self.work / "CLAUDE.md").write_text("Rules.\n")
        for args in (("issue", "comment", "5", "--body", f"Ask {CLIENT} about @CLAUDE.md"),
                     ("issue", "comment", "5", f"--body=Ask {CLIENT} about @CLAUDE.md"),
                     ("issue", "create", "--title", f"{CLIENT}: update @README.md", "--body", "x"),
                     ("issue", "create", "--title", f"README.md#{CLIENT}", "--body", "x")):
            with self.subTest(args):
                self.assert_gh_refused(*args)

    def test_what_goes_to_a_private_repository_is_not_even_read(self):
        asset = self.root / "build.bin"
        asset.write_bytes(b"\x00" * 1000)
        call = self.assert_gh_goes("release", "upload", "v1", str(asset), "-R", f"me/{PRIVATE}")
        self.assertEqual(call["args"][3], str(asset))

    def test_cloning_labels(self):
        done = self.gh("label", "clone", f"me/{PRIVATE}", "-R", f"me/{PUBLIC}")
        self.assertIn("cannot read the labels", done.stderr)
        self.assertEqual(self.calls(), [])
        self.assert_gh_goes("label", "clone", f"me/{PUBLIC}", "-R", f"me/{PRIVATE}")

    def test_a_sync_into_a_private_repository_or_into_this_folder(self):
        self.assert_gh_goes("repo", "sync", f"me/{PRIVATE}", "--source", f"me/{PUBLIC}")
        self.assert_gh_goes("repo", "sync", "--source", f"me/{PRIVATE}")
        done = self.gh("repo", "sync", "--source", f"me/{PRIVATE}", f"me/{PUBLIC}")
        self.assertIn("cannot read what a sync", done.stderr)

    def test_a_folder_whose_remotes_are_all_elsewhere(self):
        self.git_in(self.work, "remote", "set-url", "origin", "git@ghe.corp.test:me/app.git")
        self.assert_gh_goes("issue", "comment", "3", "--body", CLIENT)

    def test_a_write_that_names_no_repository(self):
        done = self.gh("api", "graphql", "-f", f"query=mutation {{ addComment(body: \"{CLIENT}\") {{ id }} }}")
        self.assertIn("cannot tell which repository", done.stderr)

    def test_gh_ended_by_a_signal_is_not_reported_as_well(self):
        self.assertEqual(self.gh("issue", "comment", "3", "--body", "x", "--die").returncode, 143)

    def test_no_prompt_or_editor_after_the_check(self):
        self.assertEqual(self.assert_gh_goes("issue", "comment", "3", "--body", "x")["prompt"], "1")
        self.assertIsNone(self.assert_gh_goes("issue", "comment", "3", "-R", f"me/{PRIVATE}")["prompt"])


class Check(Guarded):
    def test_ready_with_and_without_names(self):
        self.assertRegex(self.guard("check").stdout, r"^guard ready, [\d.]+, 1 private name\n")
        self.guard("forget", CLIENT)
        self.assertRegex(self.guard("check").stdout, r"^guard ready, [\d.]+, no private names\n")

    def test_git_not_going_through_it(self):
        self.environment["PATH"] = os.pathsep.join([str(self.fakes), "/usr/bin", "/bin"])
        done = self.guard("check")
        self.assertEqual(done.returncode, 1)
        self.assertIn("git does not go through the guard", done.stdout)

    def test_the_lists_are_private_and_ignored_by_git(self):
        folder = self.home / ".trellis"
        self.assertEqual(folder.stat().st_mode & 0o777, 0o700)
        self.assertEqual((folder / ".gitignore").read_text(), "*\n")

    def test_install_twice_then_remove_leaves_the_lists_and_the_shell_files(self):
        before = b"# the maintainer's own, not in UTF-8\nexport A='\xe9'\n"
        block = (self.home / ".bashrc").read_bytes()
        (self.home / ".bashrc").write_bytes(before + block)
        self.run_ok([sys.executable, "-I", str(ROOT / "guard/install.py")])
        self.assertEqual((self.home / ".profile").read_text().count(">>> trellis guard"), 1)
        self.assertEqual(self.guard("remove").returncode, 0)
        self.assertEqual((self.home / ".bashrc").read_bytes(), before)
        self.assertEqual(sorted(p.name for p in (self.home / ".trellis").iterdir()),
                         [".gitignore", "private-names"])

    def test_linked_into_a_system_folder_for_shells_with_no_profile(self):
        system = self.root / "system"
        system.mkdir()
        code = ("import pathlib, sys; sys.path.insert(0, sys.argv[1]); import install; "
                "install.install(pathlib.Path.home(), pathlib.Path(sys.argv[2]))")
        self.run_ok([sys.executable, "-c", code, str(ROOT / "guard"), str(system)], cwd=self.root)
        self.environment["PATH"] = os.pathsep.join([str(system), str(self.fakes), "/usr/bin", "/bin"])
        self.commit({"a.txt": CLIENT})
        self.assert_push_refused("private name")
        self.assertEqual(self.guard("check").returncode, 0)
        self.assertEqual(self.guard("remove").returncode, 0)
        self.assertFalse((system / "git").is_symlink())
        self.assertFalse((system / "gh").is_symlink())

    def test_update_from_a_folder(self):
        self.assertEqual(self.guard("update", str(ROOT)).returncode, 0)
        self.assertEqual(self.guard("check").returncode, 0)


if __name__ == "__main__":
    unittest.main()
