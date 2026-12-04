# Pulamanthole Mooss Zero-Touch Growth Engine — preparation gate

## Deployment status

This change is a **preparation branch**, not a production deployment. Existing B2B workflows remain unchanged and enabled. Do not merge or disable legacy workflows until the replacement passes the gates below.

## Approved sender policy

| Activity | Required sender |
|---|---|
| CSR, donations, institutional grants, 1,000 Babies Programme | ayurvedathanalfoundation@gmail.com |
| Pharmacy, Ayurveda medicine B2B, wholesale, distribution, contract manufacturing | srdayurveda@gmail.com |
| Hospital OP, doctor associations, clinical enquiries, IP enquiries, medical tourism | pulamantholemooss@gmail.com |
| Internal administration, executive reports, approvals | sreeramanmooss5@gmail.com |

The routing manifest is `config/sender_routing.json`; `src/common/sender_routing.py` enforces exact activity keys and fails closed on unknown routes. This is a policy module only. It is not yet connected to the legacy outbound dispatcher.

## What the proposed orchestrator does

- Runs the existing regression tests.
- Runs existing prospect staging, CRM verification, inbox monitoring and follow-up eligibility routines in read-only mode.
- Runs daily reporting in the 13:30 UTC slot (19:00 IST) and weekly review on Monday at 05:00 UTC (10:30 IST).
- Uses the selected pharmacy identity `srdayurveda@gmail.com` as the legacy runner's configured sender context.
- Explicitly disables external sending. It does not create drafts, send messages, mutate CRM rows, or disable existing workflows.

## Known integration gaps — blockers to production

1. **CRM workbook access and record reconciliation:** the reported 341 source records and the 26-column `Master_Prospect_CRM` schema have not been read from the actual Google Sheets workbook in this preparation run. No rows have been merged. Verify workbook ID, tab names, headers, record counts, duplicate keys, suppression/DNC entries, and ownership before any write.
2. **Four-mailbox Gmail integration:** the current inbox monitor accepts one OAuth refresh token. Each mailbox must be connected and read independently; sender aliases must be confirmed as accepted in their own originating mailbox. A send-as alias on one account is not proof of access to a separate mailbox.
3. **Dispatcher migration:** the current `scripts/b2b_verified_outreach_dispatch.py` contains legacy product-specific sender mapping. Do not enable it for the four-business routing plan until the new routing module is integrated, tested, and mailbox-verified.
4. **Prospect discovery:** the current prospect research runner stages an empty candidate list; it does not discover new prospects. Connect and validate an approved discovery source before describing this as autonomous prospect research.
5. **Workflow validation:** the new hourly workflow must pass regression tests and at least one manual read-only run with live repository secrets. Inspect logs and confirm expected read-only behaviour before switching any legacy schedules off.
6. **Time windows:** the hourly cron is at minute 00 UTC, equivalent to minute 30 IST. The daily report step therefore runs at 18:30 IST, not 19:00. The Monday weekly review runs at 10:30 IST.

## Required GitHub Actions secrets

- `CRM_SPREADSHEET_ID`
- One of `GOOGLE_SERVICE_ACCOUNT_JSON`, `GOOGLE_SERVICE_ACCOUNT_B64`, or `APPS_SCRIPT_WEBHOOK_URL` (plus `APPS_SCRIPT_TOKEN` if required)
- `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, `GMAIL_REFRESH_TOKEN` for the existing single-mailbox read-only inbox monitor

Before multi-mailbox integration, provision and test one OAuth refresh token per mailbox using a documented secret naming scheme. Do not put credentials or access tokens in repository files.

## Production cutover criteria

- Confirm the canonical CRM workbook and reconcile all source tabs into a deduplicated master ledger without dropping provenance.
- Prove suppression precedence and DNC checks before any follow-up is eligible.
- Verify all four Gmail mailboxes independently and validate their send-as identities.
- Integrate exact activity-to-sender routing into the dispatcher; add tests for all four routes, unknown routes, sender mismatch, replies, bounces, opt-outs, duplicate sends, and rate limits.
- Implement actual prospect discovery with source URLs and evidence; do not treat a staged CRM row as a newly discovered lead.
- Pass CI, then run a manual read-only workflow and inspect artifacts/logs.
- Only after written approval of the validated cutover plan should legacy B2B workflows be disabled. Preserve non-B2B workflows.

## Current action boundary

No Gmail drafts or outbound emails are created by this preparation change. No CRM spreadsheet is modified. No existing GitHub Actions workflow is disabled.
