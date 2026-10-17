# Batch 2, Phase 1: repository audit

Date: 2026-10-17 (Asia/Calcutta). Status: repository inspection complete; verification results are recorded below. Phase 2 requires the founder's explicit `approved`. This audit adds documentation and command evidence only; application code, environment files, dependencies and application schema are unchanged.

## Baseline and preservation

- Initial `git status --short --branch`: branch `codex/v1`, with one existing modification, `reports/phone-access.json`. Preserve that modification outside this phase's commit.
- Created `v1-baseline` at `3ecbb1a` and branch `batch-2` from that commit. The tag captures committed V1 code; the existing uncommitted phone report is not part of the tag. No Git remote is configured.
- Docker was stopped. The first database-backup attempt failed because its engine pipe was absent. Started Docker Desktop and only the existing database service; retried successfully before any test migration. No real business/account/payment records were created or changed.
- Backup: `reports/raw/batch-2-pre-audit-20261017T083156Z.dump`, 48,365 bytes; SHA-256 `c57f5bebdaa469d7a84df635e425d9a396bdd8105190c16b9a70dca5276c9ccf`. `pg_restore --list` passed. The private dump is ignored by Git. Metadata: `reports/batch-2-backup.json`. No fresh restore drill is claimed.
- Before the second verification migration exercise, another 48,365-byte archive was saved at `reports/raw/batch-2-phase-1-20261017T083851Z.dump` and its list verified. Metadata/hash: `reports/batch-2-phase-1-backup.json`.
- Read-only application DB inspection: revision `payment_invariants`; 4 businesses, 4 plans, 4 subscriptions, 6 payments, 1 user, 5 categories and 0 pending generations. Existing `immutable_slug`, `append_only_audit`, and `verified_payment_immutable` triggers are present. Tests use `strivx_test` and `strivx_e2e`, never this database.
- Restore: stop application writes, create a NEW empty database, stream the dump as binary stdin into `docker compose exec -T db pg_restore -U <role> --exit-on-error --no-owner -d <new_database>`, validate its revision/counts/triggers, then switch the private connection configuration and restart the app. Keep the original DB until validated. Do not pipe binary archives through Windows PowerShell text pipelines. Logos and recovery secrets need separate backups. Repeat a current backup before future application migrations.

## 1. Existing functionality and evidence

| Area | Existing implementation | Evidence and practical limits |
| --- | --- | --- |
| Frontend | React/Vite, strict TypeScript, separate lazy marketing/admin/customer routes, real API pricing, editable/copyable drafts, no owner signup | Vitest and Playwright cover critical paths; no customer drafts/notes saved to browser storage. |
| Administration | Business CRUD/topics/branding/status/archive, manual Google-link verification, PNG/SVG QR downloads, plans, manual subscriptions/payments, audit, aggregate analytics | Backend tests cover roles, lifecycle, financial invariants, CSV protection and aggregate counters. Payment verification never activates a subscription. |
| Authentication | Argon2id, opaque DB sessions, idle/absolute expiry, CSRF + Origin checks, mandatory TOTP, rotated sessions, DB login lockout, last-super-admin safeguards | `security.py`, `auth_routes.py`, admin/hardening tests. These sessions are for internal administrators. |
| QR and availability | Immutable business slugs, app-origin QR payloads, on-demand QR files, verified Google destination, active/unarchived business + active/trialing subscription + UTC dates/grace | QR round-trip and availability-boundary tests exist. Changing Google URL clears verification but preserves the QR slug. Printed QRs still depend on a stable app domain. |
| AI | `DraftProvider`, Groq adapter, FakeProvider, common prompt/schema/validation, bounded retries/timeouts, idempotency metadata | Application-flow tests use FakeProvider. No actual OpenAI adapter exists. Prior live Groq reports are historical, not a new live smoke test. |
| Quotas | Monthly attempt cap via locked business row and atomic daily usage; conservative global provider-call reservations | Monthly cap/duplicate/concurrency tests exist. Current global budget is not the requested successful-generation daily quota. |
| Deployment | FastAPI/PostgreSQL/nginx in Docker; local logo volume; production Caddy/Compose configuration; backup/cleanup/rollback tooling | Config/templates exist. No VPS deployment, production TLS, remote CI execution, external alert delivery or new live provider test is claimed by this audit. |
| CI | Existing push/PR workflow runs backend/frontend checks, builds, E2E, dependency audits and Gitleaks; locked app dependencies | It has no VPS deployment job. Action tags and service images need a current pin/support review in Phase 9. |

