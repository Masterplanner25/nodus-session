# Changelog

## [Unreleased]

## [0.1.0] - 2026-05-31

### Added
- `SessionEntry` — full conversation session state: transcript, metadata, provenance, timestamps, compaction count
- `SessionStore` protocol and `InMemorySessionStore` thread-safe dict-backed implementation
- `SessionPruningPolicy` — age, inactivity, message-count, and per-agent pruning rules with `should_delete()` / `should_compact()`
- `SessionManager` — `get_or_create`, `append_message`, `prune`, `compact` lifecycle operations
- Optional integration with `nodus-state` `SessionKey`; falls back to a minimal stub when nodus-state is not installed
- Zero required dependencies — pure Python stdlib
