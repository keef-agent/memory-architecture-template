# MEMORY.md — Medium-Term Memory

> **Load in main sessions only.** Not in shared/group contexts (security).
> Updated by the agent. Reviewed periodically by human.

Last updated: <!-- YYYY-MM-DD -->

---

## How This Works

This file stores medium-term memory: lessons learned, key decisions, preferences discovered, and operational history. It bridges the permanent rules in `CORE.md` with the rolling daily context in `CURRENT.md`.

- **Populated by:** `capture.py` (importance ≥ 7 goes to human review first)
- **Rotated:** Never — this accumulates over months
- **Load rule:** Main sessions only. Don't load in group chats or shared contexts.

---

## Key Decisions

<!-- Decisions that shaped the project — why things are the way they are -->

### <!-- Date: YYYY-MM-DD -->
**Decision:** <!-- What was decided -->
**Rationale:** <!-- Why -->
**Outcome:** <!-- What happened as a result -->

---

## Lessons Learned

<!-- Hard-won lessons. The stuff you'd wish you knew on day 1. -->

### <!-- Topic -->
- <!-- What happened, what you learned, don't repeat this -->

---

## User Preferences

<!-- Preferences discovered during sessions. What the human actually wants. -->

- **Communication:** <!-- e.g. Prefers bullet points over prose, hates hedging -->
- **Code style:** <!-- e.g. Wants tests first, dislikes over-engineering -->
- **Workflow:** <!-- e.g. Likes morning briefings, prefers async deploys -->
- <!-- Add more as discovered -->

---

## Operational History

<!-- Major milestones, deploys, incidents. The narrative arc of the project. -->

| Date | Event | Notes |
|------|-------|-------|
| <!-- YYYY-MM-DD --> | <!-- Project started --> | <!-- Initial setup --> |

---

## Known Issues & Workarounds

<!-- Bugs, quirks, and the hacks that tame them -->

### <!-- Issue name -->
**Problem:** <!-- What breaks -->
**Workaround:** <!-- The fix or mitigation -->
**Status:** <!-- Open / Resolved / Accepted -->

---

## Tool & Service Notes

<!-- Specific to your stack. Credentials, quirks, endpoints, rate limits. -->

- <!-- e.g. Deployment server: user@host, SSH key at ~/.ssh/id_deploy -->
- <!-- e.g. OpenAI rate limit: 60 req/min on tier 1 -->
- <!-- Add as you discover them -->

---

## Approved Memories

<!-- Auto-populated by memory pipeline when importance >= 7 and human approves -->
<!-- Format: [YYYY-MM-DD] [importance] content -->

---

*Updated by agent during sessions. Human reviews high-importance captures.*
