# StrivX QR — batch 2 implementation and verification

2026-10-17 · branch `batch-2` · baseline tag `v1-baseline` (`3ecbb1a`). Audit approved; Phases 2–11 completed incrementally. This is local implementation/verification, not a production-launch signoff. No remote repository or VPS deployment was configured.

## 1. Built and preserved

Existing React/Vite, FastAPI, PostgreSQL, internal admin/TOTP/database sessions, business CRUD, manual subscriptions/payments, editable customer drafts, QR PNG/SVG downloads, immutable slugs and local logos remain. No owner signup/dashboard, gateway, automatic posting, review incentives or fabricated application records were added. SPEC.md section 2 still governs all ratings and sectors: genuine experiences, identical flow/destination, customer edits and publishes.

| Phase | Delivered | Verification / commit |
| --- | --- | --- |
| 1 audit | Repository inspection, baseline tag/branch, backup and approved plan | Baseline 78 backend / 9 frontend / 3 browser tests; audit repeat same counts. `2e195ec` |
| 2 providers | Shared interface, Groq development / OpenAI production, strict JSON validation, normalized errors, sanitized latency/token/outcome logs, no fallback | 94 / 9 / 3, `cdedae6` |
| 3 quotas | Atomic PostgreSQL daily success reservations, business fairness, monthly attempts preserved, cleanup and admin today metrics | 104 / 9 / 3, `9026122` |
| 4 Turnstile | Optional widget, backend verification, replay/freshness/context checks, narrow CSP | 114 / 10 / 3, `37b17be` |
| 5 IP risk | Provider-independent interface, optional documented IPinfo adapter, shared burst signals and soft actions | 123 / 10 / 3, `4206a19` |
| 6 sessions | Separate anonymous cookies, persistent fresh-session/request signals, log-only defaults | 127 / 10 / 3, `4de49c1` |
| 7 sectors | Internal admin AI suggestions, editable approval, persisted topics/attributes/guidance, reuse in customer requests | 134 / 11 / 3, `967aef2` |
| 8 storage | Verified persistent local volume and upload controls; documented why S3/R2 is unnecessary for this VPS | 134 / 11 / 3, `c5b4c9f` |
| 9 CI | Updated pinned PR/main/manual workflow, Docker builds, secure release/rollback guidance, production env template | 135 / 11 / 3, `26e52f8` |
| 10 referrals | Disabled internal super-admin pilot, codes, attribution, verified-payment eligibility, immutable credit/reversal ledger | 140 / 12 / 3, `74ec0d0` |
| 11 final checks | Additional adapter/cookie/injection/challenge tests, paise display correction, migration preservation, restore/runtime evidence, this report | 149 / 14 / 3, this phase's commit |

Every phase ran backend/script lint/format, mypy, migration checks, pytest, package build, frontend lint/types/Vitest/production build and Playwright before its commit. Phase 1 baseline details: [audit](docs/BATCH_2_PHASE_1_AUDIT.md). Commands and failures: [implementation record](docs/BATCH_2_PROGRESS.md), `reports/batch-2-phase-N.txt` and preserved `.previous.txt` transcripts.

## 2. Files and migrations

The complete path inventory is [BATCH_2_CHANGED_FILES.md](docs/BATCH_2_CHANGED_FILES.md). Main implementation changes:

- Backend: `config.py`, models, shared AI protocol/factory/Groq/OpenAI adapters, prompt/validation service, quota reservation/finalization, public/admin/dashboard routes, Turnstile, IP-risk/abuse/customer-session/reconciliation services, custom-sector routes, referral routes/service and payment-void integration.
- Frontend: customer DraftFlow/Turnstile and errors, admin dashboard/sectors/referrals/billing/plans, bounded referral link handling on manual onboarding, shared INR formatter, tests.
- Delivery: `.env.example`, `.env.production.example`, Python dependency declaration/lock, Compose/nginx configs, CI, narrowly scoped `.gitleaksignore`, verification/backup/restore/release helpers and documentation/evidence.
- Existing actual `.env` was not overwritten. The pre-existing modification to `reports/phone-access.json` remains uncommitted and outside this work.