Integrity baseline: preserve SPEC.md section 2 in every phase: identical flow/destination for all ratings; no review incentives or invented experience; genuine-customer and AI disclosures; customer edits/copies/publishes; no automatic posting, composer-prefill promise, or rating/ranking guarantees. Heuristic output checks cannot prove factual accuracy or semantic distinctness.

## 2. Missing or incomplete

- OpenAI production adapter, selected-provider startup validation, normalized adapter tests and provider/model/token/cost telemetry. `RawDrafts` currently contains text only; request logs have status/duration/request ID, not provider usage.
- A configurable successful-generation daily platform quota, production-required configuration, per-business daily fairness, persistent pending/success/released reservations, and today's platform usage in admin. Current `GLOBAL_DAILY_CALL_LIMIT` defaults to 1000 in every environment and reserves up to three calls per submission without refunding unused calls.
- Turnstile widget/server verification/reuse handling; existing bot friction is a honeypot and rate limits. Current CSP allows only same-origin scripts/frames, so a Turnstile integration also needs narrow CSP and privacy-document changes.
- IP-risk provider interface/actions/outage policy; no live VPN/proxy reputation service is configured.
- Anonymous customer sessions and fresh-session detection. The code sets only admin session cookies; idempotency UUIDs are submission identifiers, not human/session identities. No per-phone one-use restriction exists to preserve.
- Internal custom-sector authoring, AI suggestions and approval/persistence. The five categories/default topics are data-driven and a sixth-category data test exists, but there is no admin category-create API/UI or saved sector guidance schema.
- Business-referral attribution, qualification, credit/reversal ledger and audit controls. Payments lack external-event deduplication; manual payment verification alone cannot establish referral eligibility.
- Object storage is absent, but persistent local logo storage already meets the selected single-VPS architecture. QR downloads do not require stored objects.

## 3. Security and concurrency risks

| Priority | Finding | Planned handling |
| --- | --- | --- |
| High | Existing daily budget represents maximum provider calls, not successful requests. Failures/unused retries still use it; no daily business fairness exists. | Separate success quota/reservations from cost telemetry. Atomic PostgreSQL admission and terminal transitions; seed from real usage without resetting records. |
| High | Fixed-window public throttles live in one process; restarts reset them and multiple instances would each have their own buckets. Shared mobile/NAT/proxy IPs can unfairly share a bucket. | Keep one-worker VPS topology; use shared counters for new abuse controls and soft/log-only default actions. Preserve durable monthly accounting and test concurrent independent sessions. |
| High | A timed-out/disconnected provider request may still be billable. Bounded retries do not guarantee one billed call. SDK retries are disabled, but service retries can make up to three calls. | Classify ambiguous outcomes, prevent duplicate dispatch through reservations/idempotency, record attempts/usage, and avoid blind retries of ambiguous billable failures. No claim of provider exactly-once execution. |
| High | New success quotas must survive completion/failure/cleanup races, crashes and UTC day/month rollover. Existing cleanup only marks stale attempts failed. | Consistent lock order, short transactions, terminal-state compare-and-set, reservation release once, rollover/cleanup tests, no DB transaction held across AI work. Existing business-row lock already protects monthly admission. |
| High | No live bot/risk checks or fresh-session controls yet. Anonymous cookies and IPs cannot identify unique people. | Server-side verification before AI; separate customer/admin cookies; short-lived HMAC risk counters, minimal retention, no fingerprinting; challenge/short throttle before hard rejection. |
| Medium | Exact trusted-proxy validation exists, but local phone preview collapses client IPs. Production forwarding configuration has not been exercised on the target VPS. | Keep exact peer trust, reject spoofed forwarding headers, test real deployment chain before enabling risk-based enforcement. |
| Medium | Local logos need durable volume/backups; upload writes can leave an unreferenced file if DB commit fails, and replaced files are not collected. | Retain durable volume, document backup/retention and only remove proven unreferenced files safely. Object storage is optional. |
| Medium | Referral qualification can be fabricated by duplicate payment entries or aliases for the same business; later voids/refunds can invalidate rewards. | Internal pilot, verified-payment linkage, unique DB constraints and idempotent credit/reversal events, manual distinct-business attestation. Never base rewards on reviews. |
| Medium | DB application role currently has broad migration privileges; audit triggers are defense in depth, not protection against that privileged role. | Document least-privilege/runtime-role separation as a deployment hardening item; preserve triggers and avoid schema privileges in routine app operation where configured. |
| Operational | Permanent domain/VPS, external monitoring, off-host backup/restore, production account privacy controls, legal review and remote CI are unverified. Some V1 docs describe historical pre-onboarding data. | Keep dated evidence distinct from live state; no launch claim. Update living docs as features land. |

