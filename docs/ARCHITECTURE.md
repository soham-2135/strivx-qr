# Phase 0 architecture proposal

Implementation status: Phase 0 approved and Phases 1–7 authorized in one run. Foundations and Phase 2 auth/business management are now implemented; see per-phase reports for verification. The detailed proposal below is historical where superseded by DECISIONS.md: launch is Docker on one VPS, public throttles are in-process with one worker, and no completed draft replay is retained. Auth entry points use `/api/v1/auth/*`, while every `/api/v1/admin/*` route requires full 2FA.
Updated: 2026-10-16. Scope: SPEC.md, including the requested Groq development adapter.

## System and boundaries

Phase 6 implementation: marketing/admin/customer are separate lazy routes; published pricing/config/sectors are safe public APIs. SEO utility routes are proxied by nginx. The bundle gate includes the customer lazy chunk and its shared dependencies, excluding admin-only code. All styling/assets are local; there are no tracking scripts or third-party fonts.

Phase 5 implementation: `billing_routes.py` and `billing_schemas.py` enforce money/status/role rules; PostgreSQL triggers protect verified/void payment history. `dashboard_routes.py` reads aggregate counters. `cleanup.py` owns retention/recovery. Session validation releases its short auth-row lock before business/account/payment transactions, avoiding cross-account lock cycles. Business+audit and billing+audit writes remain atomic.

Phase 4 implementation: `providers/ai/` isolates the SDK; `draft_service.py` owns deadlines/quality retries, `draft_routes.py` owns availability/idempotency/accounting. GenerationKey stores only HMAC/state/date/expiry. The Groq wire schema uses basic object/array/string constraints; Pydantic additionally enforces exactly three and length bounds. Completed response text is never cached. Global daily call reservation is conservative and persistent; in-process HTTP throttles are restart-sensitive.

Phase 3 implementation: Plan/Subscription/UsageDaily arrived as minimal public-routing prerequisites. `availability.py` is the shared boundary, `usage.py` performs PostgreSQL atomic upserts, and `qr.py` encodes only the immutable app route. Public HTTP throttles are bounded process memory; historical DB-bucket proposals below are superseded by the approved topology.

One React/Vite/strict-TypeScript application, one Python 3.12/FastAPI service, and PostgreSQL 16. Use SQLAlchemy 2, psycopg, Pydantic 2/settings and explicit Alembic migrations. Retain the tooling listed in SPEC.md; introduce no Redis, queue or background service.

Serve the frontend and API at one HTTPS origin. Public endpoints use `/api/v1/public/*`; authenticated endpoints use `/api/v1/admin/*`. This resolves the spec's shorthand `/api/public/*` against its explicit versioning requirement. `/r/{slug}` is a frontend route. `/healthz` and `/readyz` remain unversioned. Disable production API docs. Never provide an arbitrary redirect parameter.

Routes validate input and delegate to services. Services enforce permissions, availability and transaction boundaries. Vendor SDKs are confined to adapters. Return the documented error envelope with a request ID, never provider messages, request bodies or stack traces. Logs contain safe event fields; validation errors must not echo customer input.

Marketing, customer and admin screens share tokens. Admin routes load separately so admin dependencies do not inflate the customer bundle. Use a small in-repo component set with Tailwind, semantic native controls and explicit focus states; avoid adding a component package in Phase 1. TanStack Query handles server state, React Router handles navigation. Drafts stay in component memory, never localStorage, sessionStorage or query persistence. Proposed customer initial-JS budget: 150 KiB gzip, enforced in CI and reviewed against the mobile performance target.

## Proposed repository layout

```text
SPEC.md
backend/
  app/
    main.py
    api/deps.py
    api/routes/admin/
    api/routes/public/
    core/                 # settings, security, errors, request IDs, limits
    models/
    schemas/
    services/             # businesses, auth, QR, drafts, payments, usage, audit
    providers/ai/
      base.py             # vendor-neutral protocol and errors
      factory.py          # settings -> adapter, startup validation
      fake.py
      groq.py
      anthropic.py
    cli.py
  alembic/
  tests/                  # unit + separate-Postgres integration tests
  pyproject.toml
  Dockerfile
frontend/
  src/
    app/
    features/marketing/
    features/customer/
    features/admin/
    components/
    styles/               # shared tokens
  tests/
  e2e/
  package.json
docs/
  ARCHITECTURE.md
  DECISIONS.md
  RUNBOOK.md
  LEARN.md
  PHASE_0_REPORT.md
docker-compose.yml
.env.example
.github/workflows/
.pre-commit-config.yaml
```

