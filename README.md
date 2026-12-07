# nodus-session

> **Status:** v0.1.1 — published on [PyPI](https://pypi.org/project/nodus-session/).

Full session lifecycle for multi-channel AI systems. Manages conversation
entries, transcripts, pruning, and compaction. Pure Python; its one
dependency is `nodus-state`, which defines the `SessionKey` every session is
stored under.

## Install

```bash
pip install nodus-session
```

## Usage

### Session entries

```python
from nodus_session import SessionEntry, SessionKey, InMemorySessionStore

store = InMemorySessionStore()

key = SessionKey(agent_id="assistant", channel="web", peer="user-1")
entry = SessionEntry.create(key, provenance={"channel_id": "web"})
entry.append_message({"role": "user", "content": "Hello"})
entry.append_message({"role": "assistant", "content": "Hi there!"})
store.save(entry)
```

### Session manager

```python
from nodus_session import SessionManager, InMemorySessionStore, SessionKey

store = InMemorySessionStore()
manager = SessionManager(store)

key = SessionKey(agent_id="assistant", channel="api", peer="user-42")
manager.append_message(key, {"role": "user", "content": "What time is it?"})

entry = manager.get_or_create(key)
print(len(entry.messages))  # 1
```

### Pruning policy

```python
from nodus_session import SessionManager, SessionPruningPolicy, InMemorySessionStore

policy = SessionPruningPolicy(
    max_age_days=30,
    max_inactivity_days=7,
    max_messages=200,
    max_sessions_per_agent=10,
)
manager = SessionManager(InMemorySessionStore(), policy=policy)

# Delete sessions that violate the policy
deleted = manager.prune(agent_id="assistant")
```

`prune()` deletes sessions older than `max_age_days` or inactive for longer
than `max_inactivity_days`, then keeps only each agent's `max_sessions_per_agent`
most recently active sessions. With `agent_id` it works on that agent's sessions
(`list_by_agent`); without it, on every session in the store, which needs the
store's optional `list_all()` method (`InMemorySessionStore` has one). A store
without `list_all()` makes `prune()` with no `agent_id` raise `TypeError`, rather
than prune nothing. Through 0.1.1, `prune()` with no `agent_id` skipped the
per-agent limit, and on a store other than `InMemorySessionStore` deleted nothing
at all (#6).

It never compacts: `max_messages` is read only by `policy.should_compact(entry)`,
which you call yourself before `compact()`.

### Compaction

```python
from nodus_session import SessionManager, InMemorySessionStore, SessionKey

manager = SessionManager(InMemorySessionStore())
key = SessionKey(agent_id="assistant", channel="api", peer="user-42")
for i in range(60):
    manager.append_message(key, {"role": "user", "content": f"message {i}"})

# Pass any callable (messages: list[dict]) -> list[dict]
def keep_last_50(messages):
    return messages[-50:]

removed = manager.compact(key, strategy=keep_last_50)
print(f"Compacted {removed} messages")
```

```
Compacted 10 messages
```

`strategy` may also be an object with a `compact(messages)` method. A session
that does not exist returns `0`.

## Compatibility

What code depends on:
- **`SessionKey`, and that it is nodus-state's.** nodus-router's
  `RouteMatch.session_key` is this package's `SessionKey`, and sessions are stored
  under the key's full `to_string()`. Anything coarser makes different users share a
  transcript, which is what happened through 0.1.0 when nodus-state was missing (#2).
- **The `SessionStore` protocol** (`load`, `save`, `delete`, `list_by_agent`), which
  custom stores implement. `list_all()` is optional: only `prune()` without an
  `agent_id` needs it.
- **`SessionManager` and `SessionEntry`**: their methods and fields. Infinity Claw's
  session manager wraps `SessionManager`.
- **What `prune()` and `compact()` delete**, since it can't be undone.

CI's `dependents` job runs nodus-router's suite and Infinity Claw's session tests
against every change here.

**What counts as breaking:**

| Change | Effect on existing code | Kind |
|---|---|---|
| A public name, method or field removed or renamed | Callers break | Breaking |
| A method added to `SessionStore`, or a signature changed | Custom stores no longer satisfy it | Breaking |
| How a session is keyed | Stored sessions are no longer found, or are shared | Breaking |
| `prune()` or `compact()` deletes more, or different, data | Data callers expected to keep is lost | Breaking (behaviour) |
| A new optional argument, field or method | None | Compatible |

Before 1.0, a compatible change takes a patch release and a breaking change a
minor release (0.x → 0.x+1). A breaking change's CHANGELOG entry opens by saying
what breaks.

## Development

```bash
pip install -e ".[dev]"
pytest -q
```

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and
[CHANGELOG.md](CHANGELOG.md).

## License

MIT — see [LICENSE](LICENSE).
