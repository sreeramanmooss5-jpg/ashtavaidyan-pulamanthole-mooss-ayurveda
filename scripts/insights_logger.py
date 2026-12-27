#!/usr/bin/env python3
"""Engine 3.2: 24h/72h/168h cohort intelligence, Tamil/location guard, and PHI-safe attribution."""

from __future__ import annotations

import csv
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

FUNNEL_STAGES = [
    "new_enquiry",
    "contacted",
    "qualified",
    "appointment_booked",
    "appointment_attended",
    "op_consultation_completed",
    "ip_admission",
    "closed_lost",
]

WHATSAPP_NUMBERS = {
    "default": "919778004082",
    "agniayurveda_2026": "917305060773",
    "vedic.bloom": "919447266229",
}

COHORT_WINDOWS_HOURS = (24, 72, 168)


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


def build_attribution_record(
    *,
    lead_ref: str,
    platform: str,
    account: str,
    campaign: str,
    content_id: str,
    creative_type: str,
    location: str,
    service_category: str,
    stage: str = "new_enquiry",
) -> dict:
    if stage not in FUNNEL_STAGES:
        raise ValueError(f"Invalid funnel stage: {stage}")
    return {
        "lead_ref": lead_ref,
        "platform": platform,
        "account": account,
        "utm_source": "meta_organic",
        "utm_medium": "social",
        "utm_campaign": campaign,
        "utm_content": content_id,
        "creative_type": creative_type,
        "location": location,
        "service_category": service_category,
        "stage": stage,
        "whatsapp_url": build_whatsapp_utm_link(account, campaign, content_id),
        "phi_included": False,
    }


def evaluate_cohort_window(published_at_iso: str, now_dt: datetime, target_hours: int) -> dict:
    pub_dt = datetime.fromisoformat(published_at_iso.replace("Z", "+00:00"))
    if pub_dt.tzinfo is None:
        pub_dt = pub_dt.replace(tzinfo=timezone.utc)
    actual_age_hours = round((now_dt - pub_dt).total_seconds() / 3600.0, 2)
    threshold_met = actual_age_hours >= float(target_hours)
    return {
        "window_target_hours": target_hours,
        "actual_age_hours": actual_age_hours,
        "threshold_met": threshold_met,
        "delta_status": "eligible_for_delta" if threshold_met else "awaiting_window",
    }


def reconcile_funnel_records(records: list[dict]) -> dict:
    counts = {stage: 0 for stage in FUNNEL_STAGES}
    for rec in records:
        st = rec.get("stage", "new_enquiry")
        if st in counts:
            counts[st] += 1
    enquiries = counts["new_enquiry"] + counts["contacted"] + counts["qualified"] + counts["appointment_booked"] + counts["appointment_attended"] + counts["op_consultation_completed"] + counts["ip_admission"]
    appointments = counts["appointment_booked"] + counts["appointment_attended"] + counts["op_consultation_completed"] + counts["ip_admission"]
    visits = counts["appointment_attended"] + counts["op_consultation_completed"] + counts["ip_admission"]
    return {
        "stage_counts": counts,
        "enquiry_to_appointment_rate": round(appointments / enquiries, 4) if enquiries else None,
        "appointment_to_visit_rate": round(visits / appointments, 4) if appointments else None,
        "crm_status": "NOT CONNECTED" if not records else "RECONCILED_FROM_EXPORT",
    }


