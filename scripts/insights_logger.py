#!/usr/bin/env python3
"""Lightweight 24h/72h/7d insights snapshot & location-mismatch checker."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REGION_CONFLICTS = [
    ("bengaluru", "nagercoil"),
    ("karnataka", "nagercoil"),
    ("malappuram", "nagercoil"),
]


def check_queue_conflicts(queue_path: Path) -> list[dict]:
    items = json.loads(queue_path.read_text(encoding="utf-8"))
    findings = []
    for idx, item in enumerate(items):
        account = str(item.get("account", "")).lower()
        caption = str(item.get("caption", "")).lower()
        for a, b in REGION_CONFLICTS:
            if a in caption and b in caption:
                findings.append({
                    "index": idx,
                    "queue_id": item.get("queue_id"),
                    "account": item.get("account"),
                    "conflict": f"{a} + {b}",
                })
        if "agniayurveda_2026" in account and "+91 73050 60773" not in item.get("caption", ""):
            findings.append({
                "index": idx,
                "queue_id": item.get("queue_id"),
                "account": item.get("account"),
                "conflict": "missing_agni_phone",
            })
    return findings


def main() -> int:
    queue_path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/all_connected_profiles_queue.json")
    out_path = Path(sys.argv[2] if len(sys.argv) > 2 else "data/insights_audit_log.json")
    conflicts = check_queue_conflicts(queue_path)
    report = {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "queue_file": str(queue_path),
        "windows_hours": [24, 72, 168],
        "conflict_count": len(conflicts),
        "conflicts_sample": conflicts[:50],
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"conflict_count": len(conflicts), "log_path": str(out_path)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
