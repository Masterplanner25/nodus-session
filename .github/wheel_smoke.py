"""Smoke-test the installed wheel. Run by CI from /tmp, so the checkout can't
shadow it.

Checks py.typed and LICENSE ship, nodus-state is the only runtime requirement,
SessionKey is nodus-state's own class (the stand-in removed in #2 must not
come back), two peers of one agent get separate sessions, and the README's
examples give their documented results.
"""
import importlib.metadata
import importlib.resources

import nodus_session
import nodus_state
from nodus_session import (
    InMemorySessionStore, SessionEntry, SessionKey, SessionManager, SessionPruningPolicy,
)

assert "/tmp/wheel-venv/" in nodus_session.__file__, nodus_session.__file__
assert importlib.resources.files("nodus_session").joinpath("py.typed").is_file(), "py.typed missing"
assert any(f.name == "LICENSE" for f in importlib.metadata.files("nodus-session")), "LICENSE missing"
requires = [r for r in (importlib.metadata.requires("nodus-session") or []) if "extra ==" not in r]
assert [r.split(">")[0].split("=")[0].strip() for r in requires] == ["nodus-state"], requires

# Session identity comes from nodus-state, and peers don't share a transcript (#2).
assert SessionKey is nodus_state.SessionKey, SessionKey
manager = SessionManager(InMemorySessionStore())
u1 = SessionKey(agent_id="assistant", channel="web", peer="U1")
u2 = SessionKey(agent_id="assistant", channel="web", peer="U2")
manager.append_message(u1, {"role": "user", "content": "for U1 only"})
assert manager.get_or_create(u2).messages == []

# README: session entries.
store = InMemorySessionStore()
key = SessionKey(agent_id="assistant", channel="web", peer="user-1")
entry = SessionEntry.create(key, provenance={"channel_id": "web"})
entry.append_message({"role": "user", "content": "Hello"})
entry.append_message({"role": "assistant", "content": "Hi there!"})
store.save(entry)
assert len(store.load(key).messages) == 2

# README: session manager.
manager = SessionManager(InMemorySessionStore())
key = SessionKey(agent_id="assistant", channel="api", peer="user-42")
manager.append_message(key, {"role": "user", "content": "What time is it?"})
assert len(manager.get_or_create(key).messages) == 1

# README: pruning policy (nothing to prune in a fresh store).
policy = SessionPruningPolicy(max_age_days=30, max_inactivity_days=7, max_messages=200,
                              max_sessions_per_agent=10)
assert SessionManager(InMemorySessionStore(), policy=policy).prune(agent_id="assistant") == 0

# README: compaction.
for i in range(60):
    manager.append_message(key, {"role": "user", "content": f"message {i}"})
removed = manager.compact(key, strategy=lambda messages: messages[-50:])
assert removed == 11, removed      # 1 earlier message + 60, keeping 50

print("ok", nodus_session.__file__)
