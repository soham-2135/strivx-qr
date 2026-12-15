# Decision register

## Current batch 2 decisions, 2026-10-17

Implemented after audit approval; these entries and the later phase entries supersede historical V1 proposals. Production uses explicit OpenAI/model/key, development Groq, no fallback. Daily success cap defaults 100 only in development/test; production must set it. Fairness defaults 50/business/day, strictly below global (minimum global 2); existing monthly attempts stay UTC calendar-month based. Environment changes require restart; no new dashboard mutation for the global cap. Short PostgreSQL reservations count pending plus successful requests, release failures once, reconcile two-minute stale leases every minute, and charge cross-midnight successes to completion day. Conservative provider-call reservations stay separate; failed accepted attempts still count monthly. Customer text and completed drafts are never persisted for replay.

Turnstile is opt-in, with always/risk modes; exact hostname/action/freshness/replay checks, no blind verification retry. Reputation defaults disabled; optional IPinfo Privacy Standard adapter uses its documented endpoint and needs separately confirmed entitlement. Burst and fresh-session defaults are log-only; configurable challenges or 5-second throttles, 30-second maximum. Explicit repeated-abuse rejection is opt-in for reputation/burst checks, never the anonymous-session default. Anonymous session cookies are separate from admin auth, retained 24 hours by default with business-scoped HMACs; counters expire by window and challenge claims after 10 minutes. No unique-human guarantee.

Custom-sector topics and attributes share the existing 12-item customer selection list. Save requires internal admin review; sector guidance is untrusted context below fixed integrity rules. AI previews use a separate per-admin/day attempt limit (10) and one provider cost reservation, no customer success-quota charge. Provider timeouts/connections/5xx with uncertain billing avoid automatic retries; schema/quality failures and explicit rate-limit responses have bounded retries. Cancellation/unexpected failures emit sanitized attempt telemetry. Blank/whitespace model IDs are rejected.

Retain local persistent logos, generated-on-demand QRs, no S3/boto3/memory production store. Keep one worker and document process-local legacy limits. Use one pinned CI workflow on PR/main/manual (no remote configured); no invented VPS/SSH deployment job. Exclude only one proven historical documentation false positive by its complete Gitleaks fingerprint, never a whole rule/path. Guard historical V1 rollback tooling against batch-2 schemas.

Referrals are super-admin only and disabled until configured. No reward amounts seeded; proposed ₹100–₹150 is an experiment. Require a minimum verified payment covering the snapshotted credit, post-attribution timing, distinct-business attestation and unique normalized receipt claim. Record immutable grant/application/reversal entries; applying credit remains external billing work. Voiding a qualifying payment reverses atomically; already-applied credits require manual recovery. No review-related incentive, owner registration, dashboard or gateway. Display money as INR converted from stored paise; preserve existing amounts and make input units explicit.

Preserve private environment files, real records, original slugs/destinations/subscriptions and the unrelated modified phone report. Back up before migrations; verify old-column row hashes across the local additive upgrade, separately back up logos and test restoration into a unique scratch database. No schema downgrade or quota-reset rollback. Remote deployment, live integrations and legal acceptance remain explicit launch work, not automated-test claims.

## Batch 2 audit decisions, 2026-10-17

The founder's batch-2 request supersedes the historical provider/quota/bot proposals below. Phase 1 is audit/documentation only and stops for `approved`; after approval, Phases 2–11 run sequentially with a full verification gate and one commit each. See [the audit](BATCH_2_PHASE_1_AUDIT.md) for evidence, risks and the implementation sequence.

- Preserve Docker on one VPS, real data, immutable QR slugs, internal-only administration, admin session/TOTP/CSRF restrictions and SPEC.md section 2. No owner signup or dashboard.
- Planned provider selection: Groq in development, OpenAI in production, server-configured with no fallback. App-flow tests retain FakeProvider; adapter unit tests mock the SDK/HTTP boundary and incur no charges.
- Planned global quota counts successful three-draft requests, development default 100/day and mandatory explicit production setting; proposed configurable per-business daily fairness is 50 at a global cap of 100, strictly below the global capacity. Preserve existing monthly **attempt** quotas and UTC calendar-month reset semantics. Provider-call cost accounting is distinct.
- Planned VPN/session-risk defaults are disabled/log-only or soft challenge/short throttle, with shared mobile IP false positives considered. Existing sessions are admin-only; anonymous customer sessions will be additive and separate.
- Persistent local logo volume already fits this VPS target; generated QR downloads do not need object storage. Do not introduce S3/R2 merely for QR files.
- Referrals are an internal business-to-business pilot, with configurable credit policy and manual checks, entirely separate from customer reviews. Current source has no referral feature.
- Preserve the pre-existing modified phone-access report outside the Phase 1 commit. Do not overwrite working environment files. Back up the real database before any migration, including before the baseline's isolated migration exercises.

