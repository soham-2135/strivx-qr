# V1 implementation and verification report

Date: 2026-10-16. Branch: `codex/v1`. Phases 1–7 implemented and checked locally. This is **not a production-launch signoff**: remote staging/VPS, live TLS/alerts, legal review, provider account controls and physical-device acceptance remain owner-assigned exceptions below.

The supplied Groq key is saved only in ignored local `.env`; development selects Groq `openai/gpt-oss-20b` behind DraftProvider. No secret is included here. All automated tests use FakeProvider. The separately invoked live acceptance consumed provider quota using synthetic in-memory inputs, with metrics only retained.

Post-build update, 2026-10-16: the founder created their actual admin/business, then requested phone scanning. Localhost QRs were not reachable from the phone. A customer-only Cloudflare Quick Tunnel now supplies a temporary HTTPS origin, with admin/auth routes blocked publicly. The private QR base URL was updated and fresh actual-business QR PNGs decoded and checked against live HTTPS responses. The founder explicitly requested that the business remain inactive; no trial/subscription/payment or status change was made. The customer page therefore correctly shows unavailable. Runtime checks/current origin are in reports/phone-access.json, and lifecycle commands/limitations are in RUNBOOK.md. This does not change the unfinished permanent-VPS launch gates or imply a physical phone scan has been observed.

