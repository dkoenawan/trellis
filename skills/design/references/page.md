# The design page

**One private web page for each feature that the maintainer can review in about ten minutes:** drawings first, short labels, details folded away. Both levels go on the same page, the high level first. Keep the layout of `assets/page.html`: the maintainer approved it, so it wins over general advice on fonts, colours and structure.

## The sections, in order

Leave out one that has nothing to say.

1. **Outcome.** What a person can do once it is built, both approval lines with their state, and the colour key.
2. **Challenged.** The objections, the simpler way, and what was decided.
3. **Still in dispute.** One card for each, with your pick and why. Draw two options side by side when they work differently.
4. **High level.** The business capability, the technical capabilities and parts with `use`, `extend` or `new`, the process, the parts drawing and the mock-up.
5. **Low level.** Added once the high level is agreed: each thing that is hard to undo, and what depends on it. With nothing hard to undo, what you checked.
6. **Decisions and risks.** Folded. Each decision names what was rejected and what it costs.
7. **The brief.** Folded, word for word as it will be saved on the issue.

## Rules

- At most 1,000 words showing. Fold edge cases, exceptions and lists into `<details>`.
- A label is a few words and a box has one line under its name. More than two paragraphs means draw it or fold it.
- Use plain words. Explain a technical name the first time, or leave it out.
- Say what was checked and what is only expected. Never draw something as built when it is not.
- Each fact appears once.
- A mock-up uses no colour from the key unless it means the same: draw its buttons and fields in grey.
- Colours say who does it or who made it, and mean the same in every drawing: `you` the person, `ours` what the project builds, `lent` borrowed from others, `given` already there. Never let colour carry the meaning alone.

## Drawings

Follow [how to draw](../../document/references/tools.md). Show the light picture, on the page's light plate. In an Archify source for this page, name the legend with the key's words, so it does not say "Backend" beside "We build":

```json
"meta": {"legend": {"mode": "auto", "entries": {"frontend": {"label": "You"}, "backend": {"label": "We build"},
  "database": {"label": "Borrowed"}, "external": {"label": "Already there"}}}}
```
 Both tools use the same four colour names. Archify's types map to them like this, and need recolouring after its export:

```bash
node -e '
const fs=require("fs"),p=process.argv[1],s=fs.readFileSync(p,"utf8"),i=s.lastIndexOf("</svg>");
const c={frontend:["#1f56c4","#e6eefc"],backend:["#17704f","#e0f2ea"],database:["#8a3d9e","#f5e8f8"]};
const v=Object.entries(c).map(([k,[a,b]])=>`--${k}-stroke:${a}!important;--${k}-card-fill:${b}!important;--${k}-fill:${b}!important`).join(";");
fs.writeFileSync(p,s.slice(0,i)+`<style>:root,svg{${v}}</style></svg>`)' parts-light.svg
```

`frontend` is `you`, `backend` is `ours`, `database` is `lent` and `external` is `given`.

A process picture carries the credit "Drawn with bpmn.io". Keep it visible, and link it in the caption, as the link inside a picture cannot be clicked.

## Publish it

- Look at it at 390 px and 900 px wide, in light and dark, if you can. Only a drawing may scroll sideways, inside its frame.
- Publish it as a **private** page, with the pictures and their sources as files beside it, so a later session can redraw them. If a file cannot go beside it, put the picture inside as a `data:` address.
- To add to a page, update the same one, so its link stays good.
- With no way to publish, give one HTML file with the pictures inside it, and say so.