Updated 2026-10-16. Phase 0 and Phases 1–7 were authorized by the founder in one run. This register supersedes proposals preserved in Git history and the earlier phase reports.

Post-build phone-access decision, 2026-10-16: founder requested mobile QR access and explicitly chose to keep the existing business inactive rather than start a trial. Use a temporary, account-free Cloudflare Quick Tunnel through a customer-route allowlist; block admin/auth/internal routes publicly and keep local admin access. Update only the ignored local PUBLIC_BASE_URL so QR downloads encode reachable HTTPS rather than localhost. No production migration, business activation or financial records. The PC/tunnel must stay running; new tunnel origins require new QR downloads. Preserve the original permanent-VPS launch plan. See RUNBOOK temporary phone access and reports/phone-access.json for actual checks.

| Decision | Choice and reason |
| --- | --- |
| Deploy | Docker on one VPS, one backend process/worker. No Redis, queues, Kubernetes or owner accounts in V1. VPS vendor/region/domain remain founder choices before launch. |
| Rate limits | Bounded, thread-safe process memory (10,000 active buckets). Five generations per IP/business and 50 per business per 600 seconds; 60 resolutions per IP/minute, all configurable. Resets on restart; no safe horizontal scaling. Database lockout and monthly/global budgets persist. |
| Sessions | Opaque database sessions; httpOnly, SameSite=Lax, production Secure `__Host-` cookie. 30-minute idle/12-hour absolute limits. CSRF token plus configured Origin required for mutations. Password challenge restricted to five minutes. TOTP required for every admin route; successful verification rotates sessions. |
| Passwords/accounts | Argon2id, minimum 12/maximum 128 characters, common-pattern block, preserve password whitespace. No default user. Bootstrap via CLI. Serialize user management with payment self-verification to protect the last super-admin rule. |
| Bot protection | Honeypot, availability checks and caps; no third-party CAPTCHA. Honeypot is only friction, not identity proof. |
| Logo storage | Private local Docker volume. PNG/JPEG/WebP input only, <=1 MiB and <=4096px; reencode to <=512px PNG on a new image to remove metadata. Random filenames; no SVG uploads or QR logo overlay. |
| Money | INR only; strict integer paise. Zero-priced plans allowed when explicitly configured; payments must be positive. No gateway, invoices or automatic renewal. |
| Provider | Groq behind DraftProvider; `openai/gpt-oss-20b` supports strict JSON schema. No unused Anthropic dependency. Production use needs founder/provider privacy approval; no automatic vendor/model substitution. |
| JSON and cost bounds | Groq basic strict object/array/string wire schema; application rechecks exactly three, length, contact/meta text, opening and trigram variety. Temperature .9, reasoning low, 2048 completion tokens, at most three calls, 12 seconds/attempt and 30 seconds overall. SDK retries disabled. |
| Test isolation | FakeProvider in every automated test, `strivx_test` and `strivx_e2e` only. Explicit offline fake mode cannot run in production; UI labels test suggestions and removes Google publishing. No synthetic businesses, accounts, prices, payments or analytics in app seed data. |
| Local real key | Founder supplied Groq key saved only in ignored `.env`; local development switched to Groq. Explicit live acceptance script is separate from automated tests, uses synthetic in-memory inputs and records metrics only. Initial fast run 15/20; paced rerun 20/20. No human quality review is implied. |
| Idempotency/privacy | No server cache of completed drafts, even RAM replay. Only HMAC/state/time/expiry metadata stored for 24 hours. In-flight duplicates return 409/in-progress; consumed keys return completed/failed. Explicit regenerate creates a new attempt. This resolves the spec's replay/privacy tension in favor of privacy. |
| Counters/caps | A monthly attempt includes failed logical submissions. Bounded retries are not new attempts. Global daily budget conservatively reserves maximum calls per attempt. UTC month/day boundaries. Stale pending attempts reconcile once after two minutes; terminal records cannot return uncounted success. |
| Transactions | Commit reservations before network calls. Run blocking reservation/completion DB work in threadpool, sequentially per session. Commit short session-auth lock before business/account locks. Business/billing mutations and audits share a transaction. |
| Schema order | Minimal plans/subscriptions/usage arrived in Phase 3 so QR availability never bypassed real subscriptions; administration stayed Phase 5. |
| Availability | Active, unarchived business, verified Google URL and active/trialing subscription inside UTC validity plus grace. Exclusive end. Evaluate every request and again after AI. 410 for known unavailable, 404 for unknown. No Google URL on unavailable responses. No-store caching gives immediate next-request suspension. |
| URLs/QR | Versioned `/api/v1/public`, `/api/v1/admin`, `/api/v1/auth`. Immutable secure random slug; internal UUID never in public config. QR encodes only configured app URL. Q correction, >=4-module border, integer-scaled >=1024 PNG and SVG. Administrator manually tests Google destination; backend never fetches it. |
| UI | Hand-built native semantic controls with shared Tailwind tokens, light mode. Native modal dialog traps focus, supports Escape and restores trigger focus. Admin/customer/marketing lazy routes. Customer JS enforced at <=150 KiB gzip including shared imports. |
| Marketing/legal | Only real published plans/config/sectors; missing plans hide pricing, missing contact shows honest setup notice. No invented testimonials/statistics/promises. Local assets, no tracking. Visible lawyer-review TODO on both legal scaffolds. |
| Payments | Ordinary admin records pending only. Super-admin explicitly verifies/rejects/voids/exports. Sole-super-admin self-verification is warned and audit-flagged. Verification does not activate subscriptions. DB triggers preserve verified facts and void history. CSV formula protection. |
| Retention | Aggregate usage/audits 24 months; login attempts 30 days; expired sessions/key metadata purged; financial history retained pending legal policy. Optional raw usage_events omitted. Host-scheduled CLI cleanup; append-only audit trigger allows age-limited privileged retention deletion only. |
| Logs | Safe status/duration/request ID; no URLs, customer bodies, names, notes, drafts or keys logged. Validation/settings errors redact input. No Sentry/third-party telemetry added. |
| Proxy/TLS | Same origin, host Caddy TLS, loopback HTTP, pinned Docker subnet and exact trusted peers. nginx trusts only host gateway XFF; backend trusts only nginx X-Real-IP. Backend Uvicorn proxy headers disabled. Test spoofed forwarding headers. Real TLS/proxy chain still needs VPS verification. |
| CSP | No inline scripts. Allow only validated color style attributes through `style-src-attr 'unsafe-inline'`. Original-URI noindex survives SPA fallback. No user HTML injection. |
| Build/CI | Locked Python/npm dependencies, pinned runtime base digests and uv .9.30, pinned Gitleaks image. Full history scan plus staged scan locally. GitHub Actions workflow supplied; no remote execution claimed. |
| Operations | Daily private Postgres/logo backup with >=14-day retention. Local scratch restore and Phase 6→7 image rollback drills recorded. Remote staging must use separate DB/key and repeat them. No migration downgrade during image rollback; expand/contract for future schema changes. |
| Monitoring | Docker DB/backend healthchecks plus public health/readiness. Founder must activate external uptime checks and an alert recipient; monitoring service/account is deliberately not invented. |
| Capacity | Initial operating assumption 2 vCPU/2 GiB RAM, four concurrent generations/20-request local sanity workload; no claim of measured VPS peak capacity. Founder must approve expected peak and retest on staging. |
| Language limits | Notes guide generation language; default en. Preserve Unicode combining marks when counting words. Whitespace-token length/variety rules are not suitable for every unspaced script; validate intended launch languages manually before enabling them. |

