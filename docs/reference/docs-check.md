# The docs check

**A script that fails a pull request when a project's docs break the [documentation standard](documentation-standard.md), or when it targets another branch than the default one.** It tests the shape of the docs, not whether they are true. A review does that.

## What it tests

| Rule | Passes | Fails |
|---|---|---|
| 1. Pages sit in the right folder | `docs/how-to/deploy.md` | `docs/notes/deploy.md`, or a tenth page in `solution-design/` |
| 2. All design files are there | The files the [solution design standard](solution-design-standard.md#the-structure) names | A missing or empty one |
| 3. No unfinished template text | A real sentence | `Not agreed yet` outside code, in `docs/` or `README.md` |
| 4. Every link leads somewhere | A file, folder or heading that exists | A missing one, in `docs/`, `README.md` or `CLAUDE.md` |
| 5. A pull request targets the default branch | One into `main`, when that is the default | One into any other branch, such as another pull request's |

- Rule 1 covers every file under `docs/`, not only pages, apart from hidden ones.
- Rule 4 does not follow web addresses.
- Rule 5 has no exceptions, and applies only to a pull request. A push, or a run on your machine without `--into`, is not held to it.
- After you change a pull request's base, push a commit. GitHub does not run the check again for the change itself, so until then it keeps its old result, pass or fail.
- Pages are `.md` files.
- A line indented as code is still read. Put code examples in fences.

**It also warns, without failing:**

- When `05-architecture.md` names no [architecture type](good-code.md#architecture-types), or more than one. It looks for the name of a type linked to the good code page, or the words "none of the architecture types". See [how to choose one](../how-to/choose-the-architecture.md).
- When code cited by an Archify architecture drawing in `solution-design/` has changed and the drawing has not, or when cited code is gone.

## Set it up

A project adds `.github/workflows/trellis.yml`:

```yaml
name: trellis
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  docs:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 2
      - uses: dkoenawan/trellis/check@main
```

`@main` moves to a version tag at the first release.

A pull request can change its own check, so read any change to `trellis.yml` when you review.

A failed check shows on the pull request. It stops the merge only when a GitHub branch rule requires it, which needs a public repository or a paid plan. Such a rule on the default branch does not cover a pull request into another branch, so there rule 5 only shows.

## Exceptions

An old folder or file that tooling still needs can skip rules 1 and 4, but not 2 or 3. List it under the check step, one per line, each with the issue that will clear it:

```yaml
      - uses: dkoenawan/trellis/check@main
        with:
          exceptions: |
            docs/sessions/ #12
```

The workflow file must be named `trellis.yml`, because the script reads the list from it.

## Run it yourself

From a copy of Trellis:

```sh
python3 check/trellis_check.py path/to/project --base origin/main
```

It needs Python 3 and git, and nothing else. It exits with 0 when the docs pass, 1 when they fail, and 2 when it cannot run.

The same script prints the opinions for a project's type, which the skills read before they write a design. It checks nothing then:

```sh
python3 check/trellis_check.py path/to/project --opinions
python3 check/trellis_check.py path/to/project --opinions "knowledge vault"
```
