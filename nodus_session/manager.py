"""SessionManager — full session lifecycle: create, append, prune, compact."""
from __future__ import annotations

from typing import Any, Optional

from .entry import SessionEntry, SessionKey
from .policy import SessionPruningPolicy
from .store import SessionStore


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

        Args:
            agent_id: Limit pruning to sessions for this agent.

        Returns:
            Number of sessions deleted.
        """
        if self._policy is None:
            return 0

        sessions = (
            self._store.list_by_agent(agent_id)
            if agent_id is not None
            else self._store.list_by_agent("")  # all
        )
        # If no agent_id filter, get everything by listing all known sessions
        if agent_id is None:
            # Gather all agents from known sessions and list each
            # (InMemorySessionStore doesn't have a list_all method — iterate via known entries)
            all_sessions = []
            if hasattr(self._store, "_sessions"):
                all_sessions = list(getattr(self._store, "_sessions").values())
            else:
                all_sessions = sessions
            sessions = all_sessions

        deleted = 0
        for entry in sessions:
            if self._policy.should_delete(entry):
                self._store.delete(entry.key)
                deleted += 1

        # max_sessions_per_agent
        if self._policy.max_sessions_per_agent is not None and agent_id is not None:
            remaining = self._store.list_by_agent(agent_id)
            remaining.sort(key=lambda e: e.last_active_at, reverse=True)
            for old in remaining[self._policy.max_sessions_per_agent:]:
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
