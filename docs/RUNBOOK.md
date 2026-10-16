# Runbook planning record

## Implementation update

Phase 6: set a real CONTACT_EMAIL and PUBLIC_BASE_URL before publishing. Pricing comes only from published plans; no published plans means no pricing section. The app shows the five default sectors after `seed-categories`. Privacy and Terms still display: REQUIRES REVIEW BY A QUALIFIED LAWYER BEFORE LAUNCH. Supply legal identity/contact and obtain applicable-law/provider-processing review before replacing this internal scaffold.

Local preview: http://localhost:18080. This workspace's private .env deliberately uses FakeProvider for keyless preview; it is not production configuration. Run `node scripts/audit-local.mjs http://localhost:18080` from frontend to reproduce the Lighthouse audit after Docker build/start. Chromium must be installed with Playwright first. Raw screenshots/audit artifacts are ignored under reports/raw; the compact scores are tracked.

Phase 5: super-admins configure Plans, then assign explicit UTC subscription validity in each business's Subscription & Payments tab. Record an external payment as pending; verify only after confirming receipt through the bank/UPI/cash process. An ordinary admin can record but cannot verify/void/export/edit plans or subscription validity. A verified entry is corrected by reasoned void plus replacement, never by overwriting financial fields.

Schedule `docker compose exec -T backend .venv/bin/python -m app.cli cleanup` daily using the VPS scheduler. It removes expired metadata/sessions/old login attempts and old aggregates/audits under retention policy, and reconciles stale interrupted generation attempts once. Run manually after an outage as needed. There is no usage_events table because optional raw events were unnecessary. Financial history is retained; consult the launch legal review for required financial-record retention.

Phase 4 provider selection is explicit. For real development, set AI_PROVIDER=groq, AI_MODEL=openai/gpt-oss-20b and GROQ_API_KEY; a missing key now fails startup. For deliberate keyless local tests, AI_PROVIDER=fake is allowed only outside production and visibly labelled in generated results. The automated suites and E2E server always use FakeProvider in isolated databases. Do not point synthetic test suggestions at real Google publishing.

Generation retries: retry the same submission key after a network failure; a terminal consumed key returns already-completed/failed because no draft text is retained. Start a new generation explicitly for a new attempt. Provider outages yield a clean temporary-unavailability error. In-process limits reset on restart; never run multiple workers/instances. Monthly/global DB counts do not reset on process restart.

Phase 3: download QR PNG/SVG from a business's QR Code tab; the QR always points at configured PUBLIC_BASE_URL, so set the real HTTPS domain before printing. Configure a valid subscription before activating public availability (administration in Phase 5). Never use a temporary localhost domain for production print runs. The physical print/scan check remains manual.

Phase 2 bootstrap: after migrations, run `docker compose exec backend .venv/bin/python -m app.cli seed-categories`, then `docker compose exec backend .venv/bin/python -m app.cli create-admin`. The second command prompts for email/password without printing the password. First sign-in at `/admin` requires an authenticator: add the displayed setup key and verify the current six-digit code. Keep the VPS clock synchronized. No registration endpoint/default account exists. Reset another account's 2FA via Team accounts; it revokes all their sessions. Protect backed-up TOTP_ENCRYPTION_KEY separately from the database.

The planning text below is historical Phase 0 context. Phase 1 now supplies code, lockfiles, compose and `scripts/verify.ps1 -Phase N`; see each PHASE_N_REPORT and `reports/phase-N.txt` for actual evidence. Install Python 3.12/uv and Node >=22.12. Run `uv sync --project backend --frozen` and `npm ci` from frontend. Generate private `.env` values from `.env.example` (32+ random session-secret characters and a Fernet encryption key); set POSTGRES_PASSWORD and DATABASE_URL. No real credentials are distributed.

Local start: `docker compose up -d --build`, then `docker compose exec backend .venv/bin/alembic upgrade head` as the explicit migration step. Frontend binds only `127.0.0.1:18080`; place a VPS TLS proxy in front before production. PostgreSQL development port binds loopback only. Backend uses exactly one worker. Set TRUSTED_PROXIES explicitly when deploying; never trust arbitrary forwarding headers.

