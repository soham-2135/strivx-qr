# Runbook

## Batch 2 audit checkpoint, 2026-10-17

Work is on `batch-2`; committed V1 is tagged `v1-baseline` at `3ecbb1a`. Stop after the Phase 1 audit until the founder says `approved`. See [audit and backup/restore instructions](BATCH_2_PHASE_1_AUDIT.md). The live local DB now contains real business/account/subscription/payment records; older statements below about the empty initial database describe historical build evidence only.

Before the baseline test migrations, a private custom-format backup was saved under `reports/raw/batch-2-pre-audit-20261017T083156Z.dump`; its size/hash/archive validation are in `reports/batch-2-backup.json`. The dump is ignored and must remain private. Restore only into a new empty database using binary stdin, validate before switching the connection, and retain the original DB. Back up the current DB again before later migrations; back up logos and recovery keys separately. No application migration or environment-file change is part of Phase 1.

The existing full suite uses isolated `strivx_test` and `strivx_e2e` databases. Evidence identifier 101 records the pre-change baseline and 102 the post-audit gate; these are not product-phase numbers. Do not use an application DB for test migration resets.

Updated 2026-10-16. Local Docker preview: http://localhost:18080. The founder-supplied key is stored only in ignored `.env`, with Groq selected for development. No app businesses/accounts/plans/payments have been fabricated. No remote VPS deployment or live alert service has been configured.

## Temporary phone access

`localhost` in a QR targets the scanning phone itself. To test the existing app over the Internet without migrating it, run `backend/.venv/Scripts/python.exe scripts/phone_preview.py start` from the repository root. This starts a Cloudflare Quick Tunnel through an allowlisted customer-only nginx proxy, updates only private `.env` PUBLIC_BASE_URL and restarts backend/frontend to refresh generated QR destinations. Auth/admin/docs/internal routes are blocked on the tunnel; use http://localhost:18080/admin on this PC for administration. No inbound firewall ports are opened. No account, business status, plan, subscription or payment is created/activated by this helper.

Current public URL/checks are in reports/phone-access.json; new PNGs are ignored under reports/raw/phone-qr-*.png. Download a fresh QR from the admin QR tab after starting the helper. Previously downloaded localhost QRs cannot change. The app's business slugs stay the same; only this temporary development origin changes. A genuinely inactive business still shows unavailable and exposes no Google destination, as the founder explicitly requested.

Keep the PC awake, online and Docker running. Quick Tunnels have no uptime guarantee and a new tunnel gets a new hostname; never bulk-print these temporary URLs. Stop with `backend/.venv/Scripts/python.exe scripts/phone_preview.py stop`; it stops just the two preview services and restores the previous base URL if the operator has not changed it. Restarting the tunnel requires fresh QR downloads. [Official Quick Tunnel documentation](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/), checked 2026-10-16. This is temporary testing, not ChatGPT hosting or the permanent VPS deployment.

## Local installation and startup

Requirements: Docker Compose supporting `!reset`, Python 3.12/uv and Node >=22.12. From the root, copy `.env.example` to private `.env`; generate a random PostgreSQL password, >=32 random-character session secret and an independent Fernet key. Set DATABASE_URL to the local loopback PostgreSQL URL on port 54329 for host tools; compose overrides it to `db:5432` inside backend. Never print the env file or use `docker compose config` without `--quiet` in shared logs.

```powershell
uv sync --project backend --frozen
cd frontend
npm ci
npx playwright install chromium
cd ..
docker compose up -d --build
docker compose exec backend .venv/bin/alembic upgrade head
docker compose exec backend .venv/bin/python -m app.cli seed-categories
docker compose exec backend .venv/bin/python -m app.cli create-admin
```

Migrate once before readiness checks on a fresh database. CLI prompts for credentials; no default account. Login at `/admin`, enroll an authenticator, then verify six digits. Synchronize host clock. Keep TOTP_ENCRYPTION_KEY backed up separately and encrypted; losing it requires account recovery/reset. Create a second trusted super-admin before relying on the service. Self-deactivation and removal/reset of the last super-admin are blocked.

Create plans first, create an actual business with its copied Google review link, test the link, mark verified, assign explicit UTC subscription validity and activate. Availability requires all conditions. Download PNG/SVG from QR tab only after setting the permanent public domain. Keep printed codes at >=3cm and test physical output.

## Verification