Six additive migrations, in order, after `payment_invariants`:

| Revision | Schema change |
| --- | --- |
| `batch2_daily_quotas` | Global pending/success columns, idempotency reservation date, `business_daily_quota`; backfill historical successes without resetting history |
| `batch2_challenges` | `challenge_tokens` hashed replay claims |
| `batch2_risk_counters` | `security_counters` shared short-lived signals |
| `batch2_customer_sessions` | `customer_sessions` business-scoped opaque-token hashes/expiry |
| `batch2_custom_sectors` | Category description/attributes/guidance/custom flag and `sector_suggestion_usage`; preserve original five sectors |
| `batch2_referrals` | `referral_policy`, `referral_codes`, `referrals`, `referral_credits`, immutable ledger trigger |

Migrations passed upgrade/downgrade/upgrade and metadata comparison on isolated `strivx_test`/`strivx_e2e`. Before the local application upgrade, writes were stopped, pending generations checked zero and a current 48,365-byte DB dump plus separate logo archive saved privately. Original-column hashes matched across all nine core tables: 4 businesses, 5 categories, 26 default topics, 24 business topics, 0 memberships, 4 plans, 4 subscriptions, 6 payments and 1 user. Slugs, destinations, balances/amounts, credentials and subscription dates were preserved. Local head is now `batch2_referrals`; no referral policy/code/award seeded. Evidence: [migration](reports/batch-2-local-migration.json), [backup metadata](reports/batch-2-phase-11-backup.json).

## 3. Commands actually run and results

Final full gate:

```text
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1 -Phase 11 -Batch2
All checks passed!
74 files already formatted
Success: no issues found in 43 source files
11 files already formatted
No new upgrade operations detected.
PostgreSQL test migration upgrade/downgrade/upgrade and metadata check passed
149 passed, 1 warning in 97.72s (0:01:37)
Successfully built dist\strivx_backend-0.1.0.tar.gz
Successfully built dist\strivx_backend-0.1.0-py3-none-any.whl
All matched files use Prettier code style!
Test Files  9 passed (9)
Tests  14 passed (14)
Customer route JavaScript gzip (entry + route + shared imports): 99904 bytes / 153600 byte budget
3 passed (18.9s)
PHASE 11: ALL LOCAL CHECKS PASSED
```

The complete unabridged transcript is [batch-2-phase-11.txt](reports/batch-2-phase-11.txt). Browser emulation measured 2301 ms under the existing 360×800 / 150 ms latency / 200 KB/s / 4× CPU harness. This is not a physical phone or VPS benchmark. All app-flow tests use FakeProvider; adapter unit tests mock SDK/HTTP calls. No new live AI calls or charges were made in this batch.

| Additional command | Observed result |
| --- | --- |
| `docker compose build backend frontend` | Both images built; frontend build also enforced 99,904-byte customer budget |
| `docker compose config --quiet` | Exit 0 |
| `actionlint -color .github/workflows/ci.yml` | Exit 0 with official checksum-verified v1.7.12 |
| `uv export ... --no-dev --no-hashes --no-emit-project` then `pip-audit --disable-pip --no-deps --requirement ...` | `No known vulnerabilities found`, exit 0; [JSON](reports/batch-2-python-audit.json) |
| `npm audit --audit-level=high --json` | Zero vulnerabilities, exit 0; [JSON](reports/batch-2-npm-audit.json) |
| Pinned Gitleaks full history scan | 18 commits / about 1.56 MB, `no leaks found` after exact reviewed prose exclusion; [final JSON](reports/batch-2-gitleaks-final.json) |
| `python scripts/batch2_release_check.py migrate` | `core_records_identical: true`, head `batch2_referrals`, `result: PASS` |
| `python scripts/backup_restore_drill.py --batch2` | Fresh 69,438-byte backup restored into unique scratch DB; every table hash/count, head and four integrity triggers matched; scratch dropped; [evidence](reports/batch-2-backup-restore.json) |
| `python scripts/rollback_drill.py` | Expected refusal/exit 1: historical V1 rollback forbidden on batch-2 schema; no image switch occurred |
| `docker compose up -d --no-build --wait --wait-timeout 60` | Local DB/backend/frontend started successfully; existing phone proxy/tunnel orphans preserved |
| `python scripts/batch2_release_check.py smoke` | HTTP/header/auth checks PASS; all four actual business PNGs decoded exactly, SVG generation passed and local customer APIs returned 200; zero AI calls; [evidence](reports/batch-2-docker-smoke.json) |

