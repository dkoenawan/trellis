"""The board script, run against a stand-in for GitHub, and the skills that call it."""

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from test_check import ROOT

sys.path.insert(0, str(ROOT / "board"))
import trellis_board  # noqa: E402

SCRIPT = ROOT / "board/trellis_board.py"


class GitHub:
    """Enough of GitHub for one repository: its issues, its owner's boards and their cards."""

    def __init__(self, visibility="PUBLIC"):
        self.visibility = visibility
        self.boards = {}
        self.issues = {}
        self.ids = 0
        self.writes = []
        self.refuse = None  # a mutation GitHub turns down

    def new_id(self):
        self.ids += 1
        return f"id{self.ids}"

    def issue(self, number, state="OPEN"):
        self.issues[number] = {"id": f"issue{number}", "number": number, "title": f"Issue {number}", "state": state}

    def board(self, number, title, columns, linked=True, public=False):
        self.boards[number] = {
            "id": f"board{number}", "number": number, "title": title, "public": public, "linked": linked,
            "url": f"https://github.com/users/someone/projects/{number}", "cards": {}, "others": [],
            "views": ["TABLE_LAYOUT"], "item_closed": True,
            "options": [{"id": self.new_id(), "name": c, "color": "GRAY", "description": ""} for c in columns]}
        return self.boards[number]

    def card(self, board, number, column=None, archived=False):
        option = next((o["id"] for o in board["options"] if o["name"] == column), None)
        board["cards"][number] = {"id": f"card-{board['number']}-{number}", "option": option, "archived": archived}

    def column(self, board, number):
        return self.name_of(board, board["cards"][number]["option"])

    def name_of(self, board, option):
        return next((o["name"] for o in board["options"] if o["id"] == option), None)

    def as_board(self, board):
        return {"id": board["id"], "number": board["number"], "title": board["title"], "url": board["url"],
                "closed": False, "public": board["public"], "owner": {"login": "someone"},
                "repositories": {"nodes": [{"nameWithOwner": name} for name in
                                           board["others"] + (["someone/acme-app"] if board["linked"] else [])]}}

    def as_card(self, board, number):
        card = board["cards"][number]
        name = self.name_of(board, card["option"])
        return {"id": card["id"], "fullDatabaseId": "7", "isArchived": card["archived"], "project": {"id": board["id"]},
                "fieldValueByName": {"name": name} if name else None}

    def as_issue(self, number):
        cards = [self.as_card(b, number) for b in self.boards.values() if number in b["cards"]]
        return {**self.issues[number], "projectItems": {"nodes": cards}}

    def find_card(self, card_id):
        return next((b, n) for b in self.boards.values() for n, c in b["cards"].items() if c["id"] == card_id)

    @staticmethod
    def page(nodes):
        return {"nodes": nodes, "pageInfo": {"hasNextPage": False, "endCursor": None}}

    def answer(self, query, v):
        by_id = {b["id"]: b for b in self.boards.values()}
        if query.startswith("mutation"):
            self.writes.append(re.search(r"\{(\w+)\(", query).group(1))
        if "createProjectV2(" in query:
            board = self.board(9, v["title"], ["Todo", "In Progress", "Done"])
            return {"createProjectV2": {"projectV2": self.as_board(board)}}
        if "workflows(first" in query:
            board = by_id[v["id"]]
            return {"node": {"items": {"totalCount": len(board["cards"])},
                             "views": {"nodes": [{"layout": layout} for layout in board["views"]]},
                             "workflows": {"nodes": [{"name": "Item closed", "enabled": board["item_closed"]}]}}}
        if "linkProjectV2ToRepository" in query:
            by_id[v["board"]]["linked"] = True
            return {"linkProjectV2ToRepository": {}}
        if "updateProjectV2Field(" in query:
            board = next(b for b in self.boards.values() if f"field-{b['id']}" == v["field"])
            board["options"] = [{**o, "id": o.get("id") or self.new_id()} for o in v["options"]]
            kept = {o["id"] for o in board["options"]}
            for card in board["cards"].values():  # GitHub empties the cards of an option it was not given back.
                card["option"] = card["option"] if card["option"] in kept else None
            return {"updateProjectV2Field": {}}
        if "addProjectV2ItemById" in query:
            board, number = by_id[v["board"]], int(v["issue"].removeprefix("issue"))
            if number not in board["cards"]:
                self.card(board, number)
            return {"addProjectV2ItemById": {"item": self.as_card(board, number)}}
        if "updateProjectV2ItemFieldValue" in query:
            board, number = self.find_card(v["card"])
            board["cards"][number]["option"] = v["option"]
            return {"updateProjectV2ItemFieldValue": {}}
        if "unarchiveProjectV2Item" in query:
            board, number = self.find_card(v["card"])
            board["cards"][number]["archived"] = False
            return {"unarchiveProjectV2Item": {}}
        if "repositoryOwner(" in query:
            return {"repositoryOwner": {"projectsV2": self.page([self.as_board(b) for b in self.boards.values()])}}
        if 'field(name:"Status")' in query:
            board = by_id[v["id"]]
            return {"node": {"field": {"id": f"field-{board['id']}", "options": board["options"]}}}
        if "issues(first" in query:
            return {"repository": {"issues": self.page(
                [self.as_issue(n) for n, i in sorted(self.issues.items()) if i["state"] == "OPEN"])}}
        if "issue(number" in query:
            return {"repository": {"issue": self.as_issue(v["number"])}}
        if "items(first" in query:
            board = by_id[v["id"]]
            return {"node": {"items": self.page([
                {"isArchived": c["archived"], "fieldValueByName": self.as_card(board, n)["fieldValueByName"],
                 "content": {**self.issues[n], "repository": {"nameWithOwner": "someone/acme-app"}}}
                for n, c in board["cards"].items()])}}
        if "on ProjectV2Item{" in query:
            board, number = self.find_card(v["id"])
            return {"node": self.as_card(board, number)}
        return {"repository": {
            "id": "repo", "name": "acme-app", "nameWithOwner": "someone/acme-app", "visibility": self.visibility,
            "owner": {"__typename": "User", "id": "owner", "login": "someone"},
            "projectsV2": {"nodes": [self.as_board(b) for b in self.boards.values() if b["linked"]]}}}

    def gh(self, args, body=None):
        if args[:2] != ["api", "graphql"]:
            self.writes.append("view")
            self.boards[int(args[3].split("/")[3])]["views"].append("BOARD_LAYOUT")
            return SimpleNamespace(returncode=0, stdout="{}", stderr="")
        sent = json.loads(body)
        missing = "issue(number" in sent["query"] and sent["variables"]["number"] not in self.issues
        refused = self.refuse and self.refuse(sent["query"], sent["variables"])
        if missing or refused:
            error = {"type": "NOT_FOUND" if missing else "FORBIDDEN", "message": "Could not do that"}
            return SimpleNamespace(returncode=1, stdout=json.dumps({"data": None, "errors": [error]}), stderr="")
        data = self.answer(sent["query"], sent["variables"])
        return SimpleNamespace(returncode=0, stdout=json.dumps({"data": data}), stderr="")