Create separate empty `strivx_test` and `strivx_e2e` databases with the local database role. Tests refuse other names and never use Groq. The phase script stops on any failure and captures command output:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1 -Phase 7
```

It runs ruff/format/mypy, migration up/down/up plus metadata comparison, pytest, Python package builds, ESLint/Prettier, tsc, Vitest, production frontend build/bundle budget and Playwright against built assets. Browser fixtures exist only in the isolated E2E database. Test-only TOTP clocks are deterministic; real app time is untouched.

Explicit live acceptance (consumes quota; synthetic in-memory inputs, metrics only):

```powershell
backend/.venv/Scripts/python.exe scripts/live_groq_acceptance.py --live
backend/.venv/Scripts/python.exe scripts/backup_restore_drill.py
```

From frontend: `node scripts/audit-local.mjs http://localhost:18080` reproduces Lighthouse. Compact reports are tracked; raw screenshots/audits/backups are ignored. See REPORT.md for actual outputs. A score or passing fake test does not prove phone performance, AI factual fidelity or remote deployment.

## VPS deployment and separate staging

Founder supplies real domain/contact/legal identity, VPS access, region and separate low-spend staging Groq credentials. Initial sizing assumption: 2 vCPU/2 GiB RAM, adequate disk plus backup space. It is not a measured capacity claim. Use separate staging checkout/project/database/volumes/domain/keys; never run tests against production.

Install Docker and host Caddy, restrict inbound ports to SSH/80/443, maintain host updates/time synchronization and a non-root operator account. Store checkout at `/opt/strivx`, `.env` mode 600. Build immutable images and keep the previous image references. Set BACKEND_IMAGE/FRONTEND_IMAGE to version tags/digests; set APP_ENV=production, real HTTPS PUBLIC_BASE_URL, real CONTACT_EMAIL, ALLOWED_ORIGINS containing only the real HTTPS origin, AI_PROVIDER=openai, explicit supported AI_MODEL and OPENAI_API_KEY, independent random secrets, WEB_CONCURRENCY=1. Groq is for development; the production provider is OpenAI under the approved batch-2 decision. Confirm provider ZDR/no-training and spend controls before customer input.

Use the supplied override:

```sh
docker compose -f docker-compose.yml -f docker-compose.production.yml config --quiet
docker compose -f docker-compose.yml -f docker-compose.production.yml up -d db
docker compose -f docker-compose.yml -f docker-compose.production.yml run --rm --no-deps backend .venv/bin/alembic upgrade head
docker compose -f docker-compose.yml -f docker-compose.production.yml up -d --no-build
```

Wait for PostgreSQL health before migration. Bootstrap categories/admin with the same `-f` files. Set SITE_DOMAIN in the host Caddy service environment and install `deploy/Caddyfile`; validate with `caddy validate` before reload. Point DNS A/AAAA at the VPS, remove non-working AAAA, allow certificate issuance and verify actual HTTPS/HSTS/security headers. Configure the contact mailbox; test receipt manually.

The production subnet is `172.30.71.0/24`: host gateway `.1`, DB `.2`, nginx `.3`, backend `.4`. Check conflicts before deployment. Host Caddy reaches loopback 18080; nginx trusts forwarding from `.1` only and overwrites X-Real-IP; backend trusts `.3` only with Uvicorn proxy-header interpretation disabled. PostgreSQL has no production host port. Verify the actual Linux packet peer before enabling traffic. If changing topology, change both exact trust settings together and retest spoof rejection. Do not expose port 18080 publicly.

Health: HTTPS `/healthz` checks process; `/readyz` checks DB. Check `/api/v1/public/config`, `/robots.txt`, `/sitemap.xml`, unknown/suspended `/r/*`, and noindex/header behavior. Exercise auth/2FA/CSRF through the real TLS origin and inspect Secure/httpOnly/SameSite cookie flags. Record image IDs, migration head, health and operator/time. This run verified local Docker only; remote staging/TLS is an owner-assigned launch exception in REPORT.md.

## Backups, retention and restore

Install `deploy/backup.sh` root-owned/executable. Schedule daily at 02:15 UTC, plus daily cleanup at 02:45:

```cron
15 2 * * * /opt/strivx/deploy/backup.sh >> /var/log/strivx-backup.log 2>&1
45 2 * * * cd /opt/strivx && docker compose -f docker-compose.yml -f docker-compose.production.yml exec -T backend .venv/bin/python -m app.cli cleanup >> /var/log/strivx-cleanup.log 2>&1
```

Backups include custom-format PostgreSQL dump and logos, private host directory, at least 14 days. Independently encrypt/copy backups off-host and separately protect recovery secrets; the off-host destination is a founder decision. Monitor backup age, disk space and job failures. The supplied daily script was syntax-checked, not installed or scheduled on a VPS.

