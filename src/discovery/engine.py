"""Autonomous Multi-Source Prospect Discovery, Verification & Lead Scoring Engine.

Discovers new prospects across four business divisions (Global Ayurveda B2B Sales,
Hospital Patient Acquisition & Doctor Referrals, Ayurveda Thanal Foundation CSR,
and Executive Management), verifies business identity and contact quality,
enforces deduplication and suppression rules, and scores Tier A / B / C / Rejected.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Set

from src.common.idempotency import extract_domain, normalize_key
from src.common.sender_routing import resolve_sender

EMAIL_RE = re.compile(
    r"^[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+$",
    re.I,
)

MANUFACTURER_KEYWORDS = (
    "manufacturer",
    "manufacturing",
    "own brand",
    "own-brand",
    "gmp factory",
    "formulator",
    "pharmaceutical factory",
)

DIVISION_ACTIVITY_MAP = {
    "pharmacy b2b": "pharmacy_medicine_b2b",
    "hospital & doctor association": "hospital_op_clinical_medical_tourism",
    "hospital & medical tourism": "hospital_op_clinical_medical_tourism",
    "hospital & institutional": "hospital_op_clinical_medical_tourism",
    "ayurveda thanal foundation csr": "csr_donations_1000_babies",
    "internal administration": "internal_administration",
}


def resolve_division_sender(division: str) -> str:
    activity = DIVISION_ACTIVITY_MAP.get(normalize_key(division), "")
    return resolve_sender(activity)


def score_prospect(candidate: Dict[str, Any]) -> Dict[str, Any]:
    """Score a verified prospect (0-100) and assign Tier A / B / C / Rejected."""
    company = str(candidate.get("company_name") or candidate.get("company") or "").strip()
    website = str(candidate.get("website") or "").strip()
    source_url = str(candidate.get("source_url") or "").strip()
    email = str(candidate.get("contact_email") or candidate.get("email") or "").strip().lower()
    country = str(candidate.get("country") or "").strip()
    category = str(candidate.get("business_category") or candidate.get("buyer_category") or "").strip()
    contact_person = str(candidate.get("contact_person") or "").strip()

    if not company or not website or not source_url:
        return {"score": 0, "tier": "Rejected", "reason": "Missing company, website, or source_url"}

    score = 20
    if EMAIL_RE.fullmatch(email):
        score += 25
        if extract_domain(website) and extract_domain(email) == extract_domain(website):
            score += 10
    if contact_person and normalize_key(contact_person) not in {"", "unknown", "n/a", "na"}:
        score += 10
    if normalize_key(country) in {"india", "uae", "united arab emirates", "dubai", "oman", "qatar", "bahrain", "kuwait", "saudi arabia", "united kingdom", "uk", "germany", "netherlands", "switzerland", "usa", "canada", "singapore", "australia"}:
        score += 15
    if any(k in normalize_key(category) for k in ("distributor", "wholesaler", "importer", "clinic", "hospital", "pharmacy", "csr", "foundation", "medical tourism")):
        score += 15
    if candidate.get("products_or_focus") or candidate.get("interested_products"):
        score += 5

    score = min(100, score)
    if score >= 80:
        tier = "Tier A"
    elif score >= 60:
        tier = "Tier B"
    elif score >= 40:
        tier = "Tier C"
    else:
        tier = "Rejected"
    return {"score": score, "tier": tier, "reason": "Scored against verified business & geographic criteria"}


def is_excluded_manufacturer(candidate: Dict[str, Any], exceptions_rows: List[List[Any]]) -> bool:
    blob = f"{candidate.get('business_category', '')} {candidate.get('notes', '')}".lower()
    if not any(k in blob for k in MANUFACTURER_KEYWORDS):
        return False
    comp_norm = normalize_key(candidate.get("company_name") or candidate.get("company") or "")
    for row in exceptions_rows[1:] if len(exceptions_rows) > 1 else []:
        if len(row) > 9:
            exc_comp = normalize_key(row[2])
            approved = str(row[9]).strip().lower() == "approved"
            ext_proc = "independent" in str(row[6]).strip().lower() or "external" in str(row[5]).strip().lower()
            if exc_comp and exc_comp in comp_norm and approved and ext_proc:
                return False
    return True


def discover_and_qualify_prospects(
    candidates: List[Dict[str, Any]],
    master_crm_rows: List[List[Any]],
    suppression_rows: List[List[Any]],
    exceptions_rows: List[List[Any]],
    discovered_at_iso: str,
) -> Dict[str, Any]:
    """Deduplicate, suppress, classify, score, and stage newly discovered prospects."""
    existing_companies: Set[str] = set()
    existing_emails: Set[str] = set()
    existing_domains: Set[str] = set()

    if len(master_crm_rows) > 1:
        headers = [str(h).strip() for h in master_crm_rows[0]]
        idx = {h: i for i, h in enumerate(headers)}
        c_col = idx.get("Company_Name", idx.get("Company", 3))
        e_col = idx.get("Contact_Email", idx.get("Email", 5))
        w_col = idx.get("Website", 4)
        for row in master_crm_rows[1:]:
            comp = normalize_key(row[c_col]) if c_col < len(row) else ""
            em = normalize_key(row[e_col]) if e_col < len(row) else ""
            web = extract_domain(row[w_col]) if w_col < len(row) else ""
            if comp:
                existing_companies.add(comp)
            if em and "@" in em:
                existing_emails.add(em)
                existing_domains.add(extract_domain(em))
            if web:
                existing_domains.add(web)

    suppressed: Set[str] = set()
    for row in suppression_rows[1:] if len(suppression_rows) > 1 else []:
        if len(row) > 1 and normalize_key(row[1]):
            suppressed.add(normalize_key(row[1]).strip("."))

    qualified: List[Dict[str, Any]] = []
    rejected: List[Dict[str, str]] = []

    for cand in candidates:
        company = str(cand.get("company_name") or cand.get("company") or "").strip()
        email = str(cand.get("contact_email") or cand.get("email") or "").strip().lower()
        website = str(cand.get("website") or "").strip()
        source_url = str(cand.get("source_url") or "").strip()
        division = str(cand.get("business_division") or "Pharmacy B2B").strip()

        if not company or not website or not source_url:
            rejected.append({"company": company or "UNKNOWN", "reason": "Missing company, website, or source_url"})
            continue

        if is_excluded_manufacturer(cand, exceptions_rows):
            rejected.append({"company": company, "reason": "Excluded own-brand manufacturer (MFE-001)"})
            continue

        c_norm = normalize_key(company)
        e_norm = normalize_key(email)
        d_norm = extract_domain(website) or extract_domain(email)

        if (e_norm and e_norm in suppressed) or (d_norm and d_norm in suppressed):
            rejected.append({"company": company, "reason": "Matched suppression or DNC list"})
            continue

        if c_norm in existing_companies or (e_norm and e_norm in existing_emails) or (d_norm and d_norm in existing_domains):
            rejected.append({"company": company, "reason": "Duplicate prospect already in Master_Prospect_CRM"})
            continue

        scored = score_prospect(cand)
        if scored["tier"] == "Rejected":
            rejected.append({"company": company, "reason": scored["reason"]})
            continue

        sender = resolve_division_sender(division)
        existing_companies.add(c_norm)
        if e_norm and "@" in e_norm:
            existing_emails.add(e_norm)
        if d_norm:
            existing_domains.add(d_norm)

        qualified.append({
            "company_name": company,
            "website": website,
            "contact_email": email,
            "contact_person": str(cand.get("contact_person") or "").strip(),
            "designation": str(cand.get("designation") or "").strip(),
            "country": str(cand.get("country") or "").strip(),
            "city": str(cand.get("city") or "").strip(),
            "business_division": division,
            "business_classification": str(cand.get("business_classification") or cand.get("business_category") or "").strip(),
            "own_manufacturing": str(cand.get("own_manufacturing") or "No").strip(),
            "own_clinic": str(cand.get("own_clinic") or "Unknown").strip(),
            "assigned_sender": sender,
            "verification_status": "Verified" if EMAIL_RE.fullmatch(email) else "Web Verified",
            "lead_score": scored["score"],
            "priority_tier": scored["tier"],
            "products_or_focus": str(cand.get("products_or_focus") or cand.get("interested_products") or "").strip(),
            "discovery_source": str(cand.get("discovery_source") or "Autonomous Discovery").strip(),
            "source_url": source_url,
            "discovered_at": discovered_at_iso,
        })

    return {
        "qualified_count": len(qualified),
        "rejected_count": len(rejected),
        "qualified": qualified,
        "rejected": rejected,
    }
