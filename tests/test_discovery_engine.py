from src.discovery.engine import discover_and_qualify_prospects, resolve_division_sender, score_prospect


def test_discovery_scoring_and_division_routing():
    assert resolve_division_sender("Pharmacy B2B") == "srdayurveda@gmail.com"
    assert resolve_division_sender("Hospital & Doctor Association") == "pulamantholemooss@gmail.com"
    assert resolve_division_sender("Ayurveda Thanal Foundation CSR") == "ayurvedathanalfoundation@gmail.com"
    assert resolve_division_sender("Internal Administration") == "sreeramanmooss5@gmail.com"

    scored = score_prospect({
        "company_name": "Kerala Ayurveda Distributors Dubai",
        "website": "https://example.org",
        "source_url": "https://example.org/about",
        "contact_email": "procurement@example.org",
        "contact_person": "Dr. Anil Menon",
        "country": "UAE",
        "business_category": "Distributor & Wholesaler",
        "products_or_focus": "Classical Thailams & Arishtams",
    })
    assert scored["tier"] == "Tier A"
    assert scored["score"] >= 80


def test_discovery_dedup_suppression_and_manufacturer_exclusion():
    master = [
        ["Prospect_ID", "Original_Lead_ID", "Source_Workbook", "Company_Name", "Website", "Contact_Email"],
        ["PM-MSTR-001", "PM-B2B-001", "Global Sales CRM", "Art of Vedas", "https://artofvedas.com", "info@artofvedas.com"],
    ]
    suppression = [["Suppression_ID", "Email_or_Domain"], ["SUP-001", "blocked@example.com"]]
    exceptions = [["Exception_ID", "Company_ID", "Company_Name", "Legal_Entity", "Is_Manufacturer", "Ext", "Ev", "Nat", "Chk", "Written_Mgmt_Approval"]]

    res = discover_and_qualify_prospects(
        [
            {"company_name": "Art of Vedas", "website": "https://artofvedas.com", "source_url": "https://artofvedas.com", "contact_email": "info@artofvedas.com", "country": "Netherlands", "business_category": "Distributor"},
            {"company_name": "Blocked Buyer", "website": "https://example.com", "source_url": "https://example.com", "contact_email": "blocked@example.com", "country": "UK", "business_category": "Clinic"},
            {"company_name": "Own Brand Factory Pvt Ltd", "website": "https://example.net", "source_url": "https://example.net", "contact_email": "sales@example.net", "country": "India", "business_category": "Ayurveda Medicine Manufacturer"},
            {"company_name": "Malabar Integrative Clinic", "website": "https://example.edu", "source_url": "https://example.edu/contact", "contact_email": "desk@example.edu", "contact_person": "Dr. Kavya Nair", "country": "India", "business_division": "Hospital & Doctor Association", "business_category": "Clinic"},
        ],
        master,
        suppression,
        exceptions,
        "2026-12-04T08:30:00+05:30",
    )
    assert res["qualified_count"] == 1
    assert res["rejected_count"] == 3
    assert res["qualified"][0]["assigned_sender"] == "pulamantholemooss@gmail.com"
