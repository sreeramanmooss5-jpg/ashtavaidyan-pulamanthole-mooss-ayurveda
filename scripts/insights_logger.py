#!/usr/bin/env python3
"""24h/72h/168h insights snapshot store, Tamil/location guard, and UTM funnel helper."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

REGION_CONFLICTS = [
    ("bengaluru", "nagercoil"),
    ("karnataka", "nagercoil"),
    ("malappuram", "nagercoil"),
    ("perinthalmanna", "nagercoil"),
    ("kozhikode", "nagercoil"),
]

PROHIBITED_CLAIMS = [
    "100% cure",
    "guaranteed cure",
    "nabh certified",
    "diamond certified",
    "moossy",
]

SERVICE_LOCATIONS = {
    "kerala": ["malappuram", "perinthalmanna", "pattambi", "palakkad", "kozhikode", "pulamanthole"],
    "nagercoil": ["nagercoil", "kanyakumari", "kottar"],
}

WHATSAPP_NUMBERS = {
    "default": "919778004082",
    "agniayurveda_2026": "917305060773",
    "vedic.bloom": "919447266229",
}


def has_tamil_script(text: str) -> bool:
    return any("\u0b80" <= ch <= "\u0bff" for ch in text)


def build_whatsapp_utm_link(account: str, campaign: str, content_id: str) -> str:
    acc_key = account.lower().lstrip("@")
    phone = WHATSAPP_NUMBERS.get(acc_key, WHATSAPP_NUMBERS["default"])
    params = {
        "utm_source": "meta_organic",
        "utm_medium": "social",
        "utm_campaign": campaign,
        "utm_content": content_id,
    }
    return f"https://wa.me/{phone}?{urlencode(params)}"


def validate_queue_item(idx: int, item: dict) -> list[dict]:
    findings: list[dict] = []
    account = str(item.get("account", "")).lower()
    caption = str(item.get("caption", ""))
    cap_low = caption.lower()

    for a, b in REGION_CONFLICTS:
        if a in cap_low and b in cap_low:
            findings.append({
                "index": idx,
                "queue_id": item.get("queue_id"),
                "account": item.get("account"),
                "severity": "high",
                "rule": "region_bleed",
                "detail": f"{a} + {b}",
            })

    for phrase in PROHIBITED_CLAIMS:
        if phrase in cap_low:
            findings.append({
                "index": idx,
                "queue_id": item.get("queue_id"),
                "account": item.get("account"),
                "severity": "high",
                "rule": "prohibited_claim",
                "detail": phrase,
            })

    if "agniayurveda_2026" in account:
        if "+91 73050 60773" not in caption:
            findings.append({
                "index": idx,
                "queue_id": item.get("queue_id"),
                "account": item.get("account"),
                "severity": "high",
                "rule": "missing_agni_phone",
                "detail": "+91 73050 60773",
            })
        if caption.strip() and not has_tamil_script(caption):
            findings.append({
                "index": idx,
                "queue_id": item.get("queue_id"),
                "account": item.get("account"),
                "severity": "medium",
                "rule": "tamil_first_check",
                "detail": "No Tamil script detected in @agniayurveda_2026 caption",
            })

    return findings


def check_queue_conflicts(queue_path: Path) -> list[dict]:
    items = json.loads(queue_path.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise ValueError("Queue JSON must be a list")
    findings: list[dict] = []
    for idx, item in enumerate(items):
        if isinstance(item, dict):
            findings.extend(validate_queue_item(idx, item))
    return findings


def append_snapshot(log_path: Path, entry: dict) -> dict:
    if log_path.exists():
        existing = json.loads(log_path.read_text(encoding="utf-8"))
    else:
        existing = {"schema_version": "2.0", "windows_hours": [24, 72, 168], "snapshots": []}
    if not isinstance(existing, dict) or not isinstance(existing.get("snapshots"), list):
        existing = {"schema_version": "2.0", "windows_hours": [24, 72, 168], "snapshots": []}
    existing["snapshots"].append(entry)
    existing["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return existing


def main() -> int:
    queue_path = Path(sys.argv[1] if len(sys.argv) > 1 else "data/all_connected_profiles_queue.json")
    out_path = Path(sys.argv[2] if len(sys.argv) > 2 else "data/insights_audit_log.json")
    findings = check_queue_conflicts(queue_path)
    snapshot = {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "queue_file": str(queue_path),
        "windows": {
            "24h": {"status": "pending_live_api_pull", "metrics_available": []},
            "72h": {"status": "pending_live_api_pull", "metrics_available": []},
            "168h": {"status": "pending_live_api_pull", "metrics_available": []},
        },
        "finding_count": len(findings),
        "findings_sample": findings[:50],
    }
    store = append_snapshot(out_path, snapshot)
    print(json.dumps({
        "finding_count": len(findings),
        "snapshots_total": len(store["snapshots"]),
        "log_path": str(out_path),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