This is a proposed layout, not a claim these application files have been created. Add files, dependencies and tables only in their owning phase.

## Data model

All internal entity IDs are UUIDs. Public payloads omit internal IDs. All instants use UTC `timestamptz`; aggregate dates and cap months use UTC boundaries. Amounts use integer minor units. JSON audit fields contain allowlisted administration fields only, never passwords, tokens, TOTP secrets or customer text.

```mermaid
erDiagram
    users ||--o{ user_sessions : has
    users ||--o{ login_attempts : optionally_matches
    users ||--o{ business_memberships : has
    businesses ||--o{ business_memberships : has
    categories ||--o{ category_default_topics : defines
    categories ||--o{ businesses : classifies
    businesses ||--o{ business_topics : configures
    businesses ||--o{ subscriptions : subscribes
    plans ||--o{ subscriptions : defines
    businesses ||--o{ payments : receives
    plans o|--o{ payments : optionally_references
    users ||--o{ payments : records
    users o|--o{ payments : verifies
    businesses ||--o{ usage_daily : aggregates
    businesses ||--o{ idempotency_keys : scopes
    users o|--o{ audit_logs : acts

    users {
        uuid id PK
        string email UK
        string password_hash
        string role
        boolean active
        string encrypted_totp_secret
        timestamptz totp_enrolled_at
    }
    user_sessions {
        uuid id PK
        uuid user_id FK
        string token_hash UK
        string csrf_hash
        timestamptz last_seen_at
        timestamptz absolute_expires_at
        timestamptz revoked_at
    }
    login_attempts {
        uuid id PK
        uuid user_id FK
        string email_hmac
        string ip_hmac
        boolean succeeded
        timestamptz created_at
    }
    categories {
        uuid id PK
        string key UK
        string label
    }
    category_default_topics {
        uuid id PK
        uuid category_id FK
        string label
        int position
    }
    businesses {
        uuid id PK
        string public_slug UK
        uuid category_id FK
        string name
        string google_review_url
        boolean google_url_verified
        string status
        string logo_key
        string accent_colour
        string language
        timestamptz archived_at
    }
    business_topics {
        uuid id PK
        uuid business_id FK
        string label
        int position
    }
    business_memberships {
        uuid user_id PK,FK
        uuid business_id PK,FK
        string role
    }
    plans {
        uuid id PK
        string name
        bigint price_minor
        string currency
        string billing_period
        int monthly_draft_cap
        boolean published
    }
    subscriptions {
        uuid id PK
        uuid business_id FK
        uuid plan_id FK
        string status
        timestamptz valid_from
        timestamptz valid_until
        int grace_days
    }
    payments {
        uuid id PK
        uuid business_id FK
        uuid plan_id FK
        bigint amount_minor
        string currency
        timestamptz paid_at
        string method
        string external_reference
        string notes
        string status
        uuid recorded_by FK
        uuid verified_by FK
        timestamptz verified_at
        string void_reason
    }
    usage_daily {
        uuid business_id PK,FK
        date date PK
        bigint visits
        bigint generation_attempts
        bigint generation_successes
        bigint generation_failures
    }
    idempotency_keys {
        uuid business_id PK,FK
        uuid key PK
        string request_hmac
        string state
        string terminal_error_code
        timestamptz expires_at
    }
    rate_limit_buckets {
        string scope_key PK
        timestamptz window_start PK
        bigint count
        timestamptz expires_at
    }
    audit_logs {
        uuid id PK
        uuid actor_id FK
        string action
        string entity_type
        uuid entity_id
        json before_after
        string ip
        string user_agent
        timestamptz created_at
    }
```

