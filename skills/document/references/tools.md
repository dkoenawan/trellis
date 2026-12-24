# Graphify and Archify

Use the installed tool if there is one. A cloud thread has neither, so fetch the versions below. Variables and functions do not last from one command to the next, so run each block together with the commands that use it.

## Graphify: finds pages

It maps which pages link to what. The command is in the skill. It builds the map outside the project, so none of it is committed, and builds it fresh each time. To follow one file or symbol further, add `trellis_map affected "<file or symbol>"` to the same command.

It gives a short list, not a full one: in one test it named 9 of 44 pages that changed. So always search the text too. Do not run `graphify install` or add its hooks, which write into the project.

## Archify: draws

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

## Another tool, or no picture

Archify is the default. If the person asks for another tool, such as Claude Design, or for no picture, do that. A picture from another tool goes in `drawings/` as an image, with alt text on the page and a link to its source.