Tests require a separate `strivx_test` PostgreSQL database. The verifier applies/downgrades/reapplies migrations only there; never point it at production. Tests enforce the database name and use FakeProvider. The app database is independent. Both containers run application processes without root privileges.

Phase 0 only, updated 2026-10-16. Application, containers, migrations, CI and operational commands are not implemented. This document records requirements and future verification work; it is not an executable setup guide yet.

## Development AI configuration

Use `AI_PROVIDER=groq`, `AI_MODEL=openai/gpt-oss-20b` and a privately configured `GROQ_API_KEY`. Use a separate low-spend staging key. Never put a real key in documentation, browser code or Git. Keyless automated tests use FakeProvider with no outbound network calls. Production must reject fake mode and missing/insecure settings.

Phase 4 must check model access and schema compatibility, then run and manually review 20 varied staging requests, including low ratings, empty notes/topics, adversarial notes and intended languages. Record only safe outcomes/metrics, not customer names/notes/drafts. Test provider 429, timeout, 5xx, invalid/refused/truncated content and deadline exhaustion using mocks.

Before real customer input: inspect Groq Data Controls, enable available ZDR and record dated confirmation without secrets. Documentation was checked, account settings were not. Confirm the selected production provider separately. Privacy copy must identify the actual provider and accurately describe any approved RAM replay window.

## Hosting and storage decisions still needed

DEPLOY_TARGET, region, domain, brand and contact email are unconfirmed. Proposed launch: same origin, one backend instance/worker, Postgres 16, private persistent logo volume. Validate this against the selected host before producing deployment files. Use a separate staging database and keys. No deploy or external hosting changes were made in Phase 0.

Phase 1 creates a complete safe `.env.example`, git-ignored `.env`, dependency locks and local compose instructions. Later configuration covers database URL/pool/timeouts, origins/trusted proxies, public URL/contact/currency, session lifetimes and encryption/HMAC keys, provider/model/timeouts, cap/bot/rate limits, logo storage and environment mode. Never log secret settings or customer request bodies.

## Deployment, rollback and recovery gates

- Build pinned frontend/backend artifacts; run the full applicable CI checks. Deploy as a non-root user.
- Run migrations once as an explicit deployment step, never concurrently from worker startup. Verify `/healthz` and DB-backed `/readyz`.
- Set HTTPS, HSTS, security headers, actual `/r/*` HTML noindex, routing fallback and cache behavior. Configure DNS and contact email.
- Back up PostgreSQL daily with >=14 days retention. Select backup destination/access restrictions after the host is chosen. Back up logo assets and required encrypted-secret recovery material securely.
- Actually restore to a scratch DB, verify counts/relations and app read access, and record result/date. No restore has been run yet.
- Test rollback to a previous image using compatible expand/contract migrations on staging before production.
- Choose an uptime/alert service and recipient before launch. Monitor health, safe error rates and global circuit-breaker events. No service/account has been selected.
- Add host-scheduled cleanup: login attempts after 30 days; expired sessions; usage_daily after 24 months; optional usage_events after 90 days; audit logs only through a privileged retention process after at least 24 months, never an editing endpoint. Expired rate buckets and idempotency metadata also need bounded cleanup.

## Provider outage procedure to implement

Customers receive a stable temporary-unavailability error and can retry safely. Inspect safe request IDs, error codes, latency, health, provider status and cap settings. Never enable prompt/body debug logging. Do not silently substitute fake drafts or another vendor. Reenable generation only after configuration/provider recovery; document the incident without customer text. Restart loses pending/replay RAM state; content-free consumed keys prevent an automatic duplicate call within the retained key window.

## Outstanding launch gates

REQUIRES REVIEW BY A QUALIFIED LAWYER BEFORE LAUNCH: Privacy Policy and Terms. Pages do not exist yet. Confirm launch jurisdiction and applicable privacy requirements with qualified counsel; this runbook supplies no legal conclusion.

Also unverified: enforced 2FA, scans at 3 cm/5 cm on iOS/Android, Google URL allowlist, actual provider no-training/retention settings, provider/application spend controls, real phone customer flow, performance, security review, load test, backups, restore, rollback, monitoring and all SPEC.md section 17 gates. The founder performs physical phone/print acceptance. No TODO is a completed gate.
