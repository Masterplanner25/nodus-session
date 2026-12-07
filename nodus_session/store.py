"""SessionStore protocol and InMemorySessionStore."""
from __future__ import annotations

import threading
from typing import Optional

try:
    from typing import Protocol, runtime_checkable
except ImportError:
    from typing_extensions import Protocol, runtime_checkable  # type: ignore[assignment]

from .entry import SessionEntry, SessionKey


@runtime_checkable
class SessionStore(Protocol):
    """Persistence layer for session entries."""

    def load(self, key: SessionKey) -> Optional[SessionEntry]: ...
    def save(self, entry: SessionEntry) -> None: ...
    def delete(self, key: SessionKey) -> bool: ...
    def list_by_agent(self, agent_id: str) -> list[SessionEntry]: ...

    # Optional, and not part of the protocol, so existing stores still satisfy
    # it: ``list_all() -> list[SessionEntry]``. ``SessionManager.prune()`` with
    # no ``agent_id`` needs it, and raises TypeError for a store without it.


class InMemorySessionStore:
    """Thread-safe in-process session store for tests and single-process apps."""

    def __init__(self) -> None:
        self._sessions: dict[str, SessionEntry] = {}
        self._lock = threading.Lock()

    def _key_str(self, key: SessionKey) -> str:
        return key.to_string() if hasattr(key, "to_string") else str(key)

    def load(self, key: SessionKey) -> Optional[SessionEntry]:
        with self._lock:
            return self._sessions.get(self._key_str(key))

    def save(self, entry: SessionEntry) -> None:
        with self._lock:
            self._sessions[self._key_str(entry.key)] = entry

    def delete(self, key: SessionKey) -> bool:
        with self._lock:
            return self._sessions.pop(self._key_str(key), None) is not None

    def list_by_agent(self, agent_id: str) -> list[SessionEntry]:
        with self._lock:
            return [
                e for e in self._sessions.values()
                if _agent_id_of(e) == agent_id
            ]

    def list_all(self) -> list[SessionEntry]:
        """Every stored session, for ``SessionManager.prune()`` without an agent."""
        with self._lock:
            return list(self._sessions.values())

    def __len__(self) -> int:
        with self._lock:
            return len(self._sessions)


def _agent_id_of(entry: SessionEntry) -> str:
    key = entry.key
    if hasattr(key, "agent_id"):
        return key.agent_id
    # Fallback: try provenance
    return entry.provenance.get("agent_id", "")
