"""SessionEntry — the full state of one conversation session."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

try:
    from nodus_state import SessionKey
except ImportError:
    # Fallback when nodus-state isn't installed (for minimal test environments)
    from dataclasses import dataclass as _dc
    @_dc
    class SessionKey:  # type: ignore[no-redef]
        agent_id: str
        channel: str | None = None
        peer: str | None = None
        thread: str | None = None
        def to_string(self): return self.agent_id
        @classmethod
        def from_string(cls, raw): return cls(agent_id=raw)


@dataclass
class SessionEntry:
    """Full state of one conversation session.

    Attributes
    ----------
    key:              Structured session identity (from nodus-state).
    created_at:       UTC timestamp when the session was first created.
    last_active_at:   UTC timestamp of the last message or activity.
    messages:         Ordered transcript: ``[{role, content, timestamp, ...}]``.
    metadata:         Arbitrary session metadata dict.
    provenance:       How the session was created: ``{channel_id, peer_id, agent_id}``.
    compaction_count: Number of times the transcript has been compacted.
    """

    key: "SessionKey"
    created_at: datetime
    last_active_at: datetime
    messages: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    provenance: dict[str, Any] = field(default_factory=dict)
    compaction_count: int = 0

    @classmethod
    def create(
        cls,
        key: "SessionKey",
        *,
        provenance: dict[str, Any] | None = None,
    ) -> "SessionEntry":
        now = datetime.now(timezone.utc)
        return cls(
            key=key,
            created_at=now,
            last_active_at=now,
            provenance=dict(provenance or {}),
        )

    def touch(self) -> None:
        """Update last_active_at to now."""
        self.last_active_at = datetime.now(timezone.utc)

    def append_message(self, message: dict[str, Any]) -> None:
        """Append *message* to the transcript and touch the session."""
        if "timestamp" not in message:
            message = dict(message, timestamp=datetime.now(timezone.utc).isoformat())
        self.messages.append(message)
        self.touch()