Final local images tagged `batch2-final`: backend `sha256:bb00fe7f1cbd0e9d613e29ff56d60ec28ca0eaa7401216b018ff4b6567bb637e`; frontend `sha256:0344f265b422b15319c3a28a6e2aed2220e5a4c65161d853cecde3fdd0112228`. Backend UID 10001/frontend UID 101 verified. These are local image identifiers, not registry-pushed releases. No current compatible-image rollback or remote recovery drill is claimed; the old V1 rollback is intentionally blocked.

Failures were fixed and retained, never hidden by deleting/skipping tests: Phase 2 import sorting and transient build DNS failure; Phase 5 two retained test failures (input validation ordering and test-time timestamps); Phase 6 test selecting an unspecified counter after new counter types; Phase 7 frontend formatting; Phase 11 frontend formatting. Tooling also encountered Windows encoding/cache permission/wrong-directory issues; corrected and relevant commands rerun. Gitleaks first flagged literal documentation `count/expiry`, verified as prose; `.gitleaksignore` contains only its exact historical fingerprint, with a regression test. Original redacted finding: [history JSON](reports/batch-2-gitleaks-history.json). No real credential was found. Warnings remain: Starlette/httpx TestClient deprecation, Node color-variable overlap and pip-audit recommending hashed exports.

## 4. Exact quota and retry accounting

One successful request produces exactly three validated editable drafts. Scans/landing loads consume no generation quota. A monthly cap of 100 allows at most 100 accepted attempts in that UTC month, potentially 300 drafts if all succeed; it does not mean 33 scans. Daily fairness can spread those attempts over multiple days.

- Global successful requests: development/test default 100 per UTC day; production refuses missing configuration. Business successful requests: default 50/day, strictly below the global cap. Both are trusted server configuration; clients cannot supply counters/limits.
- Admission checks active/unarchived/verified business, eligible subscription, input, idempotency and required abuse challenges before AI. Under short PostgreSQL locks, it checks global and business success-plus-pending capacity and the business monthly attempt allowance, reserves capacity and records one monthly attempt. Commit precedes network I/O. Other instances cannot oversubscribe these shared rows.
- Success releases pending and increments success once after final eligibility recheck. Failure/cancellation releases pending once but retains the monthly attempt. Provider retries belong to that same logical attempt. Failed provider calls are separately logged for cost/abuse review.
- Cleanup fails stale pending work after two minutes; an every-minute background reconciler plus CLI cleanup releases it idempotently. Late results cannot become uncounted customer success. Crash recovery normally takes two to three minutes once the app is running.
- Daily boundary is 00:00 UTC / 05:30 IST. Crossing midnight releases original-day pending and atomically checks/charges completion day. If the new day is full, drafts are withheld and a quota error returned. Existing aggregate attempt/success/failure analytics remain attributed to submission day. Daily quota counters govern completion-day enforcement.
- Existing business monthly caps remain accepted **attempts**, including failed accepted submissions, resetting on the first of each UTC calendar month even for annual plans. They are not subscription-anniversary billing windows. Preflight/challenge rejection does not consume an accepted attempt.
- `GLOBAL_DAILY_CALL_LIMIT` is a separate conservative cost guard (default 1000 maximum reserved provider calls/day): reserve up to `AI_MAX_ATTEMPTS` per accepted customer attempt, no refund for unused retries. Sector previews reserve one call. This is not the 100-success quota and can deny work before success capacity is exhausted.
- Automatic retries are bounded by three attempts and a 30-second total default deadline. Real-provider ambiguous timeouts/connections/5xx are not retried; explicit 429 rejections or unusable output can be retried within bounds. Provider billing cannot be guaranteed exactly once. A provider may bill a timeout or rejected output.
- Completed text is not stored/replayed. Lost successful HTTP responses still consume successful quota. Metadata-only idempotency remains for 24 hours; an explicit regenerate creates a new attempt. No raw notes/drafts/customer names enter DB or logs.

