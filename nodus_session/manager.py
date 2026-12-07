"""SessionManager — full session lifecycle: create, append, prune, compact."""
from __future__ import annotations

from typing import Any, Optional

from .entry import SessionEntry, SessionKey
from .policy import SessionPruningPolicy
from .store import SessionStore, _agent_id_of as _agent_of


class SessionManager:
    """Manage session lifecycle.

    Args:
        store:  Backend persistence for session entries.
        policy: Optional pruning/compaction policy applied on ``prune()``.
    """

    def __init__(
        self,
        store: SessionStore,
        policy: Optional[SessionPruningPolicy] = None,
    ) -> None:
        self._store = store
        self._policy = policy

    def get_or_create(
        self,
        key: SessionKey,
        provenance: dict[str, Any] | None = None,
    ) -> SessionEntry:
        """Load an existing session or create a new one.

        Args:
            key:        Session identity.
            provenance: Metadata about how the session was created
                        (``{channel_id, peer_id, agent_id}``).
        """
        entry = self._store.load(key)
        if entry is None:
            entry = SessionEntry.create(key, provenance=provenance)
            self._store.save(entry)
        return entry

    def append_message(self, key: SessionKey, message: dict[str, Any]) -> None:
        """Append *message* to the session transcript.

        Creates the session if it does not exist.
        """
        entry = self.get_or_create(key)
        entry.append_message(message)
        self._store.save(entry)

    def prune(self, agent_id: str | None = None) -> int:
        """Delete sessions that violate the policy.

        First every session older than ``max_age_days`` or inactive for longer
        than ``max_inactivity_days``; then, per agent, all but the
        ``max_sessions_per_agent`` most recently active.

        Args:
            agent_id: Only this agent's sessions (via ``list_by_agent``). When
                None, every session in the store, which needs the store's
                optional ``list_all()``.

        Returns:
            Number of sessions deleted.

        Raises:
            TypeError: *agent_id* is None and the store has no ``list_all()``.
                Through 0.1.1 that case pruned nothing and returned 0, and
                without *agent_id* the per-agent limit was skipped even on
                ``InMemorySessionStore`` (#6).
        """
        if self._policy is None:
            return 0

        if agent_id is not None:
            sessions = self._store.list_by_agent(agent_id)
        else:
            list_all = getattr(self._store, "list_all", None)
            if list_all is None:
                raise TypeError(
                    f"{type(self._store).__name__} has no list_all(), so prune() can't "
                    "see every session: pass agent_id, or give the store a list_all()"
                )
            sessions = list_all()

        deleted = 0
        survivors: dict[str, list[SessionEntry]] = {}
        for entry in sessions:
            if self._policy.should_delete(entry):
                self._store.delete(entry.key)
                deleted += 1
            else:
                survivors.setdefault(_agent_of(entry), []).append(entry)

        limit = self._policy.max_sessions_per_agent
        if limit is not None:
            for entries in survivors.values():
                entries.sort(key=lambda e: e.last_active_at, reverse=True)
                for old in entries[limit:]:
                    self._store.delete(old.key)
                    deleted += 1

        return deleted

    def compact(self, key: SessionKey, strategy: Any) -> int:
        """Run a compaction strategy on *key*'s transcript.

        Args:
            key:      Session to compact.
            strategy: A ``CompactionStrategy`` (from nodus-context) or any
                      callable ``(messages) → messages``.

        Returns:
            Number of messages removed.
        """
        entry = self._store.load(key)
        if entry is None:
            return 0
        before = len(entry.messages)
        # Strategy accepts list[dict] (session messages, not ContextMessages)
        if callable(strategy):
            entry.messages = list(strategy(entry.messages))
        else:
            entry.messages = list(strategy.compact(entry.messages))
        entry.compaction_count += 1
        self._store.save(entry)
        return before - len(entry.messages)
