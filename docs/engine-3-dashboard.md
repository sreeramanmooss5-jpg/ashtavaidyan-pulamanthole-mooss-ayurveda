# Organic Patient Acquisition Engine 3.0 — Intelligence & Conversion System

**Repository:** `sreeramanmooss5-jpg/ashtavaidyan-pulamanthole-mooss-ayurveda`  
**Engine 2.0 Verification:** Commits `825dac2` & `1a396e3` verified; GitHub Actions runs `52069530244` (workflow) and `52069529594` (Pages) **succeeded** after the `workflow_dispatch` YAML indentation fix.

## A. Live Social Media Intelligence (30d IG Window: 2026-11-27 to 2026-12-27)
| Account | Reach | Accounts Engaged | Total Interactions | Profile Views | Website Clicks | 24h / 72h / 168h Per-Post |
|---|---:|---:|---:|---:|---:|---|
| `@ayurveda_pulamantholemooss` | 830,016 | 5,851 | 7,493 | — | — | Pending per-post API join |
| `@agniayurveda_2026` | 476 | 15 | 25 | — | — | Pending per-post API join |

- **Note on windows:** Snapshot timestamps in `data/insights_audit_log.json` are **not** treated as 24h/72h/168h performance deltas until per-post media insight arrays are appended at those intervals.
- **Unconnected / missing in this pull:** YouTube analytics, LinkedIn analytics, Google Business Profile insights, Instagram saves/shares/reel retention, and CRM OP/IP reconciliation.

## B. Patient Lead & Attribution Funnel (Privacy-Safe)
`POST -> PROFILE VISIT -> WHATSAPP -> ENQUIRY -> APPOINTMENT -> OP VISIT -> IP ADMISSION`

- Attribution keys (no PHI in GitHub): `platform`, `account`, `campaign`, `content_id`, `creative_type`, `location`, `service_category`.
- WhatsApp routing via `build_whatsapp_utm_link()`:
  - Kerala Hospital / Default: `919778004082`
  - Agni Ayurveda (Nagercoil): `917305060773`
  - Vedic Bloom: `919447266229`

## C. Management Dashboard Views (A–H)
1. **Social Media Performance:** Track reach, views, interactions, saves, shares, and hook retention.
2. **Organic Patient Acquisition:** Separate WhatsApp clicks (intent) from qualified enquiries and booked appointments.
3. **Account-Wise Performance:** Main Hospital, PMIC (`@inherited_clinic`), Agni (`@agniayurveda_2026`), Vedic Bloom (`@vedic.bloom`), Pharmacy (`@mooss.ayurveda`), Foundation (`@ayurveda_thanal_foundation`), Temple (`@sarvaroga_nivarana_temple`, logo-exempt).
4. **Regional Performance:** Kerala (Malappuram, Perinthalmanna, Pattambi, Palakkad, Kozhikode) vs. Nagercoil (Tamil-first + `+91 73050 60773`), zero cross-region bleed.
5. **Creative Performance:** Weekly winner engine using `#174A3A`, `#3F6B45`, `#B58A3A`, `#E9DDC7`, `#F8F5EE` + `Cormorant Garamond` / `Manrope`.
6. **Enquiry & Appointment Conversion:** Enquiry-to-appointment and appointment-to-visit rates.
7. **Hospital OP/IP Contribution:** Reconcile organic referrals against OP/IP logs.
8. **B2B Pharmaceutical Enquiries:** Distributor, pharmacy, and GMP quotation pipeline.

## D. Guardrails Preserved
- Account-specific logo lockups & lifetime non-repetition intact.
- Prohibited claims & `moossy` / unverified `SRD Ayurveda` blocks active.
- Meta Ads daily cap remains `₹1,200/day`.