Authorized admin dashboard shows today's global successes/pending/limit/fairness and separate call reservations. Business monthly limits remain editable in plans. Global/fairness changes are trusted deployment configuration followed by restart; no new cap-edit UI was necessary.

## 5. Environment and external services

Complete supported settings: [development template](.env.example), [production template](.env.production.example). The production template intentionally cannot start until filled with real values. No actual environment file was changed in this batch.

| Settings | Local / production requirement |
| --- | --- |
| `APP_ENV`, `AI_PROVIDER`, `AI_MODEL` | Local development/Groq/`openai/gpt-oss-20b`; production/OpenAI/explicit nonblank supported account model. No silent fallback |
| `GROQ_API_KEY`, `OPENAI_API_KEY` | Server-side selected-provider key; separate production OpenAI credential still needed |
| `GLOBAL_DAILY_GENERATION_LIMIT`, `BUSINESS_DAILY_GENERATION_LIMIT` | Dev/test 100/50; production must explicitly set global and keep fairness below it. Minimum global 2 |
| `GLOBAL_DAILY_CALL_LIMIT` | Separate maximum call-reservation cost guard; default 1000 |
| `TURNSTILE_ENABLED`, `TURNSTILE_MODE`, `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET_KEY` | Default off; always or risk mode. Real hostname/site/secret required when enabling; production rejects official test-key prefixes |
| `IP_RISK_ENABLED`, `IP_RISK_PROVIDER`, `IPINFO_TOKEN` | Default false/none. Optional `ipinfo_privacy` needs an entitled Privacy Standard account, token and independent request/spend controls; no live account configured |
| `RISK_ACTION`, `RISK_OUTAGE_ACTION`, `RISK_THROTTLE_SECONDS`, `RISK_REJECT_THRESHOLD` | Default log_only/log_only/5/30. Throttle max 30 seconds. Hard repeated-abuse action explicit opt-in; challenge requires enabled Turnstile |
| `CUSTOMER_SESSION_HOURS`, `CUSTOMER_SESSION_WINDOW_SECONDS`, `CUSTOMER_FRESH_SESSION_LIMIT`, `CUSTOMER_SESSION_REQUEST_LIMIT`, `CUSTOMER_SESSION_ACTION` | Defaults 24h/600s/12/5/log_only; separate anonymous cookie, no one-phone-one-use claim |
| `SECTOR_SUGGESTIONS_DAILY_LIMIT` | Default 10 attempted previews/admin/UTC day; manual reviewed configuration remains possible |
| `AI_MAX_ATTEMPTS`, attempt/total timeouts, temperature/tokens, `SIMILARITY_MAX` | Existing bounded generation settings preserved; exact names/defaults in env templates |
| `GENERATION_IP_LIMIT`, `GENERATION_SLUG_LIMIT`, generation window, resolution limit/window | IP threshold now soft shared burst signal by default; business/resolution legacy process gates remain. One-worker topology required |
| `POSTGRES_*`, `DATABASE_URL`, `SESSION_SECRET`, `TOTP_ENCRYPTION_KEY`, session idle/absolute limits | Existing private DB and independent random secrets; production runtime DB least privilege still operator work |
| `PUBLIC_BASE_URL`, `CONTACT_EMAIL`, `ALLOWED_ORIGINS`, `TRUSTED_PROXIES`, `BRAND`, `DEFAULT_CURRENCY` | Production HTTPS domain/origin/contact required; trusted proxies exact peers only; INR only |
| `LOGO_DIRECTORY`, `WEB_CONCURRENCY`, `DEMO_DATA`, `HTTP_PORT` | Persistent logo volume, exactly one worker, no production demo data, loopback app port behind TLS proxy |
| `BACKEND_IMAGE`, `FRONTEND_IMAGE` | Immutable matching release references for production override; real registry/release setup still needed |

