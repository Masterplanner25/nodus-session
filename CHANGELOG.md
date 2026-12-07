# Changelog

## [Unreleased]

## [0.2.0] - 2026-12-06

**`prune()` without `agent_id` now applies the whole policy, or raises** (#6). On
`InMemorySessionStore` it now also enforces `max_sessions_per_agent`, so it can delete
more sessions than before. On a store with no `list_all()` it raises `TypeError`,
where it silently deleted nothing. `prune(agent_id=...)` is unchanged. Under the
README's Compatibility rules, deleting more and raising where it returned make the
next release a minor (0.2.0).

### Fixed

- **#6: `prune()` without `agent_id` pruned nothing on other stores, and skipped
  `max_sessions_per_agent`.** With no `agent_id`, `SessionManager.prune()` read the
  store's private `_sessions`, which only `InMemorySessionStore` has. Any other
  `SessionStore` fell through to `list_by_agent("")`, so `prune()` deleted nothing and
  returned 0 whatever the policy. The per-agent limit was also guarded by
  `agent_id is not None`. On the issue's data, the same policy gave four different
  answers (0, 2, 1, 2). Now:
  - `prune()` lists sessions through `list_by_agent(agent_id)`, or, without an agent,
    through the store's new **optional** `list_all()`. `InMemorySessionStore` has one.
    It isn't added to the `SessionStore` protocol, so existing stores still satisfy it;
  - a store without `list_all()` makes `prune()` with no agent raise `TypeError`;
  - the per-agent limit applies to each agent in either case, keeping the most
    recently active sessions;
  - the private-attribute lookup is gone.

### Added

- **`py.typed`.** The package already had type hints, but without this marker mypy
  and other type checkers ignored them in an installed copy.
- **PyPI metadata.** Adds Python 3.13 (CI runs 3.11–3.13), `Typing :: Typed`, and
  Changelog and Issues links. `license` is now the SPDX expression `"MIT"` rather than
  the deprecated `{ text = ... }` table.
- **README: "Compatibility" and "Development".** Lists what nodus-router, Infinity
  Claw and custom stores rely on, and which changes break them.

### Changed

- **SECURITY: 0.1.0 is no longer supported.** It has #2; 0.1.1 is the supported
  release.

## [0.1.1] - 2026-12-05

**`nodus-state` is now a required dependency.** It was an optional extra; an
install without it now gets nodus-state with it, so nothing that worked stops
working. `nodus-session[nodus-state]` still resolves.

### Fixed

- **#2: Without nodus-state, every user of an agent shared one session.**
  When `nodus_state` was not importable, `entry.py` defined a stand-in
  `SessionKey` whose `to_string()` returned only `agent_id`, dropping channel,
  peer and thread. `InMemorySessionStore` keys entries by that string, so two
  peers talking to one agent read and wrote the same transcript. A plain
  `pip install nodus-session`, and `pip install nodus-router[session]`, both
  installed exactly that configuration. The stand-in is gone and nodus-state is
  required, so the key is always the real one.

## [0.1.0] - 2026-05-31

### Added
- `SessionEntry` — full conversation session state: transcript, metadata, provenance, timestamps, compaction count
- `SessionStore` protocol and `InMemorySessionStore` thread-safe dict-backed implementation
- `SessionPruningPolicy` — age, inactivity, message-count, and per-agent pruning rules with `should_delete()` / `should_compact()`
- `SessionManager` — `get_or_create`, `append_message`, `prune`, `compact` lifecycle operations
- Optional integration with `nodus-state` `SessionKey`; falls back to a minimal stub when nodus-state is not installed
- Zero required dependencies — pure Python stdlib

[0.2.0]: https://github.com/Masterplanner25/nodus-session/releases/tag/v0.2.0
[0.1.1]: https://github.com/Masterplanner25/nodus-session/releases/tag/v0.1.1
[0.1.0]: https://pypi.org/project/nodus-session/0.1.0/
