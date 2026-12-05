# nodus-session — Claude instructions

## What this is, and where it sits

Conversation-session lifecycle: `SessionEntry` (transcript, metadata, provenance,
timestamps, compaction count), the `SessionStore` protocol with a thread-safe
`InMemorySessionStore`, `SessionPruningPolicy`, and `SessionManager` (`get_or_create`,
`append_message`, `prune`, `compact`). Published to **PyPI** as `nodus-session`. No required
dependencies; `nodus-state` is the optional `[nodus-state]` extra.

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
runs with the real `SessionKey`. **There is no CI in this repo**: a local run is the only
check before merge. Ruff is not configured and runs nowhere; `ruff check .` currently
reports one E702 in `tests/test_session.py`.

**The suite never runs without nodus-state**, so it does not exercise the fallback below.

## Rules

- **The fallback `SessionKey` in `entry.py` is not equivalent to nodus-state's.** When
  nodus-state is not installed, `entry.py` defines a stub whose `to_string()` returns only
  `agent_id`. `InMemorySessionStore` keys entries by `to_string()`, so every session of one
  agent becomes a single entry: two peers on the same channel share one transcript.
  Reproduced on 2026-12-05 by hiding `nodus_state` from the import system: with it, two
  keys for agent `a` (peers `U1`, `U2`) give two entries; without it, one entry, and `U2`
  sees `U1`'s message. `pip install nodus-session` alone produces that configuration,
  because nodus-state is only an extra. Do not build on the stub's behaviour; a change to
  `SessionKey` handling needs a test with nodus-state absent.
- A `SessionStore` implementation must keep `load`/`save`/`delete`/`list_by_agent` and
  must not key on anything coarser than the full `SessionKey`.

## Version: one place

`pyproject.toml` (`version =`). There is no `__version__` and no test pins it. `README.md`
and `llms.txt` carry a status line naming the version; update them when releasing.

## Release

Published on PyPI by hand; no tags or GitHub releases exist for past versions.

1. `CHANGELOG.md` `[Unreleased]` → `[X.Y.Z] - date`; bump `pyproject.toml`.
2. Run the suite. PR to `main` and merge it (`main` requires a PR).
3. Clear `dist/` (it holds older builds), then `python -m build` from a clean tree and
   `python -m twine check dist/*`.
4. `python -m twine upload dist/nodus_session-X.Y.Z*`. The account-scoped token lives in
   `~/.pypirc`. **Never write a token into any file in any repo.**
5. Tag `vX.Y.Z` and create the GitHub release **only after** the upload succeeds.
6. Confirm with `python -m pip install nodus-session==X.Y.Z` in a fresh venv. PyPI's JSON
   API and simple index lag for minutes after an upload; that is not a failed upload.

## Repo mechanics

- **Default branch is `main`**, and merging requires a PR. Branch, PR, the user merges.
- Commit with the `Co-Authored-By: Claude <model you are running> <noreply@anthropic.com>`
  trailer.
- A commit or PR body with `fix`/`close`/`resolve` before `#N` closes issue N on merge, even
  after "not". Only use them for issues the change resolves.
- `CHANGELOG.md` entries go in `[Unreleased]` in the same PR as the change.
- `Session Handoff Summary.md` at the root is gitignored: local notes on where work
  stopped, never committed.
- Write files containing backslashes with the editor tools, not shell heredocs.
