#!/usr/bin/env python3
"""A project's GitHub board: show it, set it up, or move an issue's card.

    trellis_board.py show  OWNER/REPO
    trellis_board.py setup OWNER/REPO [--dry-run]
    trellis_board.py move  OWNER/REPO ISSUE COLUMN

--board N picks a board by number. Needs `gh`, signed in with the `project` scope.
Exit 3 means the board was not reached, and exit 1 that something has to be decided first.
"""

import argparse
import json
import re
import subprocess
import sys
import time

# Each column: its name, colour and what a card there is waiting for.
COLUMNS = (
    ("Backlog", "GRAY", "Not picked up yet"),
    ("Ready", "BLUE", "Ready for Claude to design"),
    ("Design", "PURPLE", "Claude drafts, you review"),
    ("In progress", "YELLOW", "Design agreed, being built"),
    ("In review", "ORANGE", "Waiting for your review"),
    ("Done", "GREEN", "Merged"),
)
# A new board arrives with Todo, In Progress and Done. These take the first two over.
NEW_BOARD_NAMES = {"todo": "Backlog", "in progress": "In progress"}

BOARD = "id number title url closed public repositories(first:20){nodes{nameWithOwner}}"
STATUS = 'fieldValueByName(name:"Status"){... on ProjectV2ItemFieldSingleSelectValue{name}}'
CARD = "id fullDatabaseId isArchived project{id} " + STATUS


class NotReached(Exception):
    """GitHub would not give or take the board."""


class Stop(Exception):
    """Something the person has to decide or fix."""


def gh(args, body=None):
    try:
        return subprocess.run(["gh", *args], input=body, capture_output=True, text=True, timeout=60)
    except FileNotFoundError:
        raise NotReached("gh is not installed here") from None
    except subprocess.TimeoutExpired:
        raise NotReached("GitHub did not answer") from None


def first_sentence(said):
    """What went wrong, without the advice that can follow it."""
    return re.split(r"(?<=\w)[.;] ", said.splitlines()[0].removeprefix("gh: "))[0][:200]


def graphql(query, missing=None, **variables):
    """`missing` says what to tell the person when GitHub says there is no such thing."""
    done = gh(["api", "graphql", "--input", "-"], json.dumps({"query": query, "variables": variables}))
    try:
        answer = json.loads(done.stdout)
    except ValueError:
        answer = {}
    errors = answer.get("errors")
    if missing and errors and all(e.get("type") == "NOT_FOUND" for e in errors):
        raise Stop(missing)
    if done.returncode or errors or not answer.get("data"):
        said = errors[0]["message"] if errors else done.stderr.strip() or done.stdout.strip() or "gh said nothing"
        raise NotReached(first_sentence(said))
    return answer["data"]


def pages(query, path, **variables):
    """Every node of a connection, following its cursor."""
    after = None
    while True:
        found = graphql(query, after=after, **variables)
        for key in path:
            found = found[key]
        yield from (node for node in found["nodes"] if node)
        if not found["pageInfo"]["hasNextPage"]:
            return
        after = found["pageInfo"]["endCursor"]


def repository(full_name):
    owner, _, name = full_name.partition("/")
    if not owner or not name or "/" in name:
        raise Stop(f"name the repository as OWNER/REPO, not {full_name}")
    found = graphql(
        "query($owner:String!,$name:String!){repository(owner:$owner,name:$name){id name nameWithOwner visibility "
        "owner{__typename id login} projectsV2(first:100){nodes{%s owner{... on User{login} "
        "... on Organization{login}}}}}}" % BOARD, owner=owner, name=name)["repository"]
    if not found:
        raise NotReached(f"there is no repository {full_name} that this sign-in can see")
    return found


def owned_boards(login):
    """The owner's open boards. Asked also to tell "no board" from "no access to boards"."""
    query = ("query($login:String!,$after:String){repositoryOwner(login:$login){"
             + " ".join("... on %s{projectsV2(first:100,after:$after){pageInfo{hasNextPage endCursor} nodes{%s}}}"
                        % (kind, BOARD) for kind in ("User", "Organization"))
             + "}}")
    return [b for b in pages(query, ("repositoryOwner", "projectsV2"), login=login) if not b["closed"]]


def plain(title):
    return re.sub(r"[^a-z0-9]", "", title.lower())


def serves_only(board, repo):
    """Titled for this repository, or linked to no other one."""
    linked = {r["nameWithOwner"] for r in board["repositories"]["nodes"]}
    return plain(board["title"]) == plain(repo["name"]) or linked <= {repo["nameWithOwner"]}


