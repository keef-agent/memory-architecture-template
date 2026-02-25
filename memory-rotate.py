#!/usr/bin/env python3
"""
memory-rotate.py — Rotate CURRENT.md into the weekly archive.

Usage:
    python3 memory-rotate.py              # only rotates if CURRENT.md is >7 days old
    python3 memory-rotate.py --force      # rotates immediately regardless of date
    python3 memory-rotate.py --status     # show rotation status without rotating

What it does:
    1. Reads CURRENT.md and checks the "Archive after:" header date.
    2. If past due (or --force), archives to memory/archive/YYYY-MM-DD.md.
    3. Resets CURRENT.md with a fresh empty header.
    4. Prints a summary.

CURRENT.md header format (required):
    # CURRENT.md — Rolling Context (auto-updated)
    Last updated: YYYY-MM-DD
    Archive after: YYYY-MM-DD (7 days from last update)
"""

import argparse
import os
import re
import sys
from datetime import datetime, date, timedelta
from pathlib import Path


WORKSPACE = Path(__file__).parent
CURRENT_PATH = WORKSPACE / "CURRENT.md"
ARCHIVE_DIR = WORKSPACE / "memory" / "archive"


def parse_header_date(content: str, field: str) -> date | None:
    """Extract a YYYY-MM-DD date from a header field like 'Last updated: YYYY-MM-DD'."""
    match = re.search(rf"{re.escape(field)}:\s*(\d{{4}}-\d{{2}}-\d{{2}})", content)
    if match:
        return datetime.strptime(match.group(1), "%Y-%m-%d").date()
    return None


def fresh_current(today: date) -> str:
    """Generate a fresh CURRENT.md with updated header and empty sections."""
    archive_after = today + timedelta(days=7)
    return (
        f"# CURRENT.md — Rolling Context (auto-updated)\n"
        f"Last updated: {today.isoformat()}\n"
        f"Archive after: {archive_after.isoformat()} (7 days from last update)\n"
        f"\n"
        f"> Load in main sessions only. Rotated weekly.\n"
        f"\n"
        f"## Recent Timeline\n\n"
        f"*(rotated — see memory/archive/ for previous context)*\n"
        f"\n"
        f"## Active Projects\n\n"
        f"*(no active projects — add as work begins)*\n"
        f"\n"
        f"## Current State / In Progress\n\n"
        f"*(nothing in progress)*\n"
        f"\n"
        f"## Open Questions\n\n"
        f"*(none)*\n"
    )


def get_archive_path(content: str, today: date) -> Path:
    """Determine the archive file path, avoiding overwrites."""
    last_updated = parse_header_date(content, "Last updated") or today
    archive_name = f"{last_updated.isoformat()}.md"
    archive_path = ARCHIVE_DIR / archive_name

    # Avoid overwriting existing archive
    if archive_path.exists():
        archive_name = f"{last_updated.isoformat()}-{today.isoformat()}.md"
        archive_path = ARCHIVE_DIR / archive_name

    return archive_path


def rotate(content: str, today: date, force: bool = False) -> tuple[bool, str]:
    """
    Perform the rotation if needed.
    Returns (rotated: bool, message: str).
    """
    archive_after = parse_header_date(content, "Archive after")

    if not force:
        if archive_after is None:
            return False, (
                "⚠️  No 'Archive after:' date found in CURRENT.md.\n"
                "   Add this line to the header:\n"
                "   Archive after: YYYY-MM-DD\n"
                "   Or use --force to rotate anyway."
            )
        if today < archive_after:
            days_left = (archive_after - today).days
            return False, (
                f"⏭️  Not yet due for rotation (due {archive_after}, {days_left} day(s) remaining).\n"
                f"   Use --force to rotate now."
            )

    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    archive_path = get_archive_path(content, today)

    # Write archive
    with open(archive_path, "w") as f:
        f.write(f"<!-- Archived from CURRENT.md on {today.isoformat()} -->\n\n")
        f.write(content)

    # Reset CURRENT.md
    with open(CURRENT_PATH, "w") as f:
        f.write(fresh_current(today))

    return True, (
        f"✅ Rotated CURRENT.md\n"
        f"   Archive: {archive_path}\n"
        f"   Next rotation due: {(today + timedelta(days=7)).isoformat()}"
    )


def status(content: str, today: date) -> str:
    """Return rotation status without rotating."""
    last_updated = parse_header_date(content, "Last updated")
    archive_after = parse_header_date(content, "Archive after")

    lines = ["📋 CURRENT.md Status"]
    lines.append(f"   Last updated:  {last_updated or 'unknown'}")
    lines.append(f"   Archive after: {archive_after or 'not set'}")

    archives = sorted(ARCHIVE_DIR.glob("*.md")) if ARCHIVE_DIR.exists() else []
    lines.append(f"   Archives:      {len(archives)} file(s) in memory/archive/")

    if archive_after:
        if today >= archive_after:
            lines.append(f"   Status:        ⚠️  OVERDUE — run memory-rotate.py to rotate")
        else:
            days_left = (archive_after - today).days
            lines.append(f"   Status:        ✅ OK ({days_left} day(s) until rotation)")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Rotate CURRENT.md into memory/archive/.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 memory-rotate.py              # auto-rotate if overdue
  python3 memory-rotate.py --force      # rotate now regardless of date
  python3 memory-rotate.py --status     # check status
""",
    )
    parser.add_argument("--force", action="store_true", help="Rotate immediately, ignoring the date check.")
    parser.add_argument("--status", action="store_true", help="Show rotation status without rotating.")
    args = parser.parse_args()

    if not CURRENT_PATH.exists():
        print(f"❌ CURRENT.md not found at {CURRENT_PATH}", file=sys.stderr)
        sys.exit(1)

    content = CURRENT_PATH.read_text()
    today = date.today()

    if args.status:
        print(status(content, today))
        return

    rotated, message = rotate(content, today, force=args.force)
    print(message)
    sys.exit(0 if rotated or not args.force else 1)


if __name__ == "__main__":
    main()
