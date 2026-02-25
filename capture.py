#!/usr/bin/env python3
"""
capture.py — Memory capture for AI agents.

Works standalone with zero dependencies for basic use.
Set OPENAI_API_KEY or ANTHROPIC_API_KEY to enable LLM importance scoring.

Usage:
    python3 capture.py "Learned: prefer pytest over unittest"
    python3 capture.py "Decision: use Postgres for job queue" --tags decision,architecture
    python3 capture.py "Bug: off-by-one in pagination" --importance 8
    python3 capture.py "Preference: user hates dark mode" --type preference

Output: appended to memory/YYYY-MM-DD.md + stored in memory/store.jsonl

Importance scale (1-10):
    1-3   Trivial (minor notes, low-stakes observations)
    4-6   Routine (normal lessons, standard decisions)
    7-8   Important (significant decisions, hard-won lessons)
    9-10  Critical (security, data loss, identity-level changes)

Entries with importance >= 7 are flagged for human review.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


# ── Config ────────────────────────────────────────────────────────────────────

WORKSPACE = Path(__file__).parent
MEMORY_DIR = WORKSPACE / "memory"
STORE_PATH = MEMORY_DIR / "store.jsonl"
REVIEW_THRESHOLD = 7  # importance >= this → flag for review

MEMORY_TYPES = ["general", "decision", "lesson", "preference", "bug", "tool", "context"]


# ── Core storage ─────────────────────────────────────────────────────────────

def load_store() -> list[dict]:
    """Load all memories from the JSONL store."""
    if not STORE_PATH.exists():
        return []
    memories = []
    with open(STORE_PATH) as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    memories.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return memories


def save_memory(memory: dict) -> None:
    """Append a single memory to the JSONL store."""
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    with open(STORE_PATH, "a") as f:
        f.write(json.dumps(memory) + "\n")


def write_daily_log(memory: dict) -> Path:
    """Append the memory to today's daily markdown log."""
    today = datetime.now().strftime("%Y-%m-%d")
    log_path = MEMORY_DIR / f"{today}.md"

    importance = memory.get("importance", 5)
    stars = "⭐" * min(importance, 5) + ("+" if importance > 5 else "")
    tags = ", ".join(f"`{t}`" for t in memory.get("tags", []))
    tag_str = f" [{tags}]" if tags else ""

    entry = (
        f"\n### {memory['timestamp'][:16]}  {stars}{tag_str}\n"
        f"**Type:** {memory.get('type', 'general')}  "
        f"**Importance:** {importance}/10\n\n"
        f"{memory['content']}\n"
    )

    if not log_path.exists():
        log_path.write_text(f"# Memory Log — {today}\n")

    with open(log_path, "a") as f:
        f.write(entry)

    return log_path


# ── Importance scoring ────────────────────────────────────────────────────────

def score_importance_heuristic(content: str, memory_type: str) -> int:
    """
    Basic heuristic scoring when no LLM is available.
    Returns an importance score 1-10.
    """
    content_lower = content.lower()

    # Type-based baseline
    baselines = {
        "preference": 7,
        "decision":   6,
        "lesson":     6,
        "bug":        5,
        "tool":       5,
        "context":    4,
        "general":    4,
    }
    score = baselines.get(memory_type, 4)

    # Keyword boosts
    critical_keywords = ["security", "breach", "data loss", "delete", "crash", "broken", "critical", "urgent"]
    important_keywords = ["decision", "architecture", "refactor", "deploy", "production", "launch", "preference"]
    minor_keywords = ["typo", "minor", "small", "nit", "trivial", "note"]

    if any(k in content_lower for k in critical_keywords):
        score = max(score, 8)
    elif any(k in content_lower for k in important_keywords):
        score = max(score, 6)
    elif any(k in content_lower for k in minor_keywords):
        score = min(score, 3)

    # Length boost (longer = probably more important)
    if len(content) > 200:
        score = min(score + 1, 10)

    return max(1, min(10, score))


