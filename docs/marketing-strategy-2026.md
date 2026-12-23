# Pulamanthole Mooss Marketing Strategy (2026 Integration)

This document records the integrated operating strategy for **Ashtavaidyan Pulamanthole Mooss Ayurveda Hospital & Pharmaceuticals** (and affiliated clinical/wellness divisions), combining the `marketingskills` framework with the repository's existing compliance, logo, and non-repetition rules.

## Non-Negotiable Guardrails (Unchanged)
- **Lifetime non-repetition:** Never repost the same poster, graphic hash, or content across days/lifetime. Videos remain an optional add-on without changing the core posting strategy.
- **Entity & claim rules:** Never use `moossy` or unverified `SRD Ayurveda` references. No cure/guarantee claims. Include `Chemparathyadi keram` pediatric framing and `Dasamoolarishtam` doctor-prescription notes where applicable.
- **Logo & account rules:** Enforced pre-flight in `scripts/composite_and_publish.py` and `.github/workflows/patient_first_autopost.yml`:
  - `agniayurveda_2026`: Dual-logo lockup + `+91 73050 60773` footer/contact.
  - `vedic.bloom`: Dual-logo lockup (Mooss + Vedic Bloom).
  - `inherited_clinic`: Dual-logo lockup (Mooss + PMIC).
  - `sarvaroga_nivarana_temple`: Logo-exempt.
  - Other accounts: Standard Mooss horizontal logo.
- **Meta Ads cap:** Strict `₹1,200/day` combined budget cap, 25 km Medimall pin, broad PRD, Malayalam/English locks, and existing creative reuse when editing.

## 1. Meta Ads (Andromeda & Lead Quality)
- Pair broad targeting and existing creative guardrails with identity-trigger phrasing and front-loaded hooks (first ~125 characters).
- Test one copy lever at a time; treat CRM/CAPI lead quality as the tie-breaker over raw form-fill CPL.
- Close every weekly review with one explicit decision: `HOLD`, `FIX`, `TEST`, or `INVESTIGATE` (with `INVESTIGATE` overriding performance calls when tracking disagrees).

## 2. AI SEO / GEO & Owned Knowledge Stack
- Prioritize owned, primary-source pages (clinical monographs, `/llms.txt`, JSON-LD schema, and optional `/okf/` bundles where supported) over scaled listicles or comparison pages.
- Maintain a quarterly AI answer claim ledger (verdict, severity, source URL) and keep entity descriptions consistent across profiles and directories.
- For YouTube/video distribution, optimize the text layer (question-shaped titles, cleaned transcripts/captions, timestamps, structured descriptions, pinned summaries).

## 3. Cold Email & B2B Outreach (`srdayurveda@gmail.com`)
- Use 2-4 word lowercase, internal-looking subject lines without first-name merge tags, percentages, emojis, or urgency words.
- Keep initial emails under 80 words in plain text (no first-email link, no open-tracking pixel), cap follow-ups at 3-4 touches over 21-28 days with rotated angles, and enforce reply-stops/suppression plus ID deduplication.
- Route positive, objection, and referral replies through human-reviewed drafts until accuracy is proven.

## 4. Conversion Tracking & Attribution
- Standardize web/booking events via `dataLayer` listeners (`phone_click`, form/booking events, `thank_you_page_view`) with `eventID` deduplication for CAPI and explicit consent settings.
- Report first-touch and CRM pipeline outcomes alongside self-reported attribution (including an AI option) rather than relying on platform ROAS or last-click alone.

## 5. Copy Editing & Content Refresh
- Run a Seven Sweeps + AI Tells pass before publishing (avoid em dashes in headlines/CTAs/posts and avoid `"not X, it's Y"` framing).
- Refresh clinical/service pages periodically with visible `"Last updated"` dates and current-year figures.
