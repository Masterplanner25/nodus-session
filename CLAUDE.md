# nodus-session — Claude instructions

## What this is, and where it sits

Conversation-session lifecycle: `SessionEntry` (transcript, metadata, provenance,
timestamps, compaction count), the `SessionStore` protocol with a thread-safe
`InMemorySessionStore`, `SessionPruningPolicy`, and `SessionManager` (`get_or_create`,
`append_message`, `prune`, `compact`). Published to **PyPI** as `nodus-session`. One
required dependency, `nodus-state` (since #2; it was an optional extra through 0.1.0).

How it relates to Nodus:

- It does **not** depend on `nodus-lang` and is **not** a registered dependent (not in
  `tools/nodus_lang_dependents.json` in `C:\dev\Coding Language`).
- **It takes `SessionKey` from nodus-state** (`nodus_session/entry.py`) and re-exports it.
- **nodus-router takes `SessionKey` from here**: `nodus-router[session]` depends on this
  package, and `RouteMatch.session_key` is this package's `SessionKey`.
- `C:\dev\claw` declares `nodus-session>=0.1.0`.

## Running and testing

```powershell
cd C:\dev\nodus-session
& "C:/dev/Coding Language/.venv/Scripts/python.exe" -m pytest -q
```

The language's `.venv` has this package and nodus-state installed editable, so the suite
runs with the real `SessionKey`. Ruff is not configured and runs nowhere; `ruff check .`
currently reports one E702 in `tests/test_session.py`.

**CI** (`.github/workflows/ci.yml`, since 2026-12-06) has two jobs:
- **`test`**, the required status check on `main` (branches up to date, applied to
  admins). It runs:
  - pytest on Python 3.11, 3.12 and 3.13;
  - the build, `twine check`, and `.github/wheel_smoke.py` against the installed wheel.
    The smoke test checks that `SessionKey is nodus_state.SessionKey`, that two peers
    of one agent get separate sessions (#2), and the README examples.

  nodus-state has a single release (0.1.0), so there is no separate floor run. If the
  job is renamed, the protection rule has to change with it.
- **`dependents`**, not required:
  - **nodus-router's whole suite**, which requires this package;
  - **five Infinity Claw session tests**: `test_phase4_milestone::test_session_manager`,
    `test_phase5_milestone::test_session_compaction_config`, and
    `test_aindy_phase10::test_session_persistence_mechanism` / `test_session_independence` /
    `test_lock_per_delegation_session`. Claw's other tests build its gateway, which needs
    LLM credentials.

  Each runs in its own venv with this checkout installed over the PyPI release. Locally
  on 2026-12-06: router 34 passed, claw 5 passed.

`tests/test_session_identity.py` runs one check in a subprocess with `nodus_state` hidden
from the importer: importing this package must fail, not fall back.

## Rules

- **Never reintroduce a fallback `SessionKey`.** Through 0.1.0, `entry.py` defined a stub
  for when nodus-state was absent, and its `to_string()` returned only `agent_id`.
  `InMemorySessionStore` keys entries by `to_string()`, so every user of one agent shared a
  transcript (#2, reproduced: peer `U2` read peer `U1`'s message). nodus-state is required
  now. Session identity must come from the one `SessionKey` definition.
- nodus-router has its own stand-in `SessionKey` in `nodus_router/resolver.py` for when
  this package is absent. Its `to_string()` drops `thread`, so the same hazard exists there
  for thread-scoped sessions.
- A `SessionStore` implementation must keep `load`/`save`/`delete`/`list_by_agent` and
  must not key on anything coarser than the full `SessionKey`. `list_all()` is optional
  and deliberately outside the protocol (#6): `prune()` with no `agent_id` uses it and
  raises `TypeError` without it. Don't reach into a store's private attributes; that
  is how a non-default store used to prune nothing.

## Version: one place

`pyproject.toml` (`version =`). There is no `__version__` and no test pins it. `README.md`
and `llms.txt` carry a status line naming the version; update them when releasing.

## Release

Published on PyPI by hand. 0.1.0 has no tag or GitHub release; 0.1.1 and later do.

1. `CHANGELOG.md` `[Unreleased]` → `[X.Y.Z] - date`; bump `pyproject.toml`.
2. Run the suite. PR to `main` and merge it (`main` requires a PR).
3. Build from a clean `git worktree` of the merged `main` into a scratch directory:
   `python -m build` → `python -m twine check`. Update the README and `llms.txt` status
   lines in the release PR.
4. `python -m twine upload dist/nodus_session-X.Y.Z*`. The account-scoped token lives in
   `~/.pypirc`. **Never write a token into any file in any repo.**
5. Tag `vX.Y.Z` and create the GitHub release **only after** the upload succeeds.
6. Confirm with `python -m pip install nodus-session==X.Y.Z` in a fresh venv. PyPI's JSON
   API and simple index lag for minutes after an upload; that is not a failed upload.

## Repo mechanics

- **Default branch is `main`, and it is protected** (since 2026-12-06): a PR, the `test`
  check and an up-to-date branch are required, for admins too. Branch, PR, the user merges.
- Commit with the `Co-Authored-By: Claude <model you are running> <noreply@anthropic.com>`
  trailer.
- A commit or PR body with `fix`/`close`/`resolve` before `#N` closes issue N on merge, even
  after "not". Only use them for issues the change resolves.
- `CHANGELOG.md` entries go in `[Unreleased]` in the same PR as the change.
- `Session Handoff Summary.md` at the root is gitignored: local notes on where work
  stopped, never committed.
- Write files containing backslashes with the editor tools, not shell heredocs.