The diagram shows principal fields; migrations also include creation/update timestamps as appropriate. `rate_limit_buckets` is proposed supporting storage for the spec's DB-backed limit option, not an extra service. `usage_events` is optional and omitted initially. Audit entity IDs are polymorphic identifiers, not cross-table foreign keys. Audit IP/user-agent retention is administration/security data, distinct from analytics, which store neither.

Enforce FK/check/NOT NULL constraints, allowed statuses, nonnegative amounts/caps/counters/grace, `valid_until > valid_from`, case-normalized unique emails, unique topic positions per parent, and at most one current subscription per business. Lock the business row for topic replacement (maximum 12) and subscription changes. Business creation copies ordered category defaults transactionally with its audit record. A sixth category must work through inserted data without source changes, covered by a test.

Generate a 10-character immutable public slug with `secrets`, from an alphabet excluding `0/o/1/l/i`; unique constraint plus bounded collision retry. Client create schemas forbid supplied IDs/slugs. Protect slug changes at the persistence boundary as well as the API. Index business status/category/created_at, subscription business/validity, payment business/date, session token hashes, login HMAC/time, and audit entity/time. `usage_daily(business_id,date)` supports both dashboard and cap queries. Add other indexes only for actual queries.

Payment verification is a separately authorized transaction that locks the record, checks self-verification/sole-super-admin status, updates verification fields and appends audit. A verified record's financial fields cannot be edited; void only through the explicit reasoned transition and audit. Subscription validity changes are explicit administrative actions, never implied by recording a payment. Archive businesses; do not hard-delete them.

V2 adds owner membership data and a central `require_business_access(user, business_id, permission)` dependency. Every repository/service query must still bind business scope; membership is not a frontend filter. Required future negative-test sketch: owner A with membership in A requests business B's detail, topics, usage, QR and payments; every route denies, and mutation leaves B plus its audit state unchanged. Owner-facing routes remain absent in V1.

## Authentication proposal

Use opaque, cryptographically random server-side sessions. Cookies hold the token; Postgres holds its hash. This gives immediate logout/deactivation/2FA-reset revocation and avoids JWT rotation complexity. Proposed idle timeout is 30 minutes, absolute lifetime 12 hours, configurable. Rotate on authentication/privilege changes. Production cookie: `__Host-admin_session`, HttpOnly, Secure, SameSite=Lax, Path=/, no Domain. An explicitly development-only localhost cookie can be non-Secure.

Use session-bound CSRF tokens with constant-time verification plus Origin checking on authenticated mutations, including logout. Login also checks trusted Origin. Use argon2id, minimum 12-character passwords and a common-password denylist. Login throttling/lockout uses persistent attempts keyed by HMAC(email) and HMAC(IP), handles nonexistent accounts uniformly and bounds concurrent failures. Do not expose account existence.

Implement TOTP in Phase 2. Password verification creates only a short-lived restricted challenge; it cannot authorize administration. An unenrolled administrator can only enroll, prove a code and receive the full session. Encrypt TOTP secrets with a separate environment key. Reject reused TOTP time steps. Super-admin resets revoke sessions and force reenrollment, with audit. No public registration or default credentials. The CLI bootstraps the first account without displaying its password.

Every admin route has server-side authentication and an explicit permission dependency. Admins manage businesses/QR and record payments; only super-admins manage users/plans, verify/void payments and export payment CSVs. Tests enumerate `/api/v1/admin/*`; login and restricted 2FA challenge/enrollment entry points are explicit exceptions to full-session authentication, and must never grant protected access without completed authentication.

## Provider interface and Groq adapter proposal

The following is a contract sketch only, not implementation:

```python
class DraftProvider(Protocol):
    async def generate(self, request: DraftRequest, *, timeout: float) -> RawDrafts: ...
```

`DraftRequest` carries business name/category, rating, validated topic labels, notes, effective language, assigned style briefs, opening exclusions and prompt version. Do not send the optional name by default. `RawDrafts` contains raw response JSON text and safe token-usage metadata; no SDK types escape. Common errors: timeout, rate-limited (optional retry-after), transient failure, configuration failure and invalid output. Vendor exception bodies are never logged or returned.

