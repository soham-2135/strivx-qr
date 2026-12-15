# CI and controlled VPS deployment

Phase 9, 2026-10-17. Keep one existing GitHub Actions workflow. It runs on pull requests, pushes to `main` and manual dispatch. No remote is configured in this checkout: `main` is the documented primary-branch choice for the future repository. Adjust that trigger if the actual default branch differs.

The workflow has read-only contents permission, no persisted checkout credential, a bounded timeout and cancellable CI concurrency. It uses isolated PostgreSQL, FakeProvider, mocked external checks and temporary logo storage. It runs locked dependency installation, backend/script lint and format, mypy, migration up/down/up/metadata comparison, pytest, Python package builds, frontend lint/types/Vitest/production bundle budget, Playwright, dependency audits, Docker application builds and pinned Gitleaks. Normal CI needs no production key, bucket, hostname, VPS or SSH secret. It does not use `pull_request_target` or deploy untrusted PR code.

Official release/tag commits fetched through GitHub's API on 2026-10-17 and action definitions verified (Node 24 action runtimes):

| Action | Release | Immutable commit |
| --- | --- | --- |
| actions/checkout | v7.0.1 | 3d3c42e5aac5ba805825da76410c181273ba90b1 |
| actions/setup-node | v7.1.0 | 949feb2413d6458794dcd2491c4babbbce0c15c1 |
| astral-sh/setup-uv | v10.3.0 | 1c37ad07a6a961277cf70c0d37d6f313000f5884 |

Sources and fetched metadata: `reports/batch-2-ci-sources.json`; each record links its official release page. App runtimes stay Python 3.12, Node 22, uv 0.9.30, with locked dependencies and the existing pinned PostgreSQL image. Use current GitHub-hosted Ubuntu runners; older self-hosted runner compatibility is unverified.

Local workflow syntax/type validation actually ran with official actionlint v1.7.12. Its downloaded ZIP matched official SHA-256 `6e7241b51e6817ea6a047693d8e6fed13b31819c9a0dd6c5a726e1592d22f6e9`. The executable remains ignored under reports/raw/tools. `actionlint -color .github/workflows/ci.yml` returned exit 0, no findings (`reports/batch-2-actionlint.json`). A backend regression test checks CI isolation, permissions and immutable action pins. This is not a claim that GitHub has run the workflow.

## Production release

Docker on one VPS remains the target. Automatic SSH deployment is deliberately not added without an actual repository/VPS and its trust settings. Follow the existing runbook's controlled deployment: protect the server env file, build/tag immutable images, take a current PostgreSQL and logo backup, drain old workers, migrate once, start matching backend/frontend images, verify readiness/HTTPS/proxy/cookies/quotas, then enable customer traffic. Never migrate or deploy from an untrusted PR. No Vercel pipeline or duplicate publishing service is introduced.

Production requires explicit OpenAI provider/model/key and daily success/fairness settings as well as DB/session/TOTP/domain/origin/contact configuration. `.env.production.example` is an intentionally incomplete configuration checklist, not a working credential file. Keep development and production keys separate; Turnstile/reputation remain off until configured and accepted on the real hostname.

Do not roll back to pre-batch-2 quota-unaware application images after new accounting is enabled. Keep a previously tested quota-aware image pair compatible with the current additive schema; switch both image references, restart without migration downgrade, verify and monitor. Restore a backup into a new DB only when database recovery is actually necessary. Rollback must not reset monthly, global or referral accounting.

Docker log rotation now bounds each base service to three 10 MB JSON files. nginx access logs are disabled; FastAPI emits content-free status/latency/request IDs and AI/security metadata. Configure an external collector/alerts if needed, without enabling body/SDK debug logs. Off-host backup, real-host TLS, protected branch settings and successful remote CI remain operator acceptance work.

Phase 11 local evidence: additive application upgrade reached batch2_referrals with all original core row hashes preserved, followed by a fresh scratch restore matching all row hashes/counts/triggers/head. Both final images built and started locally, with HTTP/header/auth/actual-business QR checks passing. This does not replace remote acceptance. scripts/rollback_drill.py now checks the schema and refuses the historical V1 image pair on batch-2 databases. No compatible current-image rollback was executed. Gitleaks excludes only one exact historical documentation fingerprint for the literal count/expiry, documented in .gitleaksignore and tested; history scan then passed. See REPORT.md and reports/batch-2-* for commands and failure evidence.
