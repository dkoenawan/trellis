# How to ask

Matt Pocock's [`grilling`](https://github.com/mattpocock/skills/tree/6634aff3416b6cd9cc6ac825ab68349096ff35eb/skills/productivity/grilling) skill, under the MIT licence in the plugin's `THIRD_PARTY_NOTICES.md`. The first half is the whole skill, unchanged. The second is what onboarding adds. Where the two differ, the second wins.

## Grilling

Interview the user relentlessly until you reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Ask the whole frontier in one round: number each question and give your recommended answer. Then wait for the user's answers before the next round.

Format a round like so:

```
❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q2** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

Word each question so "yes" accepts your recommended answer.

Each round the user answers reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one.

Finding _facts_ is your job, never the user's. When a frontier question needs a fact from the environment (filesystem, tools, etc.), dispatch a sub-agent with a fresh context window to find it; don't ask the user for anything you could look up yourself. The _decisions_ are the user's: put each to them and wait.

The session is done when the frontier is empty: every branch of the design tree visited, every fact looked up, nothing left silently assumed. Do not act on it until the user confirms you have reached a shared understanding.

## What onboarding adds

### The order of topics

**The order wins over asking everything that is open.** Settle one topic before the next, even when a later question could already be asked. A topic can take several rounds.

1. **What the project is:** the vision, what it is meant to become, every main part, the patterns, and what it will never be.
2. **The architecture type, then each part:** what each is for, how the person would know it works, and where it stops.
3. **Limits and trade-offs:** money, time, private data, and what may break.

### What to ask

- **Goals are outcomes, not features.** What is true for someone when it works, not what gets built. How to check one can be the person's own judgement: if they say "I'm happy with it" is the test, write that.
- **Never ask what the files answer.** State it, so it can be corrected. The vision, the parts and the patterns are the exception: what a project is changes faster than its files, so those the person confirms.
- **List what does not fit the standard, and do not ask about it.**

### Ending

- The person can say "wrap up". The summary comes next, and the vision and the parts still need their yes. So does the architecture type: not asked yet, it goes in the summary as your recommendation, marked so. Anything else they were asked and left is `Not agreed yet`.
- What you fill in yourself ends in `(proposed)`, and the last summary lists each one. That is how nothing is silently assumed.
- The last round is that summary. Their yes to it is the confirmation grilling waits for.

### The answers

- "Yes" agrees your recommendation. Anything else replaces it, in the person's own words.
- A question left unanswered is still open: ask it in the next round. After a "wrap up" it stays `Not agreed yet`. A recommendation is not an answer.
- A decision you recommended and nobody answered is not written down as made.
