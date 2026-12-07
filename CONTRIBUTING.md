# Contributing to nodus-session

## Setup

```bash
git clone https://github.com/Masterplanner25/nodus-session.git
cd nodus-session
pip install -e ".[dev]"
```

## Running tests

```bash
pytest tests/ -q
```

## Code style

- Python 3.11+
- One required dependency, `nodus-state` (it defines `SessionKey`); add no others
- Type hints on all public functions and classes

## Changing the API or behaviour

Read [Compatibility](README.md#compatibility) in the README before changing
`SessionKey` handling, the `SessionStore` protocol, a public method, or what
`prune()` and `compact()` delete. Session identity must come from nodus-state's
`SessionKey`, never a stand-in: a coarser key makes users share a transcript (#2).
In the PR, say what existing callers and stores will see.

## Submitting changes

`main` is protected. Every change goes through a pull request, including the
maintainer's.

1. Fork the repo, or create a branch from `main`.
2. Add tests for any new behaviour.
3. Add an entry under `## [Unreleased]` in `CHANGELOG.md`, in the same PR.
4. Open a pull request saying what changes and why.
5. CI (`.github/workflows/ci.yml`) runs two jobs:
   - **`test`**:
     - pytest on Python 3.11, 3.12 and 3.13;
     - builds the wheel and sdist and checks them with `twine check`;
     - installs the wheel and runs `.github/wheel_smoke.py`: the README examples,
       and the check that two users of one agent get separate sessions.
   - **`dependents`**: nodus-router's suite and Infinity Claw's session tests
     against your branch.

   The PR can merge only when `test` passes and the branch is up to date with
   `main`. Use "Update branch" on the PR if it falls behind. `dependents` isn't
   required, but a failure there means a dependent would break.