Actual local drill: `scripts/backup_restore_drill.py` dumped app DB, restored a unique `strivx_restore_*` DB, compared all table counts, migration head and integrity triggers, then dropped only that scratch DB. Report: reports/backup-restore.json. This app database currently contains default category data only; verify a representative private staging backup before launch.

Scratch restore on VPS: use `createdb` with a unique scratch name, pipe dump into `pg_restore --exit-on-error --no-owner -d scratch`, compare counts/schema/triggers and use an isolated app configured for scratch with FakeProvider and no public traffic. Drop only the confirmed scratch name. For disaster recovery stop writes first, restore into a new database/volume, restore logos and secrets, run readiness/read checks, then switch DATABASE_URL. Do not overwrite the only surviving database or downgrade migrations blindly.

Cleanup: login attempts >30 days, expired sessions/key metadata, usage/audits >24 calendar months; stale pending generations fail once after two minutes. No raw usage_events are collected. Financial history is retained and must be covered by the legal retention policy. Audit entries cannot be edited; age-limited privileged retention is the only delete path. Replaced logos are not automatically garbage-collected; account for disk usage and remove only proven unreferenced assets with a backup.

## Rollback and incidents

Keep previous immutable images. Use backwards-compatible expand/contract migrations: first add compatible fields, deploy, migrate data, remove old fields only after the rollback window. Switch image refs to previous release with `up -d --no-build`, check DB readiness/public config and an authenticated workflow, then monitor. Do not downgrade schema as a routine rollback.

`scripts/rollback_drill.py` switches the local compose stack to saved Phase 6 images, checks backend DB readiness, marketing/config/plans, then always restores Phase 7. Actual result is reports/rollback.json. It is local smoke coverage, not proof of full staging rollback. Repeat with representative staging data and auth/customer workflows before launch.

AI outage: customers receive a friendly temporary error and safe retry; consumed submissions need explicit new generation because drafts are never replayed. Check request IDs/status/durations, provider status/account limits and cap configuration. Never enable request-body/SDK debug logs or substitute fake drafts. Correct configuration/provider issue, run synthetic acceptance, then resume. A provider 429 or invalid set stays within three attempts/30 seconds; changing cap env requires container restart, no code deploy.

DB outage: readiness fails; investigate service/disk/credentials using private tools, keep public errors generic. Preserve volume and take a backup before repair. After interrupted generation, run cleanup to reconcile stale attempts; it does not call AI or duplicate counts.

## Monitoring and limits

Docker healthchecks cover DB/backend; frontend exposes both health URLs. Founder must enable an external HTTPS uptime check every minute with an actual alert recipient, test an alert and recovery, and monitor backup freshness/disk plus safe 5xx/circuit-breaker rates. No monitoring account, outbound notifications or billing service was created. This remains a launch gate.

One worker/instance only; process rate buckets reset on restart, shared NAT addresses may share limits, honeypot can be bypassed. DB caps remain persistent. No autoscaling/HA. The local load sanity workload was 20 FakeProvider HTTP generations at concurrency four; approve expected peak and repeat on staging. Whitespace-based word length rules need manual validation for unspaced scripts. Language/factual correctness cannot be proved by schema checks. No API draft text is stored; a lost successful response cannot be replayed. No owner accounts/payment gateway/automated renewals/contact forms exist by design.

## Legal and launch checklist

REQUIRES REVIEW BY A QUALIFIED LAWYER BEFORE LAUNCH: Privacy Policy and Terms. Scaffolds accurately disclose AI third-party processing and aggregate analytics, but identity, jurisdiction, notices/rights/retention/provider terms and applicable DPDP obligations need counsel. Keep visible TODO until reviewed. Complete the owner-assigned section-17 checklist in REPORT.md before publishing.

## Batch 2 quota rollout

Back up DB and drain old backend workers before migration batch2_daily_quotas; do not mix old/new accounting workers. Set production GLOBAL_DAILY_GENERATION_LIMIT explicitly and BUSINESS_DAILY_GENERATION_LIMIT below it (development defaults 100/50; minimum global capacity 2). GLOBAL_DAILY_CALL_LIMIT remains a distinct conservative provider-call guard. Restart to change trusted env caps; monitor admin today metrics and content-free ai_attempt logs. Stale reservations reconcile every minute after a two-minute lease; inspect reconciliation_failed logs and use cleanup CLI if needed. Daily reset 00:00 UTC/05:30 IST; monthly attempts reset on UTC calendar month. Roll back images only to schema-compatible releases; never remove quota history to restore capacity.

## Turnstile setup