No S3/R2 or `OBJECT_STORAGE_BACKEND` variables are implemented: current single-VPS logos already persist locally; generated QR downloads require no object store. No storage credentials are needed. See [storage finding](docs/STORAGE.md). Referral settings are DB policy controlled by a super-admin, not environment constants.

Still needed externally: permanent VPS/domain/DNS/TLS, GitHub remote/protected default branch and successful remote CI, production OpenAI account/key/model/spend/privacy controls, optional real Turnstile and entitled IPinfo setup, off-host backup destination and alert recipient. No provider pricing, credentials, server hostname or payment events were invented.

## 6. Implemented versus unconfigured

OpenAI/Groq adapters, Turnstile verification/widget, IPinfo adapter, shared risk/session signals, sector workflow and referral ledger are implemented and mocked-test verified. Locally Groq is selected with the pre-existing private development key; no new live provider acceptance call ran. OpenAI access/model behavior and account privacy settings are unverified. Turnstile and live reputation are disabled/unconfigured. Do not describe them as active production protection.

The referral pilot is unconfigured/disabled in the actual DB. Its tests use isolated synthetic financial fixtures only. No real rewards or payments were created. S3/R2 and automatic deployment are deliberately not implemented. GitHub workflow passed local syntax/security checks but has not run remotely. Local Docker runs over HTTP at localhost; temporary phone-origin lifecycle and permanent mobile reachability were not revalidated. Existing phone proxy/tunnel services were preserved. No claim of public hosting or physical mobile acceptance.

## 7. Referral functionality and manual work

See [REFERRALS.md](docs/REFERRALS.md). Only super-admins configure the pilot, issue unique active-subscriber codes, attest distinct businesses, attribute new onboarding before payment and explicitly grant against a qualifying verified payment. The payment must belong to that referred business, be paid/verified after attribution, meet the snapshotted minimum and have an unused normalized external receipt reference. Both businesses must be active subscribed records within validity, not trial/grace. Payment/referred-business uniqueness, receipt claims and row/advisory locks prevent repeated software awards. No review rating or activity affects eligibility.

Configurable subscription-credit amounts are integer paise, with ₹100–₹150 only a suggested experiment; no policy amount is seeded. Minimum payment must cover credit. Credits have immutable grant/apply/reverse entries, actor and reference. Applying records actual external billing work; it does not alter a subscription or payment automatically. Payment void reverses its reward atomically/idempotently. Reversing an already-applied credit leaves a negative balance and manual recovery flag.

Human work remains: obtain consent/terms, verify separate legal businesses and a genuine recommendation, check actual bank/UPI receipts and duplicates/aliases, approve subscription/payment independently, apply credit to a real future invoice, verify refunds externally and recover already-issued credits. No automated bank verification, refund processing, public signup or owner portal was added. Applicable legal/tax/privacy terms need qualified review before the pilot is enabled.

## 8. Decisions and limitations

Every decision is recorded in [DECISIONS.md](docs/DECISIONS.md), including historical choices and current overrides; [implementation record](docs/BATCH_2_PROGRESS.md) records per-phase rationale/failures. Safest simple choices: reuse architecture/services, explicit server provider selection, no blind billable retry/fallback, UTC calendar accounting, PostgreSQL short reservations and bounded cleanup, env-controlled global cap, default soft NAT-friendly actions, opt-in documented reputation provider, separate anonymous/admin sessions, reviewed persistent custom sectors, local volume, one existing pinned CI workflow, manual deployment/referrals and additive backed-up migrations. Final verification also rejects blank model IDs and corrects displayed paise-to-INR conversion without changing stored money.

