# How to write each kind of page

Shortened from Matteo Collina's [`documentation`](https://github.com/mcollina/skills/tree/80b0da77af6efaed18e8741d9905cac5b95ead08/skills/documentation) skill, under the MIT licence in the plugin's `THIRD_PARTY_NOTICES.md`. Changed: it no longer asks questions before writing.

## Pick the type

| The reader says | Type and folder |
|---|---|
| "I'm new, walk me through it" | Tutorial, `tutorials/` |
| "How do I do this?" | How-to guide, `how-to/` |
| "What are the options, names or limits?" | Reference, `reference/` |
| "Why does it work this way?" | Explanation, `explanation/` |

## Tutorial: learn by doing

- **Title:** starts with a verb, as in "Build your first X".
- **Shape:** goal, what you need, numbered steps, the finished result.
- Every step ends with something the reader can see. Explain little.

## How-to guide: do one task

- **Title:** the task, as in "Deploy to staging".
- **Shape:** goal, what is assumed, numbered steps, expected result.
- Assume the reader knows the basics. Note other ways only where they matter.

## Reference: look up a fact

- **Title:** the thing, as in "Configuration options".
- **Shape:** the same layout for every entry, such as name, type, default, meaning and one example.
- State facts. A reader finds one without reading the rest.

## Explanation: understand why

- **Title:** the idea, as in "How sessions work" or "Why one database".
- **Shape:** the situation, the idea, what else was possible and its trade-offs.
- No steps and no option lists. Link to those.

## Link between them

A tutorial links to the reference it uses, and a how-to guide links to the explanation behind it. Use the same word for the same thing on every page.