## 4. Likely files and tables to change

| Scope | Existing files/components | Existing/new tables expected |
| --- | --- | --- |
| AI | `providers/ai/{base,factory,groq,prompt}.py`, new OpenAI adapter, `draft_service.py`, config, locks, tests | New content-free provider-attempt/usage metadata; no customer text |
| Quotas | `draft_routes.py`, `usage.py`, `cleanup.py`, config, dashboard/billing routes, `admin/Dashboard.tsx`, customer error handling | Extend/replace quota accounting around `global_daily_budget`, `idempotency_keys`, `usage_daily`; add persistent reservation/fairness structures as needed; preserve `plans`/`subscriptions`/history |
| Abuse controls | security/client-IP helpers, new risk/Turnstile/session services, customer form/config/CSP, tests | Minimal anonymous session/replay/counter metadata, scoped to purpose and retention |
| Custom sectors | models, schemas, admin routes/editor, provider service, category/topic queries | Extend `categories`, `category_default_topics` and approved attributes/guidance; keep five categories and business-topic copies |
| Storage | existing logo upload/public routes and deployment docs | Keep local `businesses.logo_key` and volume unless a demonstrated object-storage need appears |
| Referrals | new internal routes/UI, billing integration, audit, tests | Referral code/attribution, eligibility/payment link, configurable reward policy, credit/reversal ledger with unique keys |
| Delivery | `.env.example`, dependency locks, migrations, Compose/nginx, CI and docs | Additive, backed-up migrations only; no reset/reseed of customer records |

## 5. External services and configuration

- Existing PostgreSQL, independent session/TOTP secrets and Groq development credentials remain private. Do not overwrite `.env` or echo secrets. Separate production OpenAI account/key/model must be configured; no credentialed OpenAI smoke test has run.
- Turnstile needs a site key and private secret for the real hostname. Tests must use mocked verification/official test configuration. No production challenge protection is active today.
- Live IP-risk detection needs a selected provider and independently verified documentation/credentials. Until selected, explicitly mark detection unconfigured; default disabled/log-only. Do not invent endpoints or silently choose a paid service.
- No R2/S3 account is necessary for the current persistent-volume VPS design. If storage changes, require real endpoint/bucket/credentials and mocked S3 tests; never use ephemeral memory for production logos.
- VPS/domain/DNS/TLS, a GitHub repository, optional deployment SSH credentials, an off-host backup destination and an alert recipient remain operator setup. No deployment host or secret has been invented.
- New successful-generation cap: development default 100; production must explicitly supply it or startup fails. Proposed fairness default: 50 successful customer requests/business/day at a global cap of 100; validate fairness strictly below global capacity. Both configurable. Existing provider-call budget is a separate cost guard, never relabelled as successes.

## 6. Implementation sequence and decisions for approval

| Phase | Concrete scope and acceptance |
| --- | --- |
| 1 | This audit, baseline/tag/branch, backup and full verification; one docs/evidence commit, then STOP for `approved`. |
| 2 | Reuse provider interface; Groq development/OpenAI production, safe error/timeout/retry normalization and content-free telemetry. FakeProvider for app-flow tests; mocked SDK/HTTP transport for adapter unit tests, no charges. Confirm actual model/API support from primary documentation during implementation. No silent fallback. |
| 3 | Implement quota foundation before other new features: mandatory production daily cap, development 100, daily fairness, admin today view, persistent reservations/release/reconciliation, UTC rollover and contention tests. Preserve current monthly **attempt** caps, including failed accepted submissions, resetting on UTC calendar months even for yearly plans; do not silently change to subscription-anniversary resets. Global success is one validated three-draft request, not three drafts/provider attempts. |
| 4 | Optional Turnstile rendering + backend Siteverify before AI, strict server decisions, replay/failure/expiry tests, narrowly scoped CSP. Real protection requires real configuration and verification. |
| 5 | Provider-independent IP-risk service with explicit unconfigured mode; trusted-peer IP only; log-only/soft challenge or short throttle by default, documented outage policy. Hard blocking requires configured, repeated-abuse evidence. |
| 6 | Separate anonymous-session metadata and shared fresh-session/burst counters; log-only/soft defaults, no unique-human claim; preserve admin sessions, monthly/global quotas and NAT-friendly behavior. |
| 7 | Internal-only custom sectors: structured AI suggestions, admin review/edit/save, persisted topics/attributes/guidance, injection defenses and additive migration tests. Bounded admin suggestion costs tracked separately from customer three-draft quota; no per-customer sector generation. |
| 8 | Recheck storage need; retain persistent local logo volume and document why S3 is unnecessary unless deployment requirements change. No stored QR artifacts required. |
| 9 | Update existing CI rather than duplicate it; current supported pins, mocked services and complete checks. Docker VPS deployment remains optional/manual unless credentials are configured; controlled migration and image rollback documentation. |
| 10 | Internal referral pilot, no owner signup: codes/manual onboarding attribution, qualifying verified payment, anti-duplicate/self-referral checks, configurable subscription-credit policy (proposed INR 100–150), audited issuance/reversal. No automatic payment processing and no connection to Google review activity. |
| 11 | Full regression, migration/backups/rollback and deployment configuration checks where feasible; REPORT.md lists files, migrations, env, real output/failures, integrations versus unconfigured work, quota semantics, referral manual steps and production gates. Preserve V1 historical evidence. |

