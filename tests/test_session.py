from __future__ import annotations
from datetime import datetime, timezone, timedelta
from nodus_session import (
    InMemorySessionStore, SessionEntry, SessionKey,
    SessionManager, SessionPruningPolicy,
)


def _key(agent="main", channel="slack", peer="U1"):
    return SessionKey(agent_id=agent, channel=channel, peer=peer)


# ── SessionEntry ──────────────────────────────────────────────────────────────

def test_create_entry():
    k = _key()
    e = SessionEntry.create(k, provenance={"channel_id": "slack"})
    assert e.key is k
    assert len(e.messages) == 0
    assert e.compaction_count == 0
    assert e.provenance["channel_id"] == "slack"


def test_append_message_adds_timestamp():
    e = SessionEntry.create(_key())
    e.append_message({"role": "user", "content": "hi"})
    assert len(e.messages) == 1
    assert "timestamp" in e.messages[0]


def test_touch_updates_last_active():
    e = SessionEntry.create(_key())
    before = e.last_active_at
    import time; time.sleep(0.01)
    e.touch()
    assert e.last_active_at > before


# ── InMemorySessionStore ──────────────────────────────────────────────────────

def test_store_save_and_load():
    store = InMemorySessionStore()
    k = _key()
    e = SessionEntry.create(k)
    store.save(e)
    loaded = store.load(k)
    assert loaded is e


def test_store_load_unknown_returns_none():
    assert InMemorySessionStore().load(_key()) is None


def test_store_delete():
    store = InMemorySessionStore()
    k = _key()
    store.save(SessionEntry.create(k))
    assert store.delete(k) is True
    assert store.load(k) is None


def test_store_list_by_agent():
    store = InMemorySessionStore()
    k1 = SessionKey(agent_id="main", channel="slack", peer="U1")
    k2 = SessionKey(agent_id="main", channel="discord", peer="D2")
    k3 = SessionKey(agent_id="research", channel="slack", peer="U3")
    for k in (k1, k2, k3):
        store.save(SessionEntry.create(k, provenance={"agent_id": k.agent_id}))
    main_sessions = store.list_by_agent("main")
    assert len(main_sessions) == 2


# ── SessionPruningPolicy ──────────────────────────────────────────────────────

def test_policy_should_delete_old():
    policy = SessionPruningPolicy(max_age_days=1)
    old_time = datetime.now(timezone.utc) - timedelta(days=2)
    e = SessionEntry.create(_key())
    e.created_at = old_time
    assert policy.should_delete(e) is True


def test_policy_should_not_delete_recent():
    policy = SessionPruningPolicy(max_age_days=30)
    e = SessionEntry.create(_key())
    assert policy.should_delete(e) is False


def test_policy_should_compact_over_limit():
    policy = SessionPruningPolicy(max_messages=3)
    e = SessionEntry.create(_key())
    for i in range(4):
        e.append_message({"role": "user", "content": str(i)})
    assert policy.should_compact(e) is True


def test_policy_no_compact_under_limit():
    policy = SessionPruningPolicy(max_messages=10)
    e = SessionEntry.create(_key())
    e.append_message({"role": "user", "content": "hi"})
    assert policy.should_compact(e) is False


# ── SessionManager ────────────────────────────────────────────────────────────

def test_manager_get_or_create():
    mgr = SessionManager(InMemorySessionStore())
    k = _key()
    e1 = mgr.get_or_create(k)
    e2 = mgr.get_or_create(k)
    assert e1 is e2   # same instance returned


def test_manager_append_message():
    mgr = SessionManager(InMemorySessionStore())
    k = _key()
    mgr.append_message(k, {"role": "user", "content": "hello"})
    e = mgr.get_or_create(k)
    assert len(e.messages) == 1
    assert e.messages[0]["content"] == "hello"


def test_manager_prune_old():
    store = InMemorySessionStore()
    policy = SessionPruningPolicy(max_inactivity_days=0)
    mgr = SessionManager(store, policy=policy)
    k = _key()
    e = mgr.get_or_create(k, provenance={"agent_id": "main"})
    # Force last_active to be in the past
    e.last_active_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    store.save(e)
    deleted = mgr.prune(agent_id="main")
    assert deleted >= 1
    assert store.load(k) is None


def test_manager_compact():
    mgr = SessionManager(InMemorySessionStore())
    k = _key()
    for i in range(5):
        mgr.append_message(k, {"role": "user", "content": str(i)})
    # Strategy that keeps only last 2 messages
    removed = mgr.compact(k, strategy=lambda msgs: msgs[-2:])
    assert removed == 3
    e = mgr.get_or_create(k)
    assert len(e.messages) == 2
    assert e.compaction_count == 1