Remaining limitations: anonymous cookies/IPs cannot identify unique people; cookie clearing, network changes and shared NAT cause bypasses/false positives. Legacy process limits reset on restart and require a single worker/instance; persistent quota accounting is shared but this is not authorization for horizontal deployment. Reputation lookups may incur per-request fees without caching; provider outage behavior defaults log-only. Production proxy trust, TLS/Secure cookies, notification delivery, least-privilege DB role and off-host recovery need real-host acceptance. DB triggers cannot protect data from a privileged operator. Local logos can leave unreferenced files on failed/replaced uploads; garbage collection is not implemented. Financial/audit retention needs legal policy. Structured output/heuristics cannot guarantee factual quality, semantic diversity or every launch language's word segmentation. Token logs support cost monitoring but no permanent monetary pricing/cost model is invented.

Do not mix old/new workers at migration or roll back to V1 images lacking quota/referral hooks. A compatible batch-2 image-pair rollback is documented but not executed in this run. For DB recovery, stop writes, restore the private dump as binary stdin into a new empty DB, validate head/counts/hashes/triggers, restore logos and switch private configuration only after validation. Preserve original DB and recovery secrets. Never use PowerShell text pipes for binary dumps or delete volumes to reset quota.

## 9. Manual production checklist and explicit approvals

- [ ] Approve permanent VPS/region/domain, expected traffic, operating budget and service pricing; set stable HTTPS origin before printing new QRs. App-domain changes require new QR files; Google destination changes preserve the slug but clear verification.
- [ ] Protect the real env file, use independent production secrets, and rotate the development Groq key previously shared in chat before any launch/reuse. Configure OpenAI/model explicitly, run credentialed acceptance and review real draft quality/languages; approve provider account retention/privacy/spend settings.
- [ ] Explicitly choose global and business fairness limits and confirm monthly attempt semantics with customers. Verify same rating-neutral flow, exhaustion, UTC reset, concurrent requests and crash cleanup on staging.
- [ ] Review stored plan/payment units manually: old UI mislabeled paise as rupees; ₹500 requires 50,000 paise. No existing amounts were automatically corrected.
- [ ] Configure/test real Turnstile hostname, action, expiry/reuse and outage behavior if enabling. Select/fund/verify IPinfo entitlement only if wanted; begin with log-only, inspect shared-IP false positives before soft/hard enforcement.
- [ ] Verify production exact proxy chain/spoof rejection, TLS, secure cookies, CSRF, least-privilege DB/runtime users, persistent volume and disk capacity. Keep one worker. Test admin login/TOTP with actual accounts without default credentials.
- [ ] Push to the actual repository, confirm primary branch/protections and remote CI, build/push immutable images, back up/drain/migrate once and smoke before traffic. Exercise a compatible image-pair rollback and off-host DB/logo restore; preserve counters/history.
- [ ] Enable external uptime/backup-freshness/disk/error/cost monitoring and test real alerts/recovery. Local logs are bounded; configure safe collection without body/SDK debug logs.
- [ ] Get qualified legal review for privacy/terms/DPDP applicability, retention, provider disclosures and business referral/tax terms. Remove legal TODOs only after approval.
- [ ] Explicitly approve referral pilot policy and manual identity/payment/recovery process before enabling; never reward customer reviews or positive ratings.
- [ ] Test physical mobile scans, copied text, genuine Google destination, SVG/PNG prints and internet reachability on the permanent host. QR opens the app; the customer still edits/copies and publishes themselves.

No further development-phase approval is required by this report. These are production acceptance/configuration decisions; the application is not declared production-ready merely because local checks passed.