The factory selects `FakeProvider`, `GroqProvider` or `AnthropicProvider` from settings. Routes and the drafting service import only the protocol. Fake mode is explicit, deterministic, needs no key, and is forbidden in production. Missing keys/unsupported settings fail startup; never silently fall back to fake output or another vendor.

Development selection, requested by the founder:

```dotenv
AI_PROVIDER=groq
AI_MODEL=openai/gpt-oss-20b
GROQ_API_KEY=<set privately in local environment>
AI_MAX_ATTEMPTS=3
AI_ATTEMPT_TIMEOUT_SECONDS=12
AI_TOTAL_TIMEOUT_SECONDS=30
AI_TEMPERATURE=0.9
SIMILARITY_MAX=0.35
```

These are proposed settings, not an installed `.env` or an executable setup. Despite the model ID prefix, requests go to Groq with a Groq key; no OpenAI key is involved. Anthropic remains the original production proposal, with model and account/privacy settings unresolved.

`GroqProvider` uses the async Groq SDK and Chat Completions API. Request `response_format.type=json_schema`, `json_schema.name=review_drafts`, `strict=true`, with a root `drafts` array of `{style,text}` objects. Require all properties and forbid additional properties on each object. Carry the three requested style briefs in the prompt. Enforce exactly three drafts and length limits in Pydantic regardless of vendor schema support. Confirm the final schema's accepted keyword subset with mocked contract tests and a real staging smoke test. Do not silently downgrade to text/JSON-object mode if the schema is rejected. Groq lists this model for strict structured output: [Groq structured outputs](https://console.groq.com/docs/structured-outputs), checked 2026-10-16.

Nonstreaming only, no tools, browsing or function execution. Set SDK internal retries to zero: the service alone owns the three-attempt budget and 30-second deadline. Each call receives the smaller of 12 seconds and remaining time; backoff/retry-after also fit the deadline. Use a bounded completion-token budget (including any reasoning tokens) and reject truncated/missing/refused content. Tune token budget and temperature during the 20-request acceptance exercise; neither speed nor quality is verified by documentation alone.

The service versions the system prompt, passes user fields as serialized/delimited untrusted data and redraws style assignments per attempt. It strips controls, validates exactly three nonempty bounded texts, rejects contacts/URLs/AI meta text, and enforces Jaccard 3-gram, opening and length-spread rules from SPEC.md. Deterministic checks cannot guarantee factual truth; prompts, adversarial fixtures and human staging review remain necessary. Invalid sets never reach customers. Transient errors receive bounded backoff; invalid sets can get a fresh style attempt; auth/configuration errors fail without retry. Final failure has a stable 502/503 code. No cross-request draft reuse.

## Limits, concurrency and ephemeral idempotency

Proposed launch topology: one application instance with one worker, primarily because replayable draft responses must stay in process memory. Persist login throttles, public rate buckets, cap reservations and content-free idempotency states in Postgres. Limit key identifiers use rotating HMAC(IP), not raw IP; analytics retain no IP-derived identifier. Trust forwarding headers only from explicitly configured proxies. Proposed generation bucket: 5 submissions per IP/business per 10 minutes, plus configurable per-slug and resolution limits. Return 429 and a bounded Retry-After.

For a new submission, transactionally lock/check availability and subscription, claim `(business_id,key)`, check HMAC of the normalized request, lock a global daily limiter row then the business row in a fixed order, check UTC month count and reserve the global provider-call budget. Insert one attempt via atomic upsert and commit before calling AI. Never hold a DB transaction across provider I/O. Count the plan cap as logical submissions, including failed submitted generations; provider retries do not consume additional plan units. Reserve capacity for at most three outbound calls so the global daily volume ceiling cannot be exceeded by retry fan-out. This is a volume circuit breaker, not an exact spend calculator; also configure the provider's monetary limit.

After generation, recheck availability before returning a Google destination/drafts, and transactionally finalize the attempt state plus one success/failure increment. An idempotency state transition guards every final counter increment. Requests blocked before generation are not attempts. Recovery reconciles stale pending attempts as failed using content-free state; it never calls the provider a second time automatically. Test concurrent limit claims and month/day rollover.

