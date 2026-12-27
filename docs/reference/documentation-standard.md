# Documentation standard

**Every project keeps its docs in four [Diátaxis](https://diataxis.fr) folders, and they explain what the code cannot.**

```
README.md            North Star, and where to start
docs/
  index.md           the map
  tutorials/         learn it once
  how-to/            do one task
  reference/         what is true now
  explanation/       why it is this way
    solution-design/ nine numbered files: what, why, how, and the decisions
```

| Folder | Holds | The reviewer asks |
|---|---|---|
| `tutorials/` | A first run, start to finish | Could a newcomer follow it on a clean machine? |
| `how-to/` | Steps for one task | Does it get the task done, with no theory in the way? |
| `reference/` | Standards, dependencies, interfaces, settings | Is it true today? |
| `explanation/` | The [solution design](solution-design-standard.md), and other reasons worth keeping | Do I agree with the reason? |

## Page rules

- One page has one of the four types.
- It opens with a summary that fits on one screen.
- It has a [drawing](#drawings) where something moves.
- The pull request that changes behaviour also changes the page.

## Drawings

**Pages are Markdown. By default [bpmn-js](https://bpmn.io/toolkit/bpmn-js/) draws a process, such as a user journey, and [Archify](https://github.com/tt-a1i/archify) draws everything else.** A maintainer can ask for another tool, such as Claude Design, or for no picture. A picture from another tool goes in `drawings/` as an image, with alt text and a link to its source. Each drawing is three files in a `drawings/` folder next to its page:

| File | What it is |
|---|---|
| `name.json` | The source. Change this one |
| `name-light.svg`, `name-dark.svg` | The pictures, made from the source. Never edit them by hand |

A process source says `"diagram_type": "process"`. Its two pictures carry the credit "Drawn with bpmn.io", which stays, and the page repeats it as a link below the picture. To redraw one, run this in the `drawings/` folder. `$TRELLIS` is a copy of Trellis:

```bash
node "$TRELLIS/skills/document/scripts/bpmn.mjs" name.json name
```

For any other drawing, ask Claude to install Archify 3.4.0 and write the source with it. To redraw, run this in the same folder. `$ARCHIFY` is where Archify is installed, and `<type>` is the source's `diagram_type`:

```bash
node "$ARCHIFY/bin/archify.mjs" export-svg <type> name.json name --theme both
```

The page shows the picture that fits the reader's theme, and says in words what it shows:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="drawings/name-dark.svg">
  <img alt="What connects to what, in words" src="drawings/name-light.svg">
</picture>
```

A drawing whose parts cite code with `sources` also needs `--repo-root <project>` on that command.

The pull request that makes a drawing wrong also redraws it.

## Do not repeat the code

Claude can read the code and describe it. Docs hold what the code cannot say: purpose, capabilities, architecture, boundaries and decisions. Implementation detail stays in the code.

## Working records

Briefs, plans and working notes stay on the issue or pull request. A risk goes in `solution-design/09-raid.md`, and gets a GitHub issue only when there is work to do. A lesson worth keeping goes into `explanation/`.

## Borrowed skills

A borrowed skill may work however it likes. Before the pull request, what is worth keeping moves into one of the four folders.

| A skill produces | Where it ends up |
|---|---|
| A glossary | `reference/glossary.md` |
| A decision | A row in `solution-design/08-decisions.md` |
| A design document | Changes to capabilities or architecture update those files, the choice becomes a row in `08-decisions.md`, and the rest goes to the issue |
| A spec or tickets | GitHub issues, not `docs/` |
| A working log | The pull request, not `docs/` |
| A generated graph or interactive page | Outside `docs/` |

## Enforcement

The [docs check](docs-check.md) fails a pull request whose pages sit in the wrong folder, miss a design file, keep unfinished template text or link nowhere. The rules it cannot test are left to review. The `document` skill in the [Trellis plugin](../how-to/install-the-plugin.md) guides Claude to it.
