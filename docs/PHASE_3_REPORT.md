# Phase 3

Built: immutable-slug QR PNG/SVG generation with Q correction, integer modules, four-module border and at least 1024px PNG; protected preview/download; real public lookup with uniform 404/known-unavailable 410; safe public field selection, logos and mobile page shell; UTC subscription validity/grace; atomic visit counters and bounded in-process resolution throttling. Added the prerequisite plans/subscriptions/usage schema rather than bypass availability until Phase 5.

Verification evidence: `reports/phase-3.txt` captures lint, mypy/TypeScript, PostgreSQL migration round trips, backend/frontend tests/builds, the JS budget and Playwright. QR tests decode the exact application URL with OpenCV and compare the encoded payload after other business fields change. Tests cover subscription boundaries, no destination/internal fields when unavailable, bot/admin visit exclusion, and concurrent aggregate increments. Browser flow downloads a real PNG and checks the suspended-business page.

Decisions: use no-store for dynamic resolution; all `/r/*` HTML gets noindex at nginx even after SPA fallback. Dynamic validated accent colours use style attributes, allowed separately by CSP; scripts remain same-origin with no inline-script allowance. Subscription/payment administration follows in Phase 5; test fixtures exercise availability only in isolated databases.

Not verified: physical 3 cm/5 cm printing and real iOS/Android scanning (founder-owned launch checklist), production domain/DNS/TLS and VPS deployment. No fake businesses or analytics seeded in the application database.

Understand: QR payload is the permanent app URL; the server computes current availability each time, so a printed code follows later settings without changing its payload.
