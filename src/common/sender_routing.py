"""Strict sender routing policy for Pulamanthole Mooss business development.

This module is intentionally policy-only until the four mailbox OAuth connections
and verified send-as identities are validated. Unknown activities fail closed.
"""
from __future__ import annotations

ROUTES = {
    "csr_donations_1000_babies": "ayurvedathanalfoundation@gmail.com",
    "pharmacy_medicine_b2b": "srdayurveda@gmail.com",
    "hospital_op_clinical_medical_tourism": "pulamantholemooss@gmail.com",
    "internal_administration": "sreeramanmooss5@gmail.com",
}


def resolve_sender(activity: str) -> str:
    """Return the sole approved sender for an exact activity key.

    No fallback is permitted: a misspelled or unmapped activity must stop
    before a message can be created or sent.
    """
    key = (activity or "").strip().lower()
    if key not in ROUTES:
        raise ValueError(f"No approved sender route configured for activity: {activity!r}")
    return ROUTES[key]


def validate_sender_is_verified(activity: str, verified_senders: set[str]) -> str:
    """Return the routed sender only when Gmail reports it accepted/verified."""
    sender = resolve_sender(activity)
    normalized = {address.strip().lower() for address in verified_senders}
    if sender not in normalized:
        raise RuntimeError(
            f"Configured sender {sender!r} is not verified in its originating Gmail mailbox."
        )
    return sender