def score_importance_openai(content: str, memory_type: str) -> dict:
    """Score importance using OpenAI API if available."""
    try:
        import openai  # noqa: F401
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            return None

        client = openai.OpenAI(api_key=api_key)
        prompt = f"""You are a memory importance scorer for an AI agent.

Score this memory on importance (1-10) and extract 2-4 tags.

Importance scale:
1-3: Trivial (minor notes, passing observations)
4-6: Routine (normal lessons, standard decisions)  
7-8: Important (significant decisions, hard-won lessons, preferences)
9-10: Critical (security issues, identity changes, data loss risks)

Memory type: {memory_type}
Content: {content}

Respond with JSON only:
{{"importance": <1-10>, "tags": ["tag1", "tag2"], "summary": "<one sentence>"}}"""

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            max_tokens=150,
        )
        return json.loads(response.choices[0].message.content)
    except Exception:
        return None


def score_importance_anthropic(content: str, memory_type: str) -> dict:
    """Score importance using Anthropic API if available."""
    try:
        import anthropic  # noqa: F401
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            return None

        client = anthropic.Anthropic(api_key=api_key)
        prompt = f"""Score this AI agent memory on importance (1-10) and extract tags.

Scale: 1-3=trivial, 4-6=routine, 7-8=important, 9-10=critical
Type: {memory_type}
Content: {content}

JSON only: {{"importance": <1-10>, "tags": ["tag1"], "summary": "<one sentence>"}}"""

        message = client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=150,
            messages=[{"role": "user", "content": prompt}],
        )
        text = message.content[0].text.strip()
        # Extract JSON if wrapped in markdown
        if "```" in text:
            text = text.split("```")[1].lstrip("json").strip()
        return json.loads(text)
    except Exception:
        return None


def score_importance(content: str, memory_type: str, force_importance: int = None) -> tuple[int, list[str], str]:
    """
    Score importance using best available method.
    Returns (importance, tags, summary).
    """
    if force_importance is not None:
        return force_importance, [], content[:120]

    # Try LLM scoring first
    result = score_importance_openai(content, memory_type) or score_importance_anthropic(content, memory_type)

    if result:
        return (
            result.get("importance", 5),
            result.get("tags", []),
            result.get("summary", content[:120]),
        )

    # Fallback: heuristic
    importance = score_importance_heuristic(content, memory_type)
    return importance, [], content[:120]


# ── Main capture function ─────────────────────────────────────────────────────