Phone-access regression command: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1 -Phase 8`. Actual output: `78 passed, 1 warning in 48.09s`, `Tests 9 passed (9)`, `3 passed (23.7s)`, `PHASE 8: ALL LOCAL CHECKS PASSED`. The numeric report identifier denotes this post-build regression run, not an additional product phase. Current emulated interactive time is 2366ms; the original Phase 7 measurement is preserved separately. The public HTTPS QR decoded exactly, page returned 200, inactive API returned 410 without Google URL, public login POST returned 404, and the actual HTTPS page rendered at 360px with no overflow or Google link. All automated tests used FakeProvider; the live inactive-business checks made no AI calls.

## What is built

- Dockerized FastAPI/Python 3.12, React/Vite/strict TypeScript, PostgreSQL 16, migrations, configuration validation, safe errors/request IDs, CI workflow and design tokens.
- Internal admin login with Argon2id, DB sessions/lockout, CSRF, mandatory TOTP, role checks, bootstrap CLI and team administration. No default accounts or public signup.
- Real business CRUD, editable sector-derived topics, immutable random slugs, validated/manual-tested Google destinations, status/archive confirmations, metadata-stripped logo upload, branding, usage and append-only audit views.
- Printable QR PNG/SVG, decode-tested immutable app payloads, public field allowlist, noindex/no-store, subscription-aware available/unavailable pages and atomic aggregate visits.
- Provider interface, real Groq strict JSON adapter and FakeProvider; bounded deadlines/retries, exactly-three/quality validators, process limits/honeypot, persistent monthly/global caps and content-free idempotency. Mobile form → three editable drafts → clipboard/fallback → customer-controlled Google destination. Identical flow for ratings 1–5.
- Real dashboard aggregates, admin-managed plans, manual subscriptions, pending/explicitly verified payments, rejection/void history and CSV export. No gateway or automatic payment success/subscription activation.
- Responsive marketing, real published-plan pricing, manual contact onboarding, FAQ, privacy/terms scaffolds, robots/sitemap, local assets and no tracking. No invented app businesses, prices, testimonials, payments or analytics.
- Security review, production compose/Caddy/nginx templates, daily backup/retention script, cleanup CLI, measured load/mobile/Lighthouse checks, actual local restore and image rollback drills, operating/recovery docs.

## Phase history and evidence

Every phase's lint, types, applicable tests and builds passed before its commit. Individual reports and captured output are under docs/PHASE_N_REPORT.md and reports/phase-N.txt. Phase 7 is the commit containing this report; its hash cannot be embedded in itself.

| Phase | Commit | Result |
| --- | --- | --- |
| 1 foundations | `99dff8b` | Passing phase gate; Docker runtime and migration round trip. |
| 2 admin | `4313db0` | Passing phase gate, protected admin/router enumeration and browser CRUD. |
| 3 QR/public | `2615548` | Passing phase gate, QR decode and public availability. |
| 4 drafting | `1abaa11` | Passing phase gate using FakeProvider; real key acceptance subsequently recorded in Phase 7. |
| 5 billing/analytics | `76cd1c6` | Passing phase gate, accounting/concurrency/payment/retention checks. |
| 6 marketing | `077384f` | Passing phase gate and recorded Lighthouse/accessibility/SEO. |
| 7 verification/operations | Current report commit | Passing final local gate; external launch exceptions assigned below. |

Final full command:

```text
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1 -Phase 7
All checks passed!
50 files already formatted
Success: no issues found in 33 source files
No new upgrade operations detected.
PostgreSQL test migration upgrade/downgrade/upgrade and metadata check passed
78 passed, 1 warning in 34.54s
Successfully built dist\strivx_backend-0.1.0.tar.gz
Successfully built dist\strivx_backend-0.1.0-py3-none-any.whl
All matched files use Prettier code style!
Test Files  5 passed (5)
Tests  9 passed (9)
Customer route JavaScript gzip (entry + route + shared imports): 98735 bytes / 153600 byte budget
3 passed (14.7s)
PHASE 7: ALL LOCAL CHECKS PASSED
```

No failing test was deleted, skipped or marked expected failure. First Phase 7 browser run failed Cancel-button initial focus; the component now explicitly focuses Cancel after showModal. The same assertion, Escape/restore-focus checks, explicit payment verification, customer clipboard fallback and refresh loss passed in the full rerun. PowerShell's original transcript omitted native output; a merged-output runner was added so the final transcript retains actual commands and output. During that capture rerun, Docker Desktop stopped, causing DB migration timeout and Lighthouse connection-refused errors. The runtime was restarted and unchanged checks rerun. The Docker interruption transcript is reports/phase-7-docker-interruption.txt; no test was weakened to handle it. Early per-phase transcript markers and actual session output summaries remain in the per-phase reports.

Known tool warnings: Starlette deprecates its current httpx TestClient integration; Node reports NO_COLOR/FORCE_COLOR overlap in the Playwright launcher; pip-audit recommends fully hashed exports. These were not hidden. Dependency audit used exact lockfile versions with no dependency re-resolution.

The added capture helper initially hit a Windows cp1252 encoding error on Vite's checkmark. Explicit UTF-8 on both helper stdout and PowerShell native decoding fixed capture; no product test/code was changed for this issue. The capture failure is retained in reports/phase-7-capture-encoding.txt.

Additional executed evidence:

| Command/check | Actual result / artifact |
| --- | --- |
| Explicit `live_groq_acceptance.py --live` | First fast batch 15/20; paced rerun **20/20** valid three-draft sets, 23 provider attempts, three validation retries. reports/live-groq-initial.json and reports/live-groq.json. No qualitative human review or remote staging claim. Initial failures lacked per-attempt telemetry, so their cause is not asserted. |
| FakeProvider HTTP load | 20/20 HTTP 200 at concurrency 4; exact counters `(20,20,0)`. First p95 1.594s/max 1.641s; standalone rerun p95 **1.141s**/max **1.172s**, output in reports/load-sanity.txt. Local sanity workload, not a measured VPS capacity guarantee. |
| Built customer mobile page | Phase 7: 360×800, 150ms latency, 200000 bytes/sec download, CPU 4× slowdown: **2062ms interactive**, no horizontal overflow. reports/customer-mobile-phase-7.json. Later regression measurement is reports/customer-mobile.json. Emulation is not a physical-phone test. |
| Lighthouse | Final local Docker marketing: **performance 92, accessibility 100, SEO 100**, FCP 2595.9ms/LCP 2819.9ms. reports/lighthouse-summary.json; accessibility/SEO gate enforced by audit script. Raw screenshots/audit ignored under reports/raw. |
| `backup_restore_drill.py` | **PASS**, 36032-byte real local DB dump, scratch restore matched every table count, migration `payment_invariants`, immutable-slug/append-only-audit/payment triggers; scratch dropped. reports/backup-restore.json. At the drill the app held five categories/26 default topics, all other tables empty; the founder created their real admin/business afterward. |
| `rollback_drill.py` | **PASS**, Phase 6 image smoke/readiness → Phase 7 restoration, no migration downgrade; marketing/config/DB readiness HTTP 200 and zero fabricated published plans. reports/rollback.json. |
| Production templates | `compose ... config --quiet`, production `nginx -t`, and `sh -n deploy/backup.sh` passed locally. No VPS scheduling or TLS issuance implied. |
| Dependency audits | pip-audit: `No known vulnerabilities found`; npm audit: `found 0 vulnerabilities`. reports/security-audit.txt. |
| Operational scripts | Project-rule ruff check/format passes; operational smoke checks are separate from automated tests. |
| Secrets | Full six-commit history scan: `no leaks found`; final staged scan captured in reports/secret-scan.txt. `.env` ignored/untracked. |

Final Docker images build and local `/healthz`, `/readyz`, security headers and SEO/public smoke results are captured in reports/docker-smoke.json. Local preview: http://localhost:18080. GitHub Actions workflow is supplied; no remote CI result is claimed.

## Decisions made

Complete rationale and dated primary-source checks: docs/DECISIONS.md. All implementation choices made in this run are consolidated here:

1. Docker on a single VPS, one backend worker/instance; no Redis/queues/owner accounts. Initial 2-vCPU/2-GiB operating assumption and four-concurrent-request sanity workload; operator must verify real peak.
2. Bounded thread-safe in-process limits, configurable by env; restart resets these only. DB lockout and global/monthly accounting persist. Honeypot, no external CAPTCHA.
3. Database opaque sessions, 30-minute idle/12-hour absolute limits, five-minute restricted password challenge, mandatory TOTP, rotated cookie, production Secure/httpOnly/SameSite=Lax `__Host-` cookie, Origin+CSRF for mutations.
4. Argon2id, 12–128-character passwords/common-pattern blocking, preserve password whitespace; bootstrap CLI without defaults. Serialize account changes and sole-admin verification rules.
5. Local private logo volume, <=1-MiB PNG/JPEG/WebP, <=4096px input/512px stored PNG, new-image metadata stripping and random filenames; no SVG input/QR overlay.
6. INR only, integer paise, explicit manual payment verification, no automatic subscription activation; positive payments and explicitly configured zero-price plans allowed.
7. Groq DraftProvider adapter with `openai/gpt-oss-20b` strict JSON; production provider/privacy approval separate. No unused Anthropic SDK or silent fallback. Key only local env.
8. Temperature .9, low reasoning, 2048 completion tokens, three attempts maximum, 12 seconds per attempt/30 total, SDK retries disabled. Application validators recheck strict shape, count, length, contacts/meta, openings, length spread and trigram similarity .35.
9. FakeProvider in every automated test and explicit offline development only, rejected in production. Fake output labelled and has no Google publishing link. Live acceptance outside tests, synthetic in-memory inputs, metrics only, paced eight seconds between cases after initial failures.
10. Privacy wins over response replay: never store completed drafts, including RAM cache. HMAC/state/time metadata only, 24-hour expiry. Duplicate pending/completed/failed errors are stable; explicit regenerate starts a new logical attempt.
11. Monthly cap includes failed attempts; internal retries count once. Global budget conservatively reserves maximum call allowance. UTC boundaries/exclusive subscription end; stale pending reconciles once after two minutes. Terminal reconciled results cannot return uncounted drafts.
12. Reserve/commit before network I/O; sequential DB work in threadpool to avoid event-loop deadlocks; release short session-auth lock before admin locks. Mutations/audits atomic.
13. Minimal plan/subscription/usage schema moved into Phase 3 as a public-availability prerequisite; billing administration remained Phase 5.
14. Public availability requires active/unarchived business, manually verified Google link and active/trialing subscription within validity/grace; recheck after AI. Known unavailable 410/unknown 404; omit Google URL, no-store.
15. Versioned API namespaces; immutable secure random slug with private UUID. QR points only at permanent app URL; Q correction, >=4-module quiet zone, integer-scaled >=1024 PNG plus SVG.
16. Exact spec Google host allowlist/conservative parsed paths, manual actual destination testing and no server-side fetch/redirect parameter. Official guidance does not certify every allowlisted link.
17. Native semantic UI/Tailwind tokens, light mode, native modal focus/Escape, separate lazy surfaces; enforce 150-KiB customer JS gzip budget including shared imports.
18. Published-plan pricing only; absent pricing hidden, absent contact disclosed; no invented testimonials/statistics. Local assets/no analytics scripts. Legal pages retain visible lawyer-review TODO.
19. Super-admin only plans/subscription changes/payment verification/void/export/users; ordinary admin can manage businesses/record pending payments. Sole-super-admin self-verification explicit, warned/audited. DB triggers protect financial/audit history and slug immutability; CSV formula protection.
20. Aggregate usage/audit retention 24 months, login attempts 30 days, expired sessions/key cleanup, financial history retained pending legal policy; omit optional raw usage_events. Daily host CLI cleanup with privileged age-limited audit retention deletion.
21. Safe request ID/status/duration logs, redacted input errors, no customer bodies/drafts/secrets; no third-party telemetry.
22. Host Caddy TLS, same origin/loopback HTTP, fixed private Docker subnet/exact trusted peers, no public production DB port, Uvicorn proxy headers disabled. Verify actual host forwarding chain on staging.
23. CSP forbids inline scripts; validated accent style attributes allowed; original-URI noindex survives SPA fallback. No user HTML injection.
24. Lockfile dependencies, pinned runtime image digests and uv .9.30, pinned Gitleaks image; full history/staged local scans and supplied CI. No remote CI green claim.
25. Daily private DB/logo backups with >=14-day retention, separate protected secrets and founder-selected encrypted off-host copy. Local scratch restore/image rollback actually run; no routine migration downgrade, use expand/contract.
26. Docker healthchecks/public health/readiness supplied; external uptime service/recipient, VPS vendor/region/domain/contact remain real operator configuration and explicit exceptions.
27. Combining marks preserved in Unicode word tokens; whitespace heuristic is not suitable for every unspaced script. Intended launch languages need manual validation. Schema/variety checks never prove factual fidelity.
28. Tests have separate guarded database names, synthetic fixtures only there, deterministic test-only TOTP clock; real app uses actual time. V2 owner access deferred to a single membership permission boundary and required negative cross-owner tests documented in architecture.

## Not done / practical limits

No remote VPS/staging credentials, hostname, mailbox, monitoring account/recipient or Git remote were supplied. Therefore no permanent remote deployment, production certificate issuance, live alert, remote CI pass or branch push was performed. Production settings intentionally fail without real secure configuration. No actual admin account was invented; the founder subsequently bootstrapped their real account and created their business. Real plans/subscriptions and activation remain their explicit administrative choices. Temporary phone access is described in the post-build update above.

No real customer notes/drafts were stored. This also means lost successful responses cannot replay drafts. Process limits reset on restart and cannot span multiple workers; NAT users may share a limit. Global call reservations are intentionally conservative. Local fake load is a sanity check only. Initial live provider acceptance had five failures; no promise of 100% availability/quality is made from a later 20/20 run. Intended non-English/unspaced languages still need acceptance. Old replaced logos are not automatically garbage-collected. Financial retention requires legal policy.

Excluded by design: owner dashboards/accounts, gateway/renewals/invoices, forms/fake signup, auto-posting, review gating/incentives, saved reviews/names/notes/drafts, dark mode, QR logo overlays. Legal scaffolds are not approved legal advice. Automated checks cannot complete physical print/phone testing or inspect Groq organization privacy/spend settings.

## Founder manual checklist and section 17 gate

Every unchecked item has an owner and reason; these are exceptions to launch readiness, not waived obligations. Founder may designate an operator/lawyer but retains release signoff. All must be resolved **before launch**.

| SPEC section 17 item | Local evidence / exception and owner |
| --- | --- |
| All phases acceptance/CI green | Local gates pass for all phases. **Founder/operator:** push to the chosen GitHub remote, obtain remote CI green and execute remote staging acceptance; no remote supplied. |
| 2FA/default credentials | Enforced/tested, no default app users. **Founder:** bootstrap real admin, enroll authenticator, add second trusted admin and test recovery. |
| Production env/secrets | Local key ignored, scans clean. **Operator:** set real production env, independent secrets/separate staging key, restrict permissions and verify deployment scan. |
| HTTPS/HSTS/headers | Local headers/config checked; production validation/templates supplied. **Operator:** DNS/TLS/Caddy, real Secure cookie and actual trusted forwarding chain not exercised. |
| Physical QR 3cm/5cm | Decode/quiet-zone/size tests pass. **Founder:** print and scan both sizes with iOS camera and Android; record phone models/date. |
| Google allowlist recheck | Official guidance checked 2026-10-16, no backend fetch. **Founder:** recheck before launch and manually verify every actual review destination. |
| Provider ZDR/no-training | Live schema/model accepted. **Founder:** inspect/enable Groq organization controls, record dated confirmation and approved processing terms; no account settings access. |
| AI spend controls | In-app caps/rate/global breaker tested. **Founder:** enable provider spend limits/alerts, approve per-plan/app caps and separate low-spend staging key. |
| Lawyer-approved Privacy/Terms | Visible TODO/scaffolds present. **Founder + qualified lawyer:** identity, jurisdiction/DPDP/provider processing/financial retention review, then approve actual pages. |
| Backup restore | Local actual scratch restore passed. **Operator:** install/schedule daily backups/cleanup, verify encrypted off-host copy and representative private staging restore; host unavailable. |
| Monitoring/rollback staging | Local image rollback passed. **Operator:** enable external uptime/alerts/backup freshness, test outage+recovery notification and full staging rollback with representative data. |
| Expected-peak fake load | Local 20 requests/concurrency4 pass. **Founder/operator:** define expected peak, repeat on actual VPS and record latency/caps/resource usage. |
| Real phone full flow/suspension | Built-browser workflows pass. **Founder:** actual iOS/Android generation/edit/copy/Google sign-in/low ratings/suspension under mobile network, including clipboard denied. |
| Limitations documented | Done: this report and docs/RUNBOOK.md. **Founder:** acknowledge single-worker/restart limits, privacy/no replay, legal/provider/language/manual billing boundaries. |

Additional manual acceptance: on separate staging with its own low-spend key, review **20 varied live sets by a human** for factual fidelity, neutral/negative rating treatment, language quality and clear differences. Record only safe outcomes; do not retain real customer drafts. The 20/20 local metrics run does not replace this Phase 4 acceptance requirement.

Start with docs/RUNBOOK.md for commands; docs/SECURITY.md contains the OWASP walkthrough. Phase 7 learning: local code verification, live model access and remote launch readiness are separate claims. This report names the evidence and limits of each.
