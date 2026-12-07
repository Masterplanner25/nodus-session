# Security Policy

## Supported versions

Fixes go into a new release of the latest minor version. They are not backported.

| Version | Supported |
|---|---|
| 0.2.x | Yes |
| 0.1.1 | No: `prune()` without `agent_id` deletes nothing on a store other than `InMemorySessionStore`, and skips the per-agent limit (#6) |
| 0.1.0 | No: without nodus-state installed, every user of an agent shares one session transcript (#2); fixed in 0.1.1 |

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities.

Report privately to: **shawnknight@the-master-plan.com**

Include a description, steps to reproduce, and potential impact.
You will receive a response within 72 hours.