COLUMNS = ["Backlog", "Ready", "Design", "In progress", "In review", "Done"]


class Board(unittest.TestCase):
    def setUp(self):
        self.github = GitHub()
        for number in (1, 2, 3):
            self.github.issue(number)
        self.github.issue(4, state="CLOSED")

    def run_script(self, *args):
        out = io.StringIO()
        with mock.patch.object(trellis_board, "gh", self.github.gh), mock.patch("time.sleep"), \
                contextlib.redirect_stdout(out):
            code = trellis_board.main([args[0], "someone/acme-app", *args[1:]])
        return code, out.getvalue()

    def names(self, board):
        return [o["name"] for o in board["options"]]

    def test_a_project_with_no_board_gets_a_private_one_with_its_open_issues(self):
        code, said = self.run_script("setup")
        self.assertEqual(code, 0, said)
        board = self.github.boards[9]
        self.assertEqual((board["title"], board["public"], self.names(board)), ("acme-app", False, COLUMNS))
        self.assertEqual({n: self.github.column(board, n) for n in board["cards"]}, dict.fromkeys((1, 2, 3), "Backlog"))
        self.assertIn("view", self.github.writes)

    def test_what_is_on_a_board_stays(self):
        board = self.github.board(3, "acme-app", ["Todo", "In Progress", "Done"])
        self.github.card(board, 1, "Todo")
        self.github.card(board, 2, "In Progress")
        self.github.card(board, 4, "Done")
        code, said = self.run_script("setup")
        self.assertEqual(code, 0, said)
        self.assertEqual(self.names(board),
                         ["Backlog", "Ready", "Design", "Todo", "In Progress", "In review", "Done"])
        self.assertEqual({n: self.github.column(board, n) for n in board["cards"]},
                         {1: "Todo", 2: "In Progress", 3: "Backlog", 4: "Done"})
        self.assertIn("Added columns: Backlog, Ready, Design, In review\n", said)

    def test_a_second_setup_changes_nothing(self):
        self.run_script("setup")
        self.github.writes.clear()
        code, said = self.run_script("setup")
        self.assertEqual((code, self.github.writes), (0, []), said)
        self.assertIn("3 open issues were already in a column", said)

    def test_a_dry_run_writes_nothing(self):
        for _ in ("no board", "a board"):
            code, said = self.run_script("setup", "--dry-run")
            self.assertEqual((code, self.github.writes), (0, []), said)
            self.assertIn("Would", said)
            self.github.board(3, "acme-app", ["Todo", "Done"])

    def test_a_card_without_a_column_goes_to_backlog_and_an_archived_one_is_left(self):
        board = self.github.board(3, "acme-app", COLUMNS)
        self.github.card(board, 1)
        self.github.card(board, 2, archived=True)
        self.run_script("setup")
        self.assertEqual(self.github.column(board, 1), "Backlog")
        self.assertTrue(board["cards"][2]["archived"])
        self.assertIsNone(board["cards"][2]["option"])
        self.assertIn("Open issues with an archived card: #2\n", self.run_script("show")[1])

    def test_a_move_takes_the_card_to_the_column_and_says_where_it_was(self):
        board = self.github.board(3, "acme-app", COLUMNS)
        self.github.card(board, 1, "Backlog")
        code, said = self.run_script("move", "#1", "design")
        self.assertEqual((code, self.github.column(board, 1)), (0, "Design"), said)
        self.assertIn("#1 Issue 1: Backlog -> Design\n", said)
        self.assertIn(f"Card: {board['url']}?pane=issue&itemId=7&issue=someone%7Cacme-app%7C1\n", said)

    def test_a_move_adds_a_missing_card_and_brings_back_an_archived_one(self):
        board = self.github.board(3, "acme-app", COLUMNS)
        self.github.card(board, 2, "Done", archived=True)
        self.run_script("move", "1", "In", "progress")
        self.run_script("move", "2", "Design")
        self.assertEqual(self.github.column(board, 1), "In progress")
        self.assertEqual((board["cards"][2]["archived"], self.github.column(board, 2)), (False, "Design"))

    def test_a_missing_column_or_board_stops_the_move(self):
        code, said = self.run_script("move", "1", "Design")
        self.assertEqual(code, 1)
        self.assertIn("has no board yet", said)
        self.github.board(3, "acme-app", ["Todo", "Done"])
        code, said = self.run_script("move", "1", "Design")
        self.assertEqual((code, self.github.writes), (1, []))
        self.assertIn("no column Design, only Todo, Done", said)

    def test_the_linked_board_wins_and_an_unlinked_one_of_the_same_name_is_linked(self):
        other = self.github.board(5, "Acme App", COLUMNS, linked=False)
        code, said = self.run_script("setup")
        self.assertEqual((code, other["linked"], sorted(self.github.boards)), (0, True, [5]), said)
        self.github.board(6, "Roadmap", COLUMNS, linked=False)
        self.github.writes.clear()
        self.run_script("move", "1", "Ready")
        self.assertEqual(self.github.column(other, 1), "Ready")

    def test_several_linked_boards_are_the_maintainers_choice(self):
        self.github.board(5, "Roadmap", COLUMNS)
        self.github.board(6, "Bugs", COLUMNS)
        code, said = self.run_script("setup")
        self.assertEqual((code, self.github.writes), (1, []))
        self.assertIn('5 "Roadmap", 6 "Bugs"', said)
        code, said = self.run_script("setup", "--board", "6")
        self.assertEqual((code, len(self.github.boards[6]["cards"]), len(self.github.boards[5]["cards"])), (0, 3, 0))

    def test_a_setup_cut_off_part_way_says_only_what_was_done_and_can_be_run_again(self):
        for mutation, never_said in (("createProjectV2(", "Made"), ("linkProjectV2ToRepository", "Linked")):
            with self.subTest(mutation):
                self.setUp()
                if mutation.startswith("link"):
                    self.github.board(5, "acme-app", COLUMNS, linked=False)
                self.github.refuse = lambda query, v: mutation in query
                code, said = self.run_script("setup")
                self.assertEqual(code, 3, said)
                self.assertNotIn(never_said, said)
        self.setUp()
        self.github.refuse = lambda query, v: "addProjectV2ItemById" in query and v["issue"] == "issue3"
        code, said = self.run_script("setup")
        self.assertEqual(code, 3)
        self.assertIn("Added to Backlog: #1, #2\n", said)
        self.github.refuse = None
        code, said = self.run_script("setup")
        self.assertIn("Added to Backlog: #3\n", said)

    def test_a_board_left_with_githubs_own_columns_is_finished_as_a_new_one(self):
        self.github.refuse = lambda query, v: "updateProjectV2Field(" in query
        self.assertEqual(self.run_script("setup")[0], 3)
        self.github.refuse = None
        code, said = self.run_script("setup")
        self.assertEqual(code, 0, said)
        self.assertEqual(self.names(self.github.boards[9]), COLUMNS)
        self.assertEqual(self.github.boards[9]["views"], ["TABLE_LAYOUT", "BOARD_LAYOUT"])

    def test_a_board_that_serves_another_repository_is_the_maintainers_choice(self):
        for linked in (True, False):
            with self.subTest(linked=linked):
                self.setUp()
                board = self.github.board(5, "Roadmap" if linked else "acme-app", COLUMNS, linked=linked)
                board["others"] = ["someone/other"]
                code, said = self.run_script("setup")
                if linked:
                    self.assertEqual((code, self.github.writes), (1, []), said)
                    self.assertIn("also serves another repository", said)
                    self.assertEqual(self.run_script("setup", "--board", "5")[0], 0)
                else:  # Titled for this repository, so it is this project's board.
                    self.assertEqual(code, 0, said)

    def test_an_issue_that_is_not_there_is_not_a_board_that_was_not_reached(self):
        self.github.board(3, "acme-app", COLUMNS)
        code, said = self.run_script("move", "99", "Design")
        self.assertEqual((code, self.github.writes), (1, []), said)
        self.assertIn("has no issue #99", said)

    def test_setup_says_when_a_closed_issue_will_not_move_to_done(self):
        board = self.github.board(3, "acme-app", COLUMNS)
        self.assertNotIn("workflow is off", self.run_script("setup")[1])
        board["item_closed"] = False
        self.assertIn(f"Turn it on at {board['url']}/workflows", self.run_script("setup")[1])

    def test_a_private_repositorys_issues_never_go_on_a_public_board(self):
        self.github.visibility = "PRIVATE"
        self.github.board(3, "acme-app", COLUMNS, public=True)
        for args in (("setup",), ("move", "1", "Design")):
            code, said = self.run_script(*args)
            self.assertEqual((code, self.github.writes), (1, []), said)

    def test_show_lists_each_column_and_what_has_no_card(self):
        board = self.github.board(3, "acme-app", COLUMNS)
        self.github.card(board, 1, "Design")
        self.github.card(board, 4, "Done")
        code, said = self.run_script("show")
        self.assertEqual(code, 0)
        self.assertIn("Design (1)\n  #1 Issue 1\n", said)
        self.assertTrue(said.endswith("Done (1)\nOpen issues with no card: #2, #3\n"), said)


