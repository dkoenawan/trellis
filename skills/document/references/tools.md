# Graphify, Archify and bpmn-js

Use the installed tool if there is one. A cloud thread has none, so fetch the versions below. Variables and functions do not last from one command to the next, so run each block together with the commands that use it.

## Graphify: finds pages

It maps which pages link to what. The command is in the skill. It builds the map outside the project, so none of it is committed, and builds it fresh each time. To follow one file or symbol further, add `trellis_map affected "<file or symbol>"` to the same command.

It gives a short list, not a full one: in one test it named 9 of 44 pages that changed. So always search the text too. Do not run `graphify install` or add its hooks, which write into the project.

## Which tool draws

**bpmn-js draws a process:** steps that people or software take in order, such as a user journey. Archify has no BPMN symbols. **Archify draws everything else,** such as parts and how they connect.

## Archify: draws parts

```bash
ARCHIFY="${TMPDIR:-/tmp}/archify-3.4.0/archify"   # or the folder of the installed archify skill
V=50e924bcff4a9c89feb831b3ba94539e9cd84f72
if [ ! -f "$ARCHIFY/bin/archify.mjs" ]; then
  mkdir -p "${ARCHIFY%/archify}" && curl -fsSL "https://codeload.github.com/tt-a1i/archify/tar.gz/$V" |
    tar xz -C "${ARCHIFY%/archify}" --strip-components=1 "archify-$V/archify"
fi
export ARCHIFY_UPDATE_CHECK_DISABLED=1
```

Read `$ARCHIFY/SKILL.md` for the source format only: make no HTML page and no `.archify/` folder, and keep just the three files the standard names. Export with the command in the [documentation standard](../../../docs/reference/documentation-standard.md#drawings). It needs Node and Chrome.

- **In the drawing of the main parts, hide the legend** (`"legend": {"mode": "hidden"}`) and say built, partly or planned under each name. Archify's types and legend name pieces of software, and a main part is not one.
- **Cite code in an architecture drawing of the solution design.** Give a part `sources`. Set `meta.repository` to the `url` of `origin` and the full `revision` of a commit that holds that code. Then add `--repo-root <project>` to the export. The check warns when cited code changes.
- If Archify 3.4.0 refuses its own output because a `note` is too long, delete that `note` and run it again.
- If the download or Chrome is blocked, leave the drawing as it is, and say on the pull request which one is out of date.

## bpmn-js: draws a process

One source file, such as `name.json`:

```json
{"diagram_type": "process", "title": "Borrow a book",
 "lanes": [{"id": "member", "label": "Member", "who": "you"}, {"id": "app", "label": "App", "who": "ours"}],
 "steps": [{"id": "ask", "lane": "member", "col": 0, "kind": "start", "label": "Pick a book"},
           {"id": "free", "lane": "app", "col": 1, "kind": "question", "label": "Is it free?"},
           {"id": "lend", "lane": "app", "col": 2, "kind": "task", "label": "Record the loan"},
           {"id": "done", "lane": "member", "col": 3, "kind": "end", "label": "Takes it home"}],
 "flows": [["ask", "free"], ["free", "lend", "Yes"], ["lend", "done"]]}
```

- `kind` is `start`, `task`, `question` or `end`. A flow can have a label.
- `col` places a step from left to right. A lane holds one step in a column.
- `who` is `you`, `ours`, `lent` or `given`. A lane sets it, and a step can override it.
- A line runs sideways first, then up or down. If the script says one crosses a step, move that step. Look at the picture, as two lines can share a stretch.

The command is in the skill that sent you here. It writes `name-light.svg` and `name-dark.svg`, and needs Node and Chrome. Each picture carries the credit "Drawn with bpmn.io", which the licence asks for: keep it.

## Another tool, or no picture

These two are the default. If the person asks for another tool, such as Claude Design, or for no picture, do that. A picture from another tool goes in `drawings/` as an image, with alt text on the page and a link to its source.
