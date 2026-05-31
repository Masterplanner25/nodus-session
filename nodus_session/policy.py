"""SessionPruningPolicy — rules for evicting old or inactive sessions."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from typing import Optional

from .entry import SessionEntry


@dataclass
class SessionPruningPolicy:
    """Rules for evicting sessions that exceed configured thresholds.

    All constraints are optional; None = no limit on that dimension.

    Attributes
    ----------
    max_age_days:           Delete sessions older than this many days.
    max_inactivity_days:    Delete sessions inactive for this many days.
    max_messages:           Compact sessions with more messages than this.
    max_sessions_per_agent: Keep only the N most-recently-active sessions per agent.
    """

    max_age_days: Optional[int] = None
    max_inactivity_days: Optional[int] = None
    max_messages: Optional[int] = None
    max_sessions_per_agent: Optional[int] = None

    def should_delete(self, entry: SessionEntry) -> bool:
        """Return True if *entry* should be deleted by this policy."""
        now = datetime.now(timezone.utc)

        if self.max_age_days is not None:
            age = now - entry.created_at.replace(tzinfo=timezone.utc) if entry.created_at.tzinfo is None \
                else now - entry.created_at
            if age > timedelta(days=self.max_age_days):
                return True

        if self.max_inactivity_days is not None:
            last = entry.last_active_at
            if last.tzinfo is None:
                last = last.replace(tzinfo=timezone.utc)
            inactivity = now - last
            if inactivity > timedelta(days=self.max_inactivity_days):
                return True

        return False

    def should_compact(self, entry: SessionEntry) -> bool:
        """Return True if *entry*'s transcript should be compacted."""
        if self.max_messages is not None:
            return len(entry.messages) > self.max_messages
        return False
