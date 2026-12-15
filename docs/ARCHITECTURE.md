# Implemented architecture

Batch 2 referral foundation: `referral_policy`, `referral_codes`, `referrals`, `referral_credits`; all APIs require SuperAdmin plus existing mutation guards. Lock businesses in UUID order, then payment, then referral for qualification; payment void locks payment before referral too. Unique payment and normalized receipt HMAC claims, advisory receipt lock and immutable signed ledger prevent duplicate awards. Human identity/receipt checks and external credit application remain manual. No review metrics participate in eligibility. See REFERRALS.md and REPORT.md for exact rollout/accounting limits.



Batch-2 audit, 2026-10-17: the architecture described here is the V1 baseline, not a claim that planned batch-2 features exist. The current provider factory supports Groq/Fake only; the global budget counts reserved provider calls, and database sessions belong to administrators. OpenAI, success-based daily quotas/fairness, Turnstile, anonymous-session risk controls, sector authoring and referrals await the audit approval. See [Phase 1 audit](BATCH_2_PHASE_1_AUDIT.md). No application/schema changes were made during the audit.



One React 19/Vite/strict TypeScript frontend, one Python 3.12 FastAPI service, PostgreSQL 16 and a private logo volume. The Docker deployment has exactly one backend worker. Public limits are in-process; sessions, lockout, budgets, idempotency metadata, audits and aggregate counts are persistent.



```mermaid

flowchart LR

  Phone[Customer or admin browser] --> TLS[Host Caddy HTTPS]

  TLS --> Web[nginx static React app]

  Web --> API[FastAPI one worker]

  API --> DB[(PostgreSQL)]

  API --> Logo[(Private logo volume)]

  API --> Adapter[DraftProvider interface]

  Adapter --> Groq[Groq strict JSON output]

  Adapter --> Fake[FakeProvider in tests]

```



Marketing, customer and admin routes load separately. TanStack Query handles administrative server state. Drafts live in customer component memory only, never storage/query persistence. API paths are `/api/v1/public/*`, `/api/v1/auth/*`, `/api/v1/admin/*`; `/healthz`, `/readyz`, robots and sitemap are unversioned. nginx handles SPA fallback and preserves noindex for `/r/*`.



`security.py` checks opaque DB sessions, CSRF, roles and mandatory TOTP before any administrative handler. Restricted password challenges do not authorize admin actions. Changes write their audit in the same transaction; PostgreSQL triggers also enforce immutable slugs, append-only audits and payment history. SQLAlchemy parameterizes app queries. The backend never visits an administrator-supplied Google URL.



`availability.py` decides business/subscription validity at request time. `qr.py` encodes only immutable app URLs. `public_routes.py` returns an explicit public field allowlist. Unavailable responses omit Google destinations. `usage.py` atomically increments daily aggregate counters, excluding obvious bots/admin visits; analytics hold no IP or review text.



`draft_routes.py` validates input, acquires per-business DB locks, checks caps and reserves content-free HMAC/idempotency state, then commits before network I/O. Blocking DB operations run in the threadpool so they cannot deadlock the AI event loop. `draft_service.py` implements the vendor-neutral retry/deadline policy. `providers/ai/groq.py` alone knows the SDK. `draft_validation.py` checks every set. Completion rechecks subscription/business availability and pending state before counting success and returning drafts. No completed-response replay is stored.



`billing_routes.py` enforces explicit manual verification, strict integer money, roles, CSV safety and immutable corrections. `dashboard_routes.py` reads actual aggregates. `cleanup.py` reconciles stale pending attempts and applies retention through a host-scheduled CLI.



```mermaid

erDiagram

  CATEGORIES ||--o{ CATEGORY_DEFAULT_TOPICS : defaults

  CATEGORIES ||--o{ BUSINESSES : sector

  BUSINESSES ||--o{ BUSINESS_TOPICS : topics

  USERS ||--o{ USER_SESSIONS : sessions

  USERS ||--o{ BUSINESS_MEMBERSHIPS : future_access

  BUSINESSES ||--o{ BUSINESS_MEMBERSHIPS : members

  USERS ||--o{ AUDIT_LOGS : actor

  BUSINESSES ||--o| SUBSCRIPTIONS : validity

  PLANS ||--o{ SUBSCRIPTIONS : limits

  BUSINESSES ||--o{ PAYMENTS : history

  PLANS |o--o{ PAYMENTS : optional_plan

  BUSINESSES ||--o{ USAGE_DAILY : counts

  BUSINESSES ||--o{ IDEMPOTENCY_KEYS : metadata

```



Global daily budget is a separate date-keyed table. Every business-scoped query filters business UUID. No owner API exists in V1. V2 should introduce a single membership permission dependency at the API boundary, then constrain all owner queries to the authorized business. Required V2 negative test sketch: create owners A/B and businesses A/B, authenticate A, request/update/export B by known UUID, expect 403/404 and no data/count changes; run across every owner route. This is a design sketch, not a claimed V1 owner isolation test.



Migration changes are explicit deploy steps; never automatic on worker startup. Tests enforce separate database names and only FakeProvider. Live Groq acceptance is an explicit standalone, synthetic-input script outside automated tests. See REPORT.md for measured evidence and outstanding deployment gates.



Batch 2 Phase 2: provider factory now supports OpenAI as well as Groq/Fake. OpenAI uses httpx REST; all draft output passes the same validation. Per-attempt safe JSON telemetry carries provider/model/latency/outcome and available tokens. The customer response schema is unchanged.



Batch 2 Phase 3 adds quotas.py, persistent global/business daily pending/success counters, nullable quota_date on idempotency metadata and a 60-second lifespan reconciliation timer. Business/global/key row locks and short transactions protect admission/completion; no DB transaction is held across provider I/O. Dashboard reports today’s platform quotas. Existing monthly attempts and business QR routing remain intact.


Batch 2 Phase 7: sector_routes.py and the internal Sectors screen extend existing categories/default topics. Common provider complete supports structured admin suggestions; approved settings persist, business topic copies stay editable, and drafts reuse saved guidance under fixed integrity rules. Separate admin suggestion counters and the global call guard bound costs.
