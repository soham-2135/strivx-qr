# Phase 1

Built: React/Vite/strict TypeScript/Tailwind/Query foundations; Python 3.12 FastAPI settings, DB sessions, base models, request IDs/error envelopes, health/readiness; generated Alembic migration; Docker stack; CI and phase verifier. Secret configuration generated locally, ignored by Git. No demo data.

Decisions: in-process public limits require one worker (startup enforced); DB login sessions/lockout; completed draft responses will not be cached. All approved topology/retention choices are in DECISIONS.md.

Verification: `reports/phase-1.txt` contains actual lint, format, mypy, PostgreSQL migration round trip/metadata comparison, pytest, backend distribution build, frontend lint/typecheck/Vitest/production build and JS budget output. Patched Vitest 5/Vite 7 after initial install advisories; npm reported zero vulnerabilities on the resolved set. Initial path/config/cache/network and package-peer failures were corrected, not hidden by test skips. Docker build/start verified separately in the terminal.

Limitations: local startup is not a VPS deployment or remote CI pass. Brand is provisional, domain/contact/provider settings remain operator configuration. Later phases add authentication, QR, AI, subscriptions/payment UI and marketing. The first foundations tests assert health, database readiness and rejection of unsafe production settings.

Understand: configuration fails early, migrations are explicit, and live database readiness is distinct from process liveness.

Docker evidence: PostgreSQL and backend healthy, frontend running, HTTP GET http://127.0.0.1:18080 returned 200. Windows blocked port 8080; compose uses configurable HTTP_PORT default 18080.