def find_board(repo, number=None):
    """The repository's board and whether it is linked to it, or (None, False)."""
    owner = repo["owner"]["login"]
    linked = [b for b in repo["projectsV2"]["nodes"] if b and not b["closed"] and b["owner"]["login"] == owner]
    if number:
        for board in linked:
            if board["number"] == number:
                return board, True
        for board in owned_boards(owner):
            if board["number"] == number:
                return board, False
        raise Stop(f"{owner} has no open board {number}")
    found, is_linked = linked, True
    if not found:
        found, is_linked = [b for b in owned_boards(owner) if plain(b["title"]) == plain(repo["name"])], False
    if len(found) > 1:
        found = [b for b in found if plain(b["title"]) == plain(repo["name"])] or found
    if len(found) > 1:
        listed = ", ".join(f"{b['number']} \"{b['title']}\"" for b in found)
        raise Stop(f"several boards could be this project's: {listed}. Say which with --board NUMBER")
    if found and not serves_only(found[0], repo):
        raise Stop(f"board {found[0]['number']} \"{found[0]['title']}\" also serves another repository. "
                   f"To use it for this one, say --board {found[0]['number']}")
    return (found[0], is_linked) if found else (None, False)


def about(board):
    """A board's columns aside: whether it holds a card, its views and its workflows."""
    return graphql("query($id:ID!){node(id:$id){... on ProjectV2{items(first:1){totalCount} "
                   "views(first:50){nodes{layout}} workflows(first:50){nodes{name enabled}}}}}",
                   id=board["id"])["node"]


def status_field(board):
    field = graphql(
        'query($id:ID!){node(id:$id){... on ProjectV2{field(name:"Status"){... on ProjectV2SingleSelectField{'
        "id options{id name color description}}}}}}", id=board["id"])["node"]["field"]
    if not field or "options" not in field:
        raise Stop("the board has no single select field named Status, so it has no columns to use")
    return field


def arranged(options, new_board):
    """The columns with the missing ones put in their places. What is there stays, under its own name."""
    options = [dict(o) for o in options]
    if new_board:
        for option in options:
            option["name"] = NEW_BOARD_NAMES.get(option["name"].lower(), option["name"])
    added, at = [], -1
    for name, color, description in COLUMNS:
        have = [o["name"].lower() for o in options]
        if name.lower() in have:
            at = have.index(name.lower())
            if new_board:
                options[at].update(color=color, description=description)
        else:
            at += 1
            options.insert(at, {"name": name, "color": color, "description": description})
            added.append(name)
    return options, added


def save_columns(field, options):
    # An option sent with its id keeps the cards in it. One sent without is new.
    graphql("mutation($field:ID!,$options:[ProjectV2SingleSelectFieldOptionInput!]){updateProjectV2Field("
            "input:{fieldId:$field,singleSelectOptions:$options}){clientMutationId}}",
            field=field["id"], options=options)


def open_issues(repo):
    owner, name = repo["nameWithOwner"].split("/")
    query = ("query($owner:String!,$name:String!,$after:String){repository(owner:$owner,name:$name){"
             "issues(first:50,after:$after,states:OPEN,orderBy:{field:CREATED_AT,direction:ASC}){"
             "pageInfo{hasNextPage endCursor} nodes{id number title projectItems(first:20,includeArchived:true){"
             "nodes{%s}}}}}}" % CARD)
    return list(pages(query, ("repository", "issues"), owner=owner, name=name))


def card_of(issue, board):
    return next((c for c in issue["projectItems"]["nodes"] if c and c["project"]["id"] == board["id"]), None)


def column_of(card):
    return ((card or {}).get("fieldValueByName") or {}).get("name")


def add_card(board, issue_id):
    return graphql("mutation($board:ID!,$issue:ID!){addProjectV2ItemById(input:{projectId:$board,contentId:$issue})"
                   "{item{%s}}}" % CARD, board=board["id"], issue=issue_id)["addProjectV2ItemById"]["item"]


def put(board, field, card, column, just_added=False):
    """Set a card's column and read it back, as a board's own workflow can set one just after a card is added."""
    option = next(o["id"] for o in field["options"] if o["name"] == column)
    for attempt in range(3):
        graphql("mutation($board:ID!,$card:ID!,$field:ID!,$option:String!){updateProjectV2ItemFieldValue(input:{"
                "projectId:$board,itemId:$card,fieldId:$field,value:{singleSelectOptionId:$option}}){clientMutationId}}",
                board=board["id"], card=card["id"], field=field["id"], option=option)
        time.sleep(attempt * 2 + (3 if just_added else 0))
        now = column_of(graphql("query($id:ID!){node(id:$id){... on ProjectV2Item{%s}}}" % STATUS,
                                id=card["id"])["node"])
        if now == column:
            return
    raise Stop(f"the card was set to {column} but reads back as {now}: the board's own workflows may be moving it")


