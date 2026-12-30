# The general list

**What good code and good tests look like in any project.** The builder reads it before the first test, and the reviewer checks against it. The agreed brief, the project's own tools and written rules, and the `Agreed` opinions for its type all come first. A finding from this list is a judgement, and what tooling already enforces is skipped.

Shortened and changed from [`tdd`](https://github.com/mattpocock/skills/tree/558baad362af1352fb24c7998d758ba15ed8d581/skills/engineering/tdd) and the smell baseline of [`code-review`](https://github.com/mattpocock/skills/tree/558baad362af1352fb24c7998d758ba15ed8d581/skills/engineering/code-review), by Matt Pocock.

## The test-first loop

- **Red before green.** Write one failing test, see it fail, then write only enough code to pass it. No speculative features.
- **One slice at a time:** one behaviour, one test, one small implementation. Writing all the tests first tests what you imagined, not what the code does.
- **Refactoring is not part of the loop.** It belongs to the review.

## What a good test is

It tests behaviour through a public interface, reads like a line of the requirements, and survives a refactor. Which interfaces to test comes from the brief's `Done when`, or from what the issue says should change. Names come from the project's design files.

| Anti-pattern | The tell |
|---|---|
| **Coupled to the implementation:** mocks your own parts, tests private methods, or checks through a side door such as a direct database query | It breaks when you refactor and behaviour has not changed |
| **Tautological:** the expected value is worked out the way the code works it out | It cannot fail. Take expected values from somewhere else: a known literal, a worked example, the brief |
| **Stand-in drift:** a stand-in returns, raises or writes something the real thing never would | It passes against behaviour that does not exist. Copy a recorded response, the documentation or the types |

## Stand-ins

- **Only at the edges:** other people's APIs, time, randomness, sometimes files. Use a test database before a fake one.
- **Never for your own modules.**
- **Pass dependencies in** instead of creating them inside, and give each outside operation its own function rather than one generic call.

## Code smells

Each is a judgement, such as "possible Feature Envy". A project's own rule that endorses one wins.

| Smell | What it is | The usual fix |
|---|---|---|
| **Mysterious Name** | A name that does not say what it does or holds | Rename it. If no honest name comes, the design is unclear |
| **Duplicated Code** | The same shape of logic in more than one place in the change | Extract it, and call it from both |
| **Feature Envy** | A method that uses another object's data more than its own | Move it to the data |
| **Data Clumps** | The same few fields or parameters that keep travelling together | Make them one type |
| **Primitive Obsession** | A string or number standing in for a concept of the domain | Give the concept a small type |
| **Repeated Switches** | The same `switch` or `if` chain on one type in several places | One map or one dispatch that both use |
| **Shotgun Surgery** | One change forces small edits across many files | Gather what changes together |
| **Divergent Change** | One module edited for several unrelated reasons | Split it |
| **Speculative Generality** | Abstraction or hooks for a need the brief does not have | Delete it until the need is real |
| **Message Chains** | Long `a.b().c().d()` walks the caller should not depend on | Hide the walk behind one method |
| **Middle Man** | A class or function that only passes calls on | Call the real one |
| **Refused Bequest** | A subclass that ignores or overrides most of what it inherits | Use composition |