After backed-up migration batch2_challenges, register the permanent customer hostname in Cloudflare Turnstile, set TURNSTILE_SITE_KEY and private TURNSTILE_SECRET_KEY, then TURNSTILE_ENABLED=true and restart. Never use production test keys or commit secrets. The server expects action draft, exact PUBLIC_BASE_URL hostname and fresh tokens. Check a real challenge, expiry, replay and network failure on that host; automated tests use mocks only. CSP configs already allow the exact Cloudflare origin. Keep keys separate per environment; clock synchronization matters. Disabled mode makes no protection claim.

## IP reputation and abuse actions

Apply backed-up migration batch2_risk_counters. Default IP_RISK_ENABLED=false, IP_RISK_PROVIDER=none, RISK_ACTION=log_only and RISK_OUTAGE_ACTION=log_only. Dashboard labels detection unconfigured. Optional IP_RISK_PROVIDER=ipinfo_privacy requires IP_RISK_ENABLED=true, private IPINFO_TOKEN and an account entitled to the documented Privacy Standard API; verify entitlement and request/spend controls independently. No live detection smoke test has run. RISK_THROTTLE_SECONDS defaults 5 (max 30), one pause per counter window. reject_repeated is explicit opt-in and uses RISK_REJECT_THRESHOLD; avoid it for NAT-heavy traffic. Challenge actions require Turnstile; TURNSTILE_MODE=risk requests it only after a server decision. Validate the exact proxy trust chain on the VPS first. Never trust arbitrary XFF or use phone-preview proxy IPs as unique customers.

## Customer security sessions

Apply backed-up migration batch2_customer_sessions before new backend startup. CUSTOMER_SESSION_HOURS=24, CUSTOMER_SESSION_WINDOW_SECONDS=600, CUSTOMER_FRESH_SESSION_LIMIT=12, CUSTOMER_SESSION_REQUEST_LIMIT=5 and CUSTOMER_SESSION_ACTION=log_only are defaults. Review false positives before changing actions; challenge requires Turnstile, throttle is short. Anonymous cookies use Secure/__Host- only in production and are independent of admin login. New security privacy copy requires legal review. Expired sessions/counters are removed by background/CLI cleanup. A cookie reset is a weak signal, never proof of a distinct person or abuse.

## Custom sectors

Apply backed-up migration batch2_custom_sectors. In admin Sectors, enter a name/optional description, request suggestions if desired, edit topics/attributes/guidance and tick approval before saving. Up to 12 distinct topics plus attributes combined, 40 characters each; guidance/description max 500. Select the saved sector when creating/editing a business. Guidance cannot override rating integrity or invent experience. SECTOR_SUGGESTIONS_DAILY_LIMIT defaults 10 per admin/UTC day and failed suggestions count. Manual settings remain available when AI fails. Verify the real configured provider separately before claiming live suggestion quality. No V2 owner flow is included.

## Storage deployment check

See STORAGE.md. Confirm the persistent logos named volume is mounted at /data/logos before serving customers; back it up separately and never remove volumes during image rollback. No S3/R2 settings or memory backend are implemented. Existing private backup tooling includes logos; the actual VPS schedule and off-host recovery still require operator verification.

## Batch 2 CI and releases

See CI_DEPLOYMENT.md and the intentionally incomplete .env.production.example. GitHub workflow validation passed locally; remote execution requires pushing a repository and setting the actual primary branch/protection. No automatic deploy secrets/job exist. Release only tested immutable quota-aware image pairs; back up/drain/migrate/check before traffic. Never roll back to quota-unaware V1 images after batch-2 accounting starts and never downgrade away financial history.

## Referral pilot operations

See REFERRALS.md. Only a super-admin may enable/configure the pilot, issue subscriber codes, attribute before payment and explicitly grant after verified external payment. Amounts are paise; ₹500 is 50,000 paise. Check earlier financial entries manually if the old display caused confusion; this release does not change stored values. Confirm actual credit application externally before marking applied. Record refunds externally and void qualifying payments; an applied reward reversal needs manual recovery. Do not connect incentives to customer reviews.

## Local release evidence helpers

`scripts/batch2_release_check.py migrate` is a one-time local V1-to-batch-2 drill: it stops application writes, refuses pending generations or an unexpected baseline revision, takes DB/logo backups, applies additive migrations through the freshly built Docker backend and checks original core row hashes. It is not a generic production migration runner. `scripts/backup_restore_drill.py --batch2` makes a fresh private dump, restores into a unique scratch DB, compares row hashes/counts/triggers/head and drops only that scratch DB; run with writes stopped. `scripts/batch2_release_check.py smoke` checks local HTTP without invoking AI. The old V1 rollback drill refuses batch-2 schemas. Use compatible image pairs and CI_DEPLOYMENT.md on the VPS; never delete volumes or downgrade accounting tables.
