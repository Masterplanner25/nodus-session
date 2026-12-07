"""#6: prune() applies the whole policy on any store. Without agent_id it
needs the store's list_all(), and raises if there is none, instead of
silently pruning nothing; the per-agent limit applies either way."""
from datetime import datetime, timedelta, timezone

import pytest

from nodus_session import InMemorySessionStore, SessionKey, SessionManager, SessionPruningPolicy


class DictStore:
    """A SessionStore without list_all(), as a custom store might be."""

    def __init__(self):
        self.rows = {}

    def load(self, key):
        return self.rows.get(key.to_string())

    def save(self, entry):
        self.rows[entry.key.to_string()] = entry

    def delete(self, key):
        return self.rows.pop(key.to_string(), None) is not None

    def list_by_agent(self, agent_id):
        return [e for e in self.rows.values() if e.key.agent_id == agent_id]


class ListingStore(DictStore):
    def list_all(self):
        return list(self.rows.values())


def _seed(store, agents=("bot",), per_agent=3):
    """Per agent: one 30-day-old session and per_agent - 1 fresh ones."""
    manager = SessionManager(store, SessionPruningPolicy(max_age_days=1, max_sessions_per_agent=1))
    old = datetime.now(timezone.utc) - timedelta(days=30)
    for agent in agents:
        for i in range(per_agent):
            entry = manager.get_or_create(SessionKey(agent, channel="slack", peer=f"U{i}"))
            entry.created_at = old if i == 0 else datetime.now(timezone.utc)
            store.save(entry)
    return manager


def _count(store):
    return len(store) if isinstance(store, InMemorySessionStore) else len(store.rows)


@pytest.mark.parametrize("make_store", [InMemorySessionStore, ListingStore])
def test_prune_without_agent_applies_the_whole_policy(make_store):
    store = make_store()
    manager = _seed(store)
    # Through 0.1.1: InMemory deleted 1 (the per-agent limit was skipped).
    assert manager.prune() == 2
    assert _count(store) == 1


@pytest.mark.parametrize("make_store", [InMemorySessionStore, ListingStore, DictStore])
def test_prune_with_agent_is_unchanged(make_store):
    store = make_store()
    assert _seed(store).prune("bot") == 2
    assert _count(store) == 1


def test_the_per_agent_limit_applies_to_each_agent():
    store = InMemorySessionStore()
    manager = _seed(store, agents=("bot", "helper"))
    assert manager.prune() == 4                   # per agent: 1 old + 1 over the limit
    assert sorted(e.key.agent_id for e in store.list_all()) == ["bot", "helper"]


def test_a_store_without_list_all_raises_instead_of_pruning_nothing():
    store = DictStore()
    manager = _seed(store)
    # Through 0.1.1: returned 0 and deleted nothing, whatever the policy.
    with pytest.raises(TypeError, match="DictStore has no list_all"):
        manager.prune()
    assert len(store.rows) == 3


def test_no_policy_still_prunes_nothing_on_any_store():
    assert SessionManager(DictStore()).prune() == 0


def test_the_most_recently_active_session_is_the_one_kept():
    store = InMemorySessionStore()
    manager = SessionManager(store, SessionPruningPolicy(max_sessions_per_agent=1))
    now = datetime.now(timezone.utc)
    for i, minutes_ago in enumerate((5, 1, 10)):
        entry = manager.get_or_create(SessionKey("bot", channel="c", peer=f"U{i}"))
        entry.last_active_at = now - timedelta(minutes=minutes_ago)
        store.save(entry)
    assert manager.prune() == 2
    assert [e.key.peer for e in store.list_all()] == ["U1"]
