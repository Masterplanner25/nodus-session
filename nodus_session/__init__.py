"""nodus-session — full session lifecycle for multi-channel AI systems.

Builds on nodus-state's SessionKey and adds: entry lifecycle, transcript
management, pruning policies, and compaction triggers.

Entry:
    SessionEntry         — transcript, metadata, provenance, timestamps
    SessionKey           — re-exported from nodus-state (identifier only)

Store:
    SessionStore         — protocol for persistence backends
    InMemorySessionStore — thread-safe dict-backed store

Policy:
    SessionPruningPolicy — age/inactivity/message-count/per-agent rules
                           should_delete() / should_compact()

Manager:
    SessionManager       — get_or_create, append_message, prune, compact
"""
from .entry import SessionEntry, SessionKey
from .manager import SessionManager
from .policy import SessionPruningPolicy
from .store import InMemorySessionStore, SessionStore

__all__ = [
    "SessionEntry",
    "SessionKey",
    "SessionStore",
    "InMemorySessionStore",
    "SessionPruningPolicy",
    "SessionManager",
]