class NotReached(unittest.TestCase):
    """A session that cannot reach the board says so, with its own exit code."""

    def run_with(self, gh=None):
        with tempfile.TemporaryDirectory() as folder:
            if gh:
                (Path(folder) / "gh").write_text(f"#!/bin/sh\n{gh}\n")
                (Path(folder) / "gh").chmod(0o755)
            return subprocess.run([sys.executable, str(SCRIPT), "move", "someone/acme-app", "1", "Design"],
                                  capture_output=True, text=True, env={**os.environ, "PATH": folder})

    def test_gh_missing_refused_or_signed_out(self):
        refused = """echo '{"data":null,"errors":[{"message":"Resource not accessible by integration"}]}'; exit 1"""
        for gh, why in ((None, "gh is not installed here"), (refused, "Resource not accessible by integration"),
                        ("echo 'gh: run gh auth login' >&2; exit 4", "run gh auth login"),
                        ("echo 'HTTP 403: blocked'; exit 1", "HTTP 403: blocked"),
                        ("echo 'gh: GraphQL is not available here; use the REST API (HTTP 403)' >&2; exit 1",
                         "BOARD NOT REACHED: GraphQL is not available here\n")):
            with self.subTest(why):
                done = self.run_with(gh)
                self.assertEqual(done.returncode, 3, done.stderr)
                self.assertIn("BOARD NOT REACHED: ", done.stdout)
                self.assertIn(why, done.stdout)


class Skills(unittest.TestCase):
    def text(self, name):
        return (ROOT / f"skills/{name}/SKILL.md").read_text()

    def test_the_board_skill_names_every_command_and_column(self):
        text = self.text("board")
        for command in ("show", "setup", "move"):
            self.assertIn(f'\npython3 "${{CLAUDE_PLUGIN_ROOT}}/board/trellis_board.py" {command} OWNER/REPO', text)
        self.assertEqual(re.findall(r"^\| \*\*([^*]+)\*\* \|", text, re.M), [c[0] for c in trellis_board.COLUMNS])

    def test_design_moves_its_card_before_its_first_question(self):
        text = self.text("design")
        self.assertLess(text.index("### Its card"), text.index("## 4."))
        self.assertIn("**Invoke the `trellis:board` skill with the Skill tool**", text.split("### Its card")[1])
        self.assertNotIn("Do not move cards", text)

    def test_onboard_sets_up_the_board_after_the_yes(self):
        text = self.text("onboard")
        self.assertIn("**Invoke the `trellis:board` skill with the Skill tool** and set up", text)
        self.assertLess(text.index("## 5. Switch on the check"), text.index("## 8. Set up the board"))


if __name__ == "__main__":
    unittest.main()