def export_attribution_csv(records: list[dict], csv_path: Path) -> Path:
    fields = [
        "lead_ref",
        "platform",
        "account",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_content",
        "creative_type",
        "location",
        "service_category",
        "stage",
        "whatsapp_url",
        "phi_included",
    ]
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for rec in records:
            writer.writerow(rec)
    return csv_path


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
        existing = {"schema_version": "3.2", "windows_hours": list(COHORT_WINDOWS_HOURS), "snapshots": []}
    if not isinstance(existing, dict) or not isinstance(existing.get("snapshots"), list):
        existing = {"schema_version": "3.2", "windows_hours": list(COHORT_WINDOWS_HOURS), "snapshots": []}
    existing["schema_version"] = "3.2"
    existing["snapshots"].append(entry)
    existing["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return existing


def summarize_attribution_rows(records: list[dict]) -> list[dict]:
    grouped: dict[tuple[str, str, str], dict] = {}
    for rec in records:
        key = (
            str(rec.get("account", "")),
            str(rec.get("location", "")),
            str(rec.get("service_category", "")),
        )
        bucket = grouped.setdefault(
            key,
            {
                "account": key[0],
                "location": key[1],
                "service_category": key[2],
                "total_records": 0,
                "new_enquiry": 0,
                "contacted": 0,
                "qualified": 0,
                "appointment_booked": 0,
                "appointment_attended": 0,
                "op_consultation_completed": 0,
                "ip_admission": 0,
                "closed_lost": 0,
            },
        )
        bucket["total_records"] += 1
        stage = str(rec.get("stage", "new_enquiry"))
        if stage in bucket:
            bucket[stage] += 1
    return [grouped[k] for k in sorted(grouped.keys())]


def export_attribution_summary_csv(records: list[dict], summary_path: Path) -> Path:
    rows = summarize_attribution_rows(records)
    fields = [
        "account",
        "location",
        "service_category",
        "total_records",
        "new_enquiry",
        "contacted",
        "qualified",
        "appointment_booked",
        "appointment_attended",
        "op_consultation_completed",
        "ip_admission",
        "closed_lost",
    ]
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with summary_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return summary_path


def load_attribution_records(records_path: Path) -> list[dict]:
    if not records_path.exists():
        return []
    if records_path.suffix.lower() == ".csv":
        with records_path.open("r", newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    data = json.loads(records_path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)]
    if isinstance(data, dict) and isinstance(data.get("records"), list):
        return [r for r in data["records"] if isinstance(r, dict)]
    return []


def main(argv: list[str] | None = None) -> int:
    import argparse

    args_list = sys.argv[1:] if argv is None else argv
    parser = argparse.ArgumentParser(description="Pulamanthole Mooss Engine 3.2 insights & attribution logger")
    parser.add_argument("queue_arg", nargs="?", default="data/all_connected_profiles_queue.json")
    parser.add_argument("out_arg", nargs="?", default="data/insights_audit_log.json")
    parser.add_argument("--queue", dest="queue_opt", default=None)
    parser.add_argument("--out", dest="out_opt", default=None)
    parser.add_argument("--attribution-input", default=None, help="Optional PHI-safe CSV/JSON attribution records")
    parser.add_argument("--export-attribution-csv", default=None, help="Export normalized attribution rows CSV")
    parser.add_argument(
        "--export-attribution-summary",
        default=None,
        help="Export aggregated account/location/service funnel summary CSV",
    )
    parsed = parser.parse_args(args_list)

    queue_path = Path(parsed.queue_opt or parsed.queue_arg)
    out_path = Path(parsed.out_opt or parsed.out_arg)
    findings = check_queue_conflicts(queue_path)
    now_dt = datetime.now(timezone.utc)

    records = load_attribution_records(Path(parsed.attribution_input)) if parsed.attribution_input else []
    funnel_summary = reconcile_funnel_records(records)
    exported_rows_csv = None
    exported_summary_csv = None
    if parsed.export_attribution_csv:
        exported_rows_csv = str(export_attribution_csv(records, Path(parsed.export_attribution_csv)))
    if parsed.export_attribution_summary:
        exported_summary_csv = str(export_attribution_summary_csv(records, Path(parsed.export_attribution_summary)))

    snapshot = {
        "checked_at_utc": now_dt.isoformat(),
        "engine": "3.2",
        "queue_file": str(queue_path),
        "cohort_windows": {
            f"{h}h": {"status": "pending_live_api_pull", "window_target_hours": h, "metrics_available": []}
            for h in COHORT_WINDOWS_HOURS
        },
        "connectors": {
            "crm_hubspot": "NOT CONNECTED",
            "hospital_ehr_op_ip": "NOT CONNECTED",
            "google_business_profile": "NOT CONNECTED",
            "google_search_console": "NOT CONNECTED",
            "youtube": "NOT CONNECTED",
            "linkedin": "NOT CONNECTED",
        },
        "funnel_reconciliation": funnel_summary,
        "finding_count": len(findings),
        "findings_sample": findings[:50],
    }
    store = append_snapshot(out_path, snapshot)
    print(json.dumps({
        "finding_count": len(findings),
        "snapshots_total": len(store["snapshots"]),
        "log_path": str(out_path),
        "crm_status": funnel_summary["crm_status"],
        "exported_attribution_csv": exported_rows_csv,
        "exported_attribution_summary": exported_summary_csv,
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
