import pytest

from src.common.sender_routing import ROUTES, resolve_sender, validate_sender_is_verified


def test_four_business_routes_are_exact_and_distinct():
    assert len(ROUTES) == 4
    assert resolve_sender("csr_donations_1000_babies") == "ayurvedathanalfoundation@gmail.com"
    assert resolve_sender("pharmacy_medicine_b2b") == "srdayurveda@gmail.com"
    assert resolve_sender("hospital_op_clinical_medical_tourism") == "pulamantholemooss@gmail.com"
    assert resolve_sender("internal_administration") == "sreeramanmooss5@gmail.com"


def test_unknown_activity_fails_closed():
    with pytest.raises(ValueError):
        resolve_sender("unknown_business")


def test_sender_must_be_verified_in_its_originating_mailbox():
    assert validate_sender_is_verified(
        "pharmacy_medicine_b2b", {"srdayurveda@gmail.com"}
    ) == "srdayurveda@gmail.com"
    with pytest.raises(RuntimeError):
        validate_sender_is_verified("pharmacy_medicine_b2b", {"other@gmail.com"})