## Dated external evidence

Official documents checked on 2026-10-16:

- [Groq Structured Outputs](https://console.groq.com/docs/structured-outputs), [models](https://console.groq.com/docs/models), [API](https://console.groq.com/docs/api-reference), [data controls](https://console.groq.com/docs/your-data). Authenticated schema/model access was subsequently exercised in the live runs. Organization ZDR/no-training/spend settings have not been inspected.
- [Google Business Profile review-link guidance](https://support.google.com/business/answer/16816815?hl=en) says to copy the business review link; it does not certify an exhaustive host/path allowlist. Keep the spec's six exact hosts and conservative paths, verify each actual destination manually, and recheck guidance before launch. No SSRF requests are made.
- [MeitY DPDP Act page](https://www.meity.gov.in/digital-personal-data-protection-act-2023-4) and [DPDP Rules material](https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa?pageTitle=Digital-Personal-Data-Protection-Rules-2025). Counsel must determine applicability/commencement, notices/rights/children/transfers and retention for the actual launch. No compliance conclusion is asserted.

Outstanding founder decisions are launch identity/domain/contact, VPS/vendor/region, intended languages/peak traffic, production AI provider and its account controls. None prevent local implementation; all prevent a claimed production launch.

## Batch 2 Phase 2 implementation

Approval received 2026-10-17. OpenAI REST adapter uses the existing httpx dependency; Groq keeps its existing SDK and JSON schema settings. Production requires explicit OpenAI model/key, with no fallback. Ambiguous billed outcomes are not automatically retried. Content-free attempt/token telemetry goes to JSON logs, not customer-data tables. Adapter unit tests mock transports/SDK; app-flow tests use FakeProvider. No credentialed OpenAI smoke run or production model/account access is claimed. See BATCH_2_PROGRESS.md and phase-2 transcripts.

## Batch 2 Phase 3 decisions

Daily success quota is independent of existing monthly attempts and conservative provider-call reservations. Keep monthly UTC calendar resets, including annual plans. Success slots include pending reservations for concurrency safety; failures release only success slots. Daily fairness default 50 must be below global capacity (development global 100; production explicit). No environment-file overwrite. A small lifespan reconciliation timer replaces the need for a queue; DB terminal transitions are shared/idempotent. Cross-midnight successes charge completion day, or are withheld if its quota is full. See BATCH_2_PROGRESS.md for full semantics and rollout requirements.

## Batch 2 Phase 4 decisions

Turnstile is opt-in, disabled until configured; server policy is authoritative. Strict hostname/action/time checks, durable short-lived HMAC replay claims and fresh-widget resets protect generation before quotas/AI. Token hashes expire after ten minutes. Siteverify gets no customer notes or IP parameter. Exact Cloudflare CSP origins are allowed; privacy copy now discloses conditional security processing. No real Turnstile protection is claimed without production keys/hostname acceptance.

## Batch 2 Phase 5 decisions

Replace the old per-IP generation hard window with a shared burst signal and log-only default to tolerate NAT/mobile users. Keep business rate guards and monthly/global/day caps. Optional IPinfo Privacy adapter is disabled/unconfigured without explicit entitlement/token; outages default log-only. Hard rejection is opt-in and requires repeated evidence, never just VPN use. Support on-demand Turnstile mode; no customer IP/payload logs, no raw-IP persistence in new security counters.

## Batch 2 Phase 6 decisions

Anonymous customer sessions are essential abuse signals, not authentication or unique-person identity. Separate token HMAC namespace/table/cookie from admins; 24-hour default lifetime, short shared counters and log-only default action. Session risk supports short throttles/challenges, with no hard-block option in its default control. Phone preview forwards only its customer cookie; admin cookies stay stripped. Clearing cookies or changing networks can bypass signals; persistent quotas remain authoritative.

## Batch 2 Phase 7 decisions

Custom sectors are internal-admin data, not new code branches or owner self-service. Topics and attributes share the existing 12-chip business-topic list. Approved writing guidance stays untrusted context under fixed integrity rules. Suggestion calls have a separate per-admin daily allowance (10), one-call timeout and provider-call cost guard; they never spend customer three-draft success slots. Existing five categories and immutable business QR slugs are preserved. Human review is required; no fake development suggestions may be persisted as real live data.

## Batch 2 Phase 8 decisions

Retain persistent local logo volume; on-demand QR bytes do not need object storage. Do not add a memory/S3 selector, boto3 or R2 account merely to satisfy optional infrastructure. No memory production backend exists. Document unsupported S3 settings and future migration requirements in STORAGE.md. Keep off-host backup/restore as a production gate.

## Batch 2 Phase 9 decisions

Keep existing workflow, pin verified official action commits and default future primary branch main (no remote exists yet). Do not add automatic SSH deployment without real repository/host trust; manual controlled VPS release is documented. CI needs only ephemeral test credentials and mocks. Keep local app runtime versions; action runtime Node 24 is independent. Bound Docker logs and disable nginx access logs to avoid unnecessary source-IP retention.
# Batch 2 phase 10 — referral pilot

Super-admin only, disabled/unconfigured by default, manual business onboarding and external subscription-credit application. Configurable integer-paise policy snapshots; no permanent reward amount seeded. Require credit-covering verified payments after attribution, an external receipt reference and operator distinct-business checks. Immutable signed ledger with explicit grant/application/reversal and payment-void integration; already applied reversals require manual recovery. Referral links carry only a bounded code into manual onboarding, with no public signup or automatic attribution. See REFERRALS.md for eligibility and remaining manual verification.