def capture(
    content: str,
    memory_type: str = "general",
    tags: list[str] = None,
    importance: int = None,
    source: str = "manual",
    session_id: str = None,
) -> dict:
    """
    Capture a memory and store it.

    Args:
        content:      The memory text.
        memory_type:  One of: general, decision, lesson, preference, bug, tool, context
        tags:         List of string tags to attach.
        importance:   Override the importance score (1-10). If None, auto-scored.
        source:       Where this came from (manual, session, cron, heartbeat).
        session_id:   Optional session identifier.

    Returns:
        The stored memory dict.
    """
    if memory_type not in MEMORY_TYPES:
        memory_type = "general"

    scored_importance, auto_tags, summary = score_importance(content, memory_type, importance)

    all_tags = list(set((tags or []) + auto_tags + [memory_type]))

    memory = {
        "id": _generate_id(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "content": content,
        "type": memory_type,
        "importance": scored_importance,
        "tags": all_tags,
        "summary": summary,
        "source": source,
        "session_id": session_id,
        "needs_review": scored_importance >= REVIEW_THRESHOLD,
        "approved": scored_importance < REVIEW_THRESHOLD,  # auto-approve low importance
    }

    save_memory(memory)
    log_path = write_daily_log(memory)

    return memory, log_path


def _generate_id() -> str:
    import hashlib, time
    return hashlib.md5(str(time.time()).encode()).hexdigest()[:12]


# ── Stats & listing ──────────────────────────────────────────────────────────

def list_memories(limit: int = 10, needs_review: bool = False) -> list[dict]:
    """List recent memories, optionally filtered to pending review."""
    memories = load_store()
    if needs_review:
        memories = [m for m in memories if m.get("needs_review") and not m.get("approved")]
    return sorted(memories, key=lambda m: m.get("timestamp", ""), reverse=True)[:limit]


def get_stats() -> dict:
    """Return summary statistics about the memory store."""
    memories = load_store()
    if not memories:
        return {"total": 0}

    by_type = {}
    by_importance = {}
    pending_review = 0

    for m in memories:
        t = m.get("type", "general")
        by_type[t] = by_type.get(t, 0) + 1

        imp = str(m.get("importance", 5))
        by_importance[imp] = by_importance.get(imp, 0) + 1

        if m.get("needs_review") and not m.get("approved"):
            pending_review += 1

    return {
        "total": len(memories),
        "by_type": by_type,
        "by_importance": by_importance,
        "pending_review": pending_review,
    }


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Capture memories for AI agent sessions.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 capture.py "User prefers pytest over unittest"
  python3 capture.py "Switched to Postgres for job queue" --type decision --tags architecture,database
  python3 capture.py "Off-by-one bug in pagination fixed" --type bug --importance 6
  python3 capture.py "Never delete files without --dry-run first" --type lesson --importance 8

Stats & listing:
  python3 capture.py --stats
  python3 capture.py --list
  python3 capture.py --list --needs-review
""",
    )

    parser.add_argument("content", nargs="?", help="Memory content to capture")
    parser.add_argument(
        "--type", "-t",
        choices=MEMORY_TYPES,
        default="general",
        help="Memory type (default: general)",
    )
    parser.add_argument("--tags", help="Comma-separated tags, e.g. --tags decision,architecture")
    parser.add_argument("--importance", "-i", type=int, choices=range(1, 11), metavar="1-10",
                        help="Force importance score (1-10). If omitted, auto-scored.")
    parser.add_argument("--source", default="manual", help="Source label (default: manual)")
    parser.add_argument("--session", help="Session ID to associate with this memory")

    # Sub-commands
    parser.add_argument("--stats", action="store_true", help="Show memory store statistics")
    parser.add_argument("--list", action="store_true", help="List recent memories")
    parser.add_argument("--needs-review", action="store_true", help="Filter --list to pending review only")
    parser.add_argument("--limit", type=int, default=10, help="Number of entries for --list (default: 10)")

    args = parser.parse_args()

    if args.stats:
        stats = get_stats()
        print(f"\n📊 Memory Store Stats")
        print(f"   Total:          {stats['total']}")
        print(f"   Pending review: {stats.get('pending_review', 0)}")
        if stats.get("by_type"):
            print(f"   By type:        {json.dumps(stats['by_type'])}")
        return

    if args.list:
        memories = list_memories(limit=args.limit, needs_review=args.needs_review)
        if not memories:
            print("No memories found.")
            return
        for m in memories:
            review_flag = " ⚠️ NEEDS REVIEW" if m.get("needs_review") and not m.get("approved") else ""
            print(f"\n[{m['timestamp'][:10]}] [{m['type']}] importance={m['importance']}{review_flag}")
            print(f"  {m['content'][:120]}")
        return

    if not args.content:
        parser.print_help()
        sys.exit(1)

    tags = [t.strip() for t in args.tags.split(",")] if args.tags else []

    memory, log_path = capture(
        content=args.content,
        memory_type=args.type,
        tags=tags,
        importance=args.importance,
        source=args.source,
        session_id=args.session,
    )

    # LLM status
    has_openai = bool(os.environ.get("OPENAI_API_KEY"))
    has_anthropic = bool(os.environ.get("ANTHROPIC_API_KEY"))
    scoring_method = "LLM" if (has_openai or has_anthropic) else "heuristic"

    print(f"\n✅ Memory captured")
    print(f"   ID:          {memory['id']}")
    print(f"   Type:        {memory['type']}")
    print(f"   Importance:  {memory['importance']}/10  ({scoring_method})")
    print(f"   Tags:        {', '.join(memory['tags']) or 'none'}")
    print(f"   Log:         {log_path}")

    if memory.get("needs_review"):
        print(f"\n⚠️  Importance >= {REVIEW_THRESHOLD} — flagged for human review")
        print(f"   Approve with: python3 capture.py --approve {memory['id']}")


if __name__ == "__main__":
    main()