def refuse_to_publish(board, repo):
    if board["public"] and repo["visibility"] != "PUBLIC":
        raise Stop("the board is public and the repository is not, so a card would show its issue's title to "
                   "anyone. Make the board private first")


def card_link(board, repo, card, number):
    owner, name = repo["nameWithOwner"].split("/")
    return f"{board['url']}?pane=issue&itemId={card['fullDatabaseId']}&issue={owner}%7C{name}%7C{number}"


def say_board(board, repo):
    seen_by = "public" if board["public"] else "private"
    print(f"Board \"{board['title']}\" for {repo['nameWithOwner']}: {board['url']} ({seen_by})")


def numbers(issues):
    return ", ".join(f"#{i['number']}" for i in issues)


def create_board(repo):
    board = graphql("mutation($owner:ID!,$title:String!,$repo:ID!){createProjectV2(input:{ownerId:$owner,title:$title,"
                    "repositoryId:$repo}){projectV2{%s}}}" % BOARD,
                    owner=repo["owner"]["id"], title=repo["name"], repo=repo["id"])["createProjectV2"]["projectV2"]
    if board["public"]:
        graphql("mutation($board:ID!){updateProjectV2(input:{projectId:$board,public:false}){clientMutationId}}",
                board=board["id"])
        board["public"] = False
    return board


def add_board_view(board, repo):
    kind = "orgs" if repo["owner"]["__typename"] == "Organization" else "users"
    done = gh(["api", "-X", "POST", f"{kind}/{repo['owner']['login']}/projectsV2/{board['number']}/views",
               "-H", "X-GitHub-Api-Version: 2026-03-10", "-f", "name=Board", "-f", "layout=board"])
    if done.returncode:
        print("Could not add a view with columns: add a Board view to it by hand")


def setup(repo, number, dry_run):
    def did(done, would):
        # Called after the thing is done, so what is printed has happened.
        print(f"Would {would}" if dry_run else done)

    board, linked = find_board(repo, number)
    if board is None:
        if dry_run:
            print(f"Would make a private board named {repo['name']}")
            print(f"Would give it the columns {', '.join(c[0] for c in COLUMNS)}")
            print(f"Would add {len(open_issues(repo))} open issues to Backlog")
            return
        board, linked = create_board(repo), True
        print(f"Made a private board named {repo['name']}")
    say_board(board, repo)
    refuse_to_publish(board, repo)
    if not linked:
        if not dry_run:
            graphql("mutation($board:ID!,$repo:ID!){linkProjectV2ToRepository(input:{projectId:$board,"
                    "repositoryId:$repo}){clientMutationId}}", board=board["id"], repo=repo["id"])
        did("Linked it to the repository", "link it to the repository")

    field, state = status_field(board), about(board)
    # Nothing on it and GitHub's own three columns: made a moment ago, perhaps by a setup that was cut off.
    new = not state["items"]["totalCount"] and sorted(o["name"].lower() for o in field["options"]) == [
        "done", "in progress", "todo"]
    options, added = arranged(field["options"], new)
    if added:
        if not dry_run:
            save_columns(field, options)
            field = status_field(board)
        did(f"Added columns: {', '.join(added)}", f"add columns: {', '.join(added)}")
    print(f"Columns: {', '.join(o['name'] for o in (options if dry_run else field['options']))}")
    if new and not dry_run and not any(v["layout"] == "BOARD_LAYOUT" for v in state["views"]["nodes"]):
        add_board_view(board, repo)

    backlog = next(o["name"] for o in options if o["name"].lower() == "backlog")
    issues = open_issues(repo)
    cards = {i["number"]: card_of(i, board) for i in issues}
    archived = [i for i in issues if cards[i["number"]] and cards[i["number"]]["isArchived"]]
    missing = [i for i in issues if cards[i["number"]] is None]
    unplaced = [i for i in issues if i not in archived and cards[i["number"]] and not column_of(cards[i["number"]])]
    placed = []
    try:
        for issue in [] if dry_run else missing + unplaced:
            card = cards[issue["number"]]
            put(board, field, card or add_card(board, issue["id"]), backlog, just_added=card is None)
            placed.append(issue)
    finally:
        for group, done, would in ((missing, f"Added to {backlog}", f"add to {backlog}"),
                                   (unplaced, f"Had no column, now in {backlog}", f"put in {backlog}")):
            listed = group if dry_run else [i for i in group if i in placed]
            if listed:
                did(f"{done}: {numbers(listed)}", f"{would}: {numbers(listed)}")
    stayed = len(issues) - len(missing) - len(unplaced) - len(archived)
    print(f"{stayed} open issues were already in a column and were left there")
    if archived:
        print(f"Archived on the board and left so: {numbers(archived)}")
    if not any(w["name"] == "Item closed" and w["enabled"] for w in state["workflows"]["nodes"]):
        print("Its \"Item closed\" workflow is off, so closing an issue does not move its card to Done. "
              f"Turn it on at {board['url']}/workflows")


