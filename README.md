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
than `max_inactivity_days`, then, when `agent_id` is given, keeps only that
agent's `max_sessions_per_agent` most recently active sessions. It never
compacts: `max_messages` is read only by `policy.should_compact(entry)`, which
you call yourself before `compact()`. `prune()` with no `agent_id` skips the
per-agent limit.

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