Same key plus different input returns 409. Same key in flight joins the existing bounded in-memory task, with bounded waiter count. A completed same-key request replays only its own result from a bounded 120-second memory store, after rechecking availability; never across keys or businesses. Duplicate requests do not add counts or consume provider calls. Delete request text after processing; only keyed HMAC and state persist. Completed response TTL expiry, eviction or process restart yields an explicit replay-expired response, never another provider call for that consumed key. Keep metadata at least 24 hours; automatic client retries are restricted to the 120-second window. Regenerate creates a new key and consumes limits.

**Confirmation required:** SPEC.md permits a short in-memory idempotency window but also says drafts exist only for the duration of a request. Replaying a completed success needs a narrowly defined exception: draft responses in RAM for at most 120 seconds, never disk/DB/logs. If rejected, destroy drafts at completion and make completed duplicates return a stable already-completed response without drafts. This decision must be reflected consistently in privacy copy. Do not implement response retention before it is approved. Multiple workers/instances require revisiting this design; database-stored draft responses are not proposed.

## Availability, QR and phased dependencies

One service computes availability on every resolution/generation: business active, unarchived, URL verified, subscription active/trialing, and `valid_from <= now < valid_until + grace`. Exact end is unavailable; proposed grace applies only to active/trialing subscriptions. Expired/cancelled/past_due are unavailable. No background task is needed for correctness. Cache headers use no-store for generation and short or no caching for resolution so suspension takes effect promptly.

Unknown slugs get uniform 404. Known unavailable businesses return 410 with safe branding and no Google URL/internal data. Visits count only successful available nonbot resolutions, never unique people. `/r/*` gets `X-Robots-Tag: noindex` on the actual HTML response, not just the API; host routing must implement this too.

Admin QR generation uses only `PUBLIC_BASE_URL/r/{immutable_slug}`, qrcode/Pillow, Q correction, >=4-module quiet zone, integer module scaling to >=1024 pixels, black on white, PNG plus SVG. No overlays. Decode tests verify payload, image size and invariance after business updates. Validate Google destination URLs using a real parser and exact configured hosts; do not fetch them server-side. Recheck Google's official guidance in Phase 2 before approving the allowlist.

The spec puts subscription-aware availability in Phase 3/4 but creates subscriptions in Phase 5. Proposed minimal prerequisite move: add plans/subscription tables and effective-availability logic in Phase 3, with explicit CLI setup for test/manual subscription assignment. Keep payment management, plan administration and analytics UI in Phase 5. Phase 4 then enforces real caps and availability from day one. Phase 0 approval must explicitly include this ordering adjustment; do not activate public drafts using a temporary always-available bypass.

## Deployment proposal and verification plan

Actual DEPLOY_TARGET is undecided. Recommend a single host/container service with same-origin static frontend routing/TLS, one non-root backend worker, PostgreSQL 16 and a private persistent logo volume. Use host-provided proxy/TLS rather than adding an application service. Production Postgres may be managed if the chosen host supports it. An ephemeral-only host would require approved object storage instead of the logo volume.

Local compose supplies Postgres/backend/frontend. Production builds static assets and the backend image separately; migrations run once as an explicit deploy step. Separate staging DB, credentials and AI key. Daily backups retained >=14 days, with a real scratch restore and staging rollback drill before launch. Cleanup uses the host scheduler, not a queue. Configure DB pool and statement/connect timeouts, HTTP deadlines, graceful draining and trusted proxies. Starting capacity proposal: backend 1 CPU/1 GiB, DB separately sized; measure load before launch.

Phase 1 CI introduces ruff, mypy, pytest against Postgres, ESLint, Prettier, Vitest, build, dependency/secret scans and bundle budget. Later phases add meaningful feature tests, Playwright's three critical paths and mocked-AI load checks. No automated test calls a real provider. Pin dependencies with lockfiles when introduced. Migration up/down, phone QR scans, real staging AI quality, performance measurements, restore and deployment are unverified gates, not claimed successes.