def move(repo, number, issue_number, column):
    board, _ = find_board(repo, number)
    if board is None:
        raise Stop(f"{repo['nameWithOwner']} has no board yet: set it up first")
    refuse_to_publish(board, repo)
    field = status_field(board)
    names = {o["name"].lower(): o["name"] for o in field["options"]}
    if column.lower() not in names:
        raise Stop(f"the board has no column {column}, only {', '.join(names.values())}: set the board up to add it")
    column = names[column.lower()]
    owner, name = repo["nameWithOwner"].split("/")
    issue = graphql("query($owner:String!,$name:String!,$number:Int!){repository(owner:$owner,name:$name){"
                    "issue(number:$number){id title projectItems(first:20,includeArchived:true){nodes{%s}}}}}" % CARD,
                    missing=f"{repo['nameWithOwner']} has no issue #{issue_number} (a pull request has no card of its "
                    "own here)", owner=owner, name=name, number=issue_number)["repository"]["issue"]
    card = card_of(issue, board)
    before = column_of(card) if card else "not on the board"
    just_added = card is None
    say_board(board, repo)
    if just_added:
        card = add_card(board, issue["id"])
        print(f"Added #{issue_number} to the board")
    elif card["isArchived"]:
        graphql("mutation($board:ID!,$card:ID!){unarchiveProjectV2Item(input:{projectId:$board,itemId:$card})"
                "{clientMutationId}}", board=board["id"], card=card["id"])
        print(f"Brought #{issue_number}'s card back from the archive")
    put(board, field, card, column, just_added)
    print(f"#{issue_number} {issue['title']}: {before or 'no column'} -> {column}")
    print(f"Card: {card_link(board, repo, card, issue_number)}")


def show(repo, number):
    board, _ = find_board(repo, number)
    if board is None:
        print(f"{repo['nameWithOwner']} has no board yet")
        return
    say_board(board, repo)
    cards = {o["name"]: [] for o in status_field(board)["options"]}
    query = ("query($id:ID!,$after:String){node(id:$id){... on ProjectV2{items(first:100,after:$after){"
             "pageInfo{hasNextPage endCursor} nodes{isArchived %s content{... on Issue{number title "
             "repository{nameWithOwner}}}}}}}}" % STATUS)
    for card in pages(query, ("node", "items"), id=board["id"]):
        issue = card.get("content") or {}
        if not card["isArchived"] and "number" in issue:
            other = "" if issue["repository"]["nameWithOwner"] == repo["nameWithOwner"] else (
                issue["repository"]["nameWithOwner"])
            cards.setdefault(column_of(card) or "No column", []).append(f"{other}#{issue['number']} {issue['title']}")
    for column, listed in cards.items():
        print(f"{column} ({len(listed)})")
        for line in [] if column.lower() == "done" else listed:
            print(f"  {line}")
    open_now = open_issues(repo)
    hidden = [i for i in open_now if (c := card_of(i, board)) and c["isArchived"]]
    if hidden:
        print(f"Open issues with an archived card: {numbers(hidden)}")
    missing = [i for i in open_now if card_of(i, board) is None]
    if missing:
        print(f"Open issues with no card: {numbers(missing)}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("show", "setup", "move"):
        command = commands.add_parser(name)
        command.add_argument("repo", metavar="OWNER/REPO")
        command.add_argument("--board", type=int, metavar="N")
        if name == "setup":
            command.add_argument("--dry-run", action="store_true")
        if name == "move":
            command.add_argument("issue", type=lambda text: int(text.lstrip("#")), metavar="ISSUE")
            command.add_argument("column", nargs="+", metavar="COLUMN")
    args = parser.parse_args(argv)
    try:
        repo = repository(args.repo)
        if args.command == "show":
            show(repo, args.board)
        elif args.command == "setup":
            setup(repo, args.board, args.dry_run)
        else:
            move(repo, args.board, args.issue, " ".join(args.column))
    except NotReached as reason:
        print(f"BOARD NOT REACHED: {reason}")
        print("Anything listed above was done, and nothing after it.")
        return 3
    except Stop as reason:
        print(f"STOPPED: {reason}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
