#!/usr/bin/env python3
"""List provider entries whose verification dates need review."""

from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re


cutoff = datetime.now(timezone.utc).date() - timedelta(days=90)
due = []
for path in sorted(Path("providers").glob("*/provider.yaml")):
    verified = re.search(r'^last_verified: "?([0-9]{4}-[0-9]{2}-[0-9]{2})"?$',
                         path.read_text(encoding="utf-8"), re.MULTILINE)
    if verified and verified[1] <= cutoff.isoformat():
        repo = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}"
        due.append(f"- {path.parent.name} · {verified[1]} [Catalog entry]({repo}/blob/main/{path})")
with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as report:
    print("### Provider catalog review", file=report)
    print(f"\n{len(due)} entries last verified on or before {cutoff.isoformat()}.\n", file=report)
    print("\n".join(due), file=report)
