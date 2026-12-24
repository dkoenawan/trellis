# Privacy: nothing private goes into a public place

**Anything pushed or posted to a public repository is out for good, so private work never goes there.** This applies to Claude, to skills and to the maintainer.

## What counts as private

- Names of private repositories, their issues, their designs, and private board names or numbers.
- Home directory paths, machine user names and personal email addresses.
- People's names in docs. Write the role, such as the maintainer. A licence, a credit and a commit author keep the name.
- Client or employer information.
- Secrets and tokens.

## Where it applies

Code, docs, commit messages, commit author and committer emails, branch names, issues, pull requests and comments.

## How to follow it

- Commit with a GitHub `noreply` address.
- Use made-up names in examples, such as `acme-app`.
- If it is unclear whether a destination is public, treat it as public.

## Why two layers

A rule that people and models read can be missed. An automated check that knows the private terms catches what the rule misses. The previous version had such a check. **It has not been carried over yet, so for now this rule is checked by hand.** See D5 in the [decisions](solution-design/08-decisions.md).