After approval, complete Phases 2–11 in order with lint/type/test/build gates and one `phase N: ...` commit each. Stop if a failing test cannot be fixed; never delete/skip it. Reconcile conflicting historical docs through dated decisions, preserving SPEC.md section 2 and the existing architecture. No public owner registration/dashboard, review incentives, automatic review posting or fabricated live records.

## Verification evidence

The existing harness is invoked with evidence identifiers 101 (pre-change baseline) and 102 (post-audit gate) so it runs E2E without overwriting V1 phase logs. These numbers are not new product phases. Raw command transcripts are `reports/phase-101.txt` and `reports/phase-102.txt`.

Baseline command: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1 -Phase 101`.

Baseline result: PASS. Actual output excerpts from `reports/phase-101.txt`:

```text
All checks passed!
50 files already formatted
Success: no issues found in 33 source files
9 files already formatted
PostgreSQL test migration upgrade/downgrade/upgrade and metadata check passed
78 passed, 1 warning in 61.94s (0:01:01)
Successfully built dist\strivx_backend-0.1.0.tar.gz
Successfully built dist\strivx_backend-0.1.0-py3-none-any.whl
All matched files use Prettier code style!
Test Files  5 passed (5)
     Tests  9 passed (9)
Customer route JavaScript gzip (entry + route + shared imports): 98735 bytes / 153600 byte budget
3 passed (25.1s)
PHASE 101: ALL LOCAL CHECKS PASSED
```

Frontend `npm run typecheck` (`tsc --noEmit`), ESLint and production build also exited successfully. Browser emulation measured 2282 ms under the existing harness settings; this is not a physical-device or VPS measurement. Baseline browser metadata is preserved separately in `reports/batch-2-baseline-mobile.json`.

Post-audit command: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1 -Phase 102`. Result: PASS, with all the same lint/format/type/migration/package/frontend build gates. Actual excerpts from `reports/phase-102.txt`:

```text
78 passed, 1 warning in 58.96s
Test Files  5 passed (5)
     Tests  9 passed (9)
Customer route JavaScript gzip (entry + route + shared imports): 98735 bytes / 153600 byte budget
3 passed (21.2s)
PHASE 102: ALL LOCAL CHECKS PASSED
```

Post-audit mobile emulation measured 2350 ms; metadata is `reports/batch-2-phase-1-mobile.json`. Keep the V1 `reports/customer-mobile.json` unchanged rather than overwriting its historical measurement. No credentialed provider smoke test was run. Tests were not deleted or skipped. Warnings: existing Starlette/httpx TestClient deprecation and Node NO_COLOR/FORCE_COLOR conflict. The stopped-Docker backup failure above was an environment failure, not a failed or skipped test. A documentation trailing-blank-line warning from `git diff --check` was corrected.

Phase 1 changes: this report plus dated entries in `ARCHITECTURE.md`, `DECISIONS.md`, `RUNBOOK.md`, and `LEARN.md`; private-backup metadata and complete verification/browser evidence under `reports/`. No implementation, dependency or application-migration changes. Phase 2 and all feature implementation remain unstarted pending approval.

Pre-commit staged-diff secret scan used the existing pinned Gitleaks image: 66.95 KB scanned, no leaks found, exit 0 (`reports/batch-2-phase-1-secret-scan.txt`). `git diff --cached --check` passed. Private dump archives and `.env` are excluded from the commit.
