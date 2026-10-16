# SPEC: V1 of a Multi-Sector AI Review-Drafting SaaS (Fresh Build)

> Execution amendment, 2026-10-16: the founder approved Phase 0 and explicitly authorized Phases 1–7 in one run, with a Git commit and passing lint/type/test/build gate after every phase. Choose safe simple open decisions and record them; use FakeProvider in all automated tests; produce REPORT.md with actual evidence and owner-assigned manual exceptions. This later authorization supersedes the historical stop/approval instructions below. Docker on one VPS, Groq development, DB sessions, one-worker in-process limits, honeypot, local logos and INR are approved.

> Save this file in the repo root as `SPEC.md`. When prompting your coding AI, say: **"Read SPEC.md. Do Phase N only."** Do not paste the whole spec each time.
>
> Replace placeholders in `[BRACKETS]` before starting: `[BRAND]`, `[DOMAIN]`, `[DEPLOY_TARGET]`.

---

## 0. How to work with me (rules for the AI)

You are a senior full-stack engineer who explains concepts clearly to a non-expert founder.

This is a **fresh project**. There is no existing code to preserve.

Rules:
1. **Work one phase at a time.** Never start the next phase until I say "approved".
2. **Stop and ask** when a requirement is ambiguous or when a decision is not covered here. Do not guess silently.
3. **Stay in scope.** Do not add features, dependencies, or infrastructure that this spec does not call for. If you think something is needed, propose it and wait.
4. **Never claim something works unless you ran it.** Show the test or command output. Report failures honestly.
5. **No placeholders presented as finished work.** No fake data shown as real. No dead buttons. No swallowed errors. No hardcoded secrets.
6. **Keep these living docs updated in `/docs`:** `ARCHITECTURE.md` (how it fits together), `DECISIONS.md` (each major decision + why), `RUNBOOK.md` (how to run, deploy, back up, recover), `LEARN.md` (plain-English explanation of backend concepts introduced in each phase).
7. **After every phase, report:** files changed, key decisions, tests run and results, known issues, remaining work, and a short "what you should understand from this phase" explanation.

---

## 1. Product summary

A multi-tenant SaaS that helps **genuine customers** of local businesses turn their real experience into **editable Google review drafts** using AI. The customer scans a QR code, gives a rating and optional notes, receives three different drafts, edits one, and **posts it themselves on Google**.

### V1 experiences
1. Public marketing website.
2. Internal super-admin dashboard (our team only).
3. Customer QR review and AI drafting flow.

### Explicitly excluded from V1
- Business-owner accounts, registration, login, dashboards.
- Online payment gateway, automated subscriptions, renewals, invoices.
- Contact/enquiry forms and fake signup/checkout flows.
- Saving customer reviews, names, notes, or drafts.

Our team creates and manages businesses manually. **Design the data model so V2 can add owner accounts, self-service onboarding, subscriptions, and payments without rebuilding the core.**

---

## 2. Policy and integrity requirements (non-negotiable)

These exist because Google, consumer-protection law, and our own credibility depend on them.

1. **No review gating.** Every rating (1 to 5) gets the identical flow and the identical destination. Never route happy customers to Google and unhappy ones elsewhere. Never ask for the rating and then change what happens based on it.
2. **No incentives.** No rewards, discounts, or perks for reviews or for positive reviews. Marketing copy and UI must not suggest otherwise.
3. **Genuine customers only.** The customer page must state that drafts should reflect the customer's own real experience.
4. **No fabricated experiences.** Drafts may use only: the rating, selected topics, business name/sector, and the customer's own notes. They must not invent products, dishes, staff names, events, prices, facilities, visit dates, or comparisons.
5. **The customer publishes.** The app never auto-posts and never claims to. It must not claim that text will be reliably prefilled in Google's composer. Provide copy-to-clipboard plus a continue-to-Google link.
6. **AI disclosure.** The customer page must say the drafts are AI-generated suggestions that they should edit.
7. **Marketing claims** must not promise more reviews, higher ratings, or ranking improvements.

---

## 3. Technology stack

Keep it simple. One backend service, one frontend app, one database.

**Frontend:** React, Vite, TypeScript (strict), Tailwind CSS, React Router, TanStack Query, a small reusable component set (build or use shadcn/ui; justify choice in DECISIONS.md). Admin routes are code-split from the customer page.

**Backend:** Python 3.12, FastAPI, Pydantic v2 (+ pydantic-settings), SQLAlchemy 2.x, Alembic, PostgreSQL 16, `psycopg` driver.

**AI:** Provider-agnostic interface (see section 9). Development uses a Groq provider adapter with `AI_PROVIDER=groq` and `AI_MODEL=openai/gpt-oss-20b`, selected for strict JSON-schema output support. Anthropic remains the proposed production provider from the original spec; its model and final production choice need confirmation. Model name and provider chosen via env vars. This development-provider amendment was requested by the founder on 2026-10-16.

**QR:** `qrcode` (with Pillow) for generation; `opencv-python-headless` or `pyzbar` in tests for decoding.

**Tooling:** pytest, ruff, mypy (or pyright), ESLint, Prettier, Vitest + React Testing Library, Playwright for 2 or 3 critical end-to-end paths, Docker + docker-compose, GitHub Actions CI, pre-commit.

**Do not introduce:** Redis, Celery, Kubernetes, microservices, GraphQL, or a message queue in V1. If you believe one is required, propose it with reasons.

---

## 4. Sectors and topics

Five sectors from day one, implemented as **data, not code branches**:

1. Cafes and restaurants
2. Salons and barbershops
3. Retail stores and local shops
4. Gyms and fitness studios
5. Hotels and hospitality

Tables: `categories` and `category_default_topics`, seeded by migration/seed script. Each business gets its own editable topic list, copied from category defaults at creation.

Default topics:
- Cafes/restaurants: food quality, taste, staff, ambience, cleanliness, service
- Salons/barbershops: styling, staff, service, hygiene, overall experience
- Retail: product quality, variety, staff assistance, pricing, shopping experience
- Gyms: equipment, trainers, cleanliness, facilities, atmosphere
- Hotels: staff, room comfort, cleanliness, facilities, guest experience

Rules: admin can add, remove, rename, and reorder topics per business (max 12 per business, each max 40 chars). Customers are never forced to select a topic.

Adding a sixth category later must require **only a data change**, not a code change. Prove this with a test.

---

## 5. Public marketing website

Polished, trustworthy SaaS landing page:
- Brand identity, navigation, responsive layout.
- Hero explaining the product in one clear sentence plus a primary CTA.
- How it works (3 steps), features, supported sectors.
- Pricing section **read from the `plans` table via a public API** (admin-editable, never hardcoded in components). If no plans are published, hide the section gracefully.
- FAQ covering: how drafts are generated, that customers publish themselves, that reviews are not incentivised or gated, data handling.
- Footer with Privacy Policy, Terms of Service, and a contact email (from config).
- "Get Started" CTA opens a section/page explaining **how manual onboarding works** and showing the contact email. No form, no fake signup.
- SEO basics: page titles, meta descriptions, Open Graph tags, `sitemap.xml`, `robots.txt`, semantic HTML, fast load.
- Privacy-friendly: no third-party tracking scripts in V1 (so no cookie banner is needed). If this changes, flag it.

**Legal pages:** scaffold Privacy Policy and Terms from reasonable templates, but mark each page with a visible internal TODO comment and list in RUNBOOK.md: *"REQUIRES REVIEW BY A QUALIFIED LAWYER BEFORE LAUNCH."* The privacy policy must accurately describe what the system actually does (AI processing by a third party, aggregate analytics, no storage of notes/drafts). Consider applicable law for the launch jurisdiction (for India: the DPDP Act, 2023) and flag open items; do not present boilerplate as legal advice.

---

## 6. Internal super-admin dashboard

Protected by real server-side authentication and authorization. Hiding frontend routes is not security.

### 6.1 Authentication and roles
- Email + password. Hash with **argon2id**. Enforce minimum password length (12) and block very common passwords.
- Session via **httpOnly, Secure, SameSite=Lax (or Strict) cookie**. Server-side session or short-lived signed token with rotation; justify choice in DECISIONS.md. Include **CSRF protection** for state-changing requests.
- Login throttling and temporary lockout after repeated failures (DB-backed so it survives restarts). Generic error messages that do not reveal whether an email exists.
- **TOTP two-factor authentication for all admin accounts** (required before launch; may be completed in Phase 2 or as a clearly tracked Phase 7 gate).
- Roles for V1: `super_admin` (everything) and `admin` (manage businesses and QR codes, record payments, but cannot verify payments, manage users, or change plans). Roles enforced by a backend dependency on every admin route.
- First super-admin created via a **CLI/seed command** reading credentials from env or a prompt. No default passwords. No public registration endpoint.
- Logout invalidates the session server-side. Session idle timeout and absolute lifetime configurable.
- Admin user management (create, deactivate, reset 2FA) for `super_admin` only.

### 6.2 Dashboard overview
Show real data only:
- Total businesses; active, suspended, and expired counts.
- Businesses by category.
- QR landing visits (labelled "visits", not unique people).
- AI generation attempts, successes, failures.
- Subscription and payment status summaries.
- Date range selector (7/30/90 days).

Never show invented analytics. If demo data is needed during UI development, it must be seeded only in dev, be visibly labelled "DEMO DATA", and be impossible to enable in production (guard by env check, covered by a test).

### 6.3 Business management
- List with server-side pagination, search (name, slug), filters (category, status, subscription status), sorting.
- Create, view (dedicated detail page with tabs: Overview, Settings, Topics, QR Code, Usage, Subscription & Payments, Audit), edit.
- Activate / suspend with a **confirmation dialog** and optional reason.
- Configure Google review URL (see 6.5).
- Configure topics (see section 4).
- Optional branding: logo and one accent colour (validated hex; ensure sufficient contrast with text, or auto-pick text colour).
- QR preview and PNG/SVG download (see section 7).
- Usage metrics per business.
- Soft-delete (archive) only; no hard delete through the UI. Archived businesses behave as unavailable.

### 6.4 Business creation fields
- Business name (1 to 100 chars, trimmed, sanitised on output).
- Category (from `categories`).
- Google review URL.
- Topics (prefilled from category defaults, editable).
- Optional logo and accent colour.
- Customer-facing language default (default `en`; drafts follow the language of the customer's notes if present).
- Initial status (default `inactive` until a Google URL is verified and a subscription is set; admin may activate immediately).

**IDs:** the database primary key is a UUID (internal, never exposed publicly). Each business also has a **public slug**: 8 to 10 random characters from an unambiguous lowercase alphabet (no `0/o/1/l/i`), generated on the backend with a cryptographically secure RNG, unique-constrained, and **immutable after creation**. Never accept an ID or slug from the client at creation. All admin routes authorise by the authenticated admin, never by a client-supplied ownership claim.

### 6.5 Google review URL validation
- Parse with a real URL parser. Require `https`. Reject `javascript:`, `data:`, `http:`, userinfo (`user:pass@`), IP-address hosts, and non-allowlisted hosts.
- **Host allowlist** (configurable list, verify against Google's current documentation when implementing and record the result in DECISIONS.md): `search.google.com`, `g.page`, `maps.app.goo.gl`, `www.google.com`, `google.com`, and `g.co`. Where possible also validate the path pattern (e.g. a write-review link with a `placeid` parameter, or a `g.page/.../review` link).
- Max length 2048.
- Provide an admin "Test link" button that opens the URL in a new tab (`rel="noopener noreferrer"`). Do not make server-side requests to admin-supplied URLs (avoids SSRF).
- URL changes are audit-logged (old and new value).

### 6.6 Manual subscription and payment management
V1 has no payment gateway. Records are made by humans after they verify payment elsewhere (bank/UPI/cash).

Tables: `plans`, `subscriptions`, `payments`.

- **Plans:** name, price (integer minor units), currency, billing period, monthly AI-draft cap, published flag. Editable by `super_admin`. Default currency from config.
- **Payment record:** business, plan (optional), amount (integer minor units, never float), currency (ISO 4217), payment date, method, external reference, notes, `status` (`pending_verification`, `verified`, `rejected`, `void`), `recorded_by`, `verified_by`, `verified_at`.
- **Verification is a separate, explicit action** by a `super_admin` (with confirmation), recorded in the audit log. A payment is never "successful" because it was created or a button was clicked. A recorder cannot verify their own entry unless they are the only `super_admin` (log a warning in that case).
- Verified payments are **immutable**. Corrections are made by voiding with a reason and recording a new entry.
- **Subscription:** business, plan, status (`trialing`, `active`, `past_due`, `expired`, `cancelled`), `valid_from`, `valid_until`, optional grace period days.
- **Effective availability is computed at request time** from business status + subscription validity (+ grace). No cron job is required for correctness. A business is available only if `status = active` and the subscription is within validity/grace. Cover with tests including boundary dates and timezones (store UTC).
- Admin sees payment history per business and can export payment history as CSV (super_admin only).
- Never collect or store card numbers, CVV, bank credentials, or UPI PINs. State this in the UI near the payment form.
- Optional (nice to have, flag before building): reminder list of subscriptions expiring in 7 days on the dashboard.

### 6.7 Audit log
Append-only `audit_logs`: actor, action, entity type and ID, before/after (JSON, with secrets and PII stripped), IP, user agent, timestamp. Written in the same transaction as the change. No update/delete endpoint exists. Log at least: login success/failure, 2FA changes, business create/update/status change, Google URL change, topic changes, QR regeneration/download, payment record/verify/void, subscription changes, plan changes, user management.

---

## 7. QR generation and business routing

Core feature. No decorative or placeholder QR graphics.

- Public URL: `https://[DOMAIN]/r/{slug}`. The QR encodes **this URL only**, never the Google URL and never an admin URL.
- Because the QR points to our URL, **printed codes keep working** when the Google URL or branding changes. Slug is immutable. Add a test asserting the QR payload for a business is unchanged after editing every other field.
- Generation: error correction **Q** (or H if the URL is long), module size and border producing a quiet zone of **at least 4 modules**, black on white (no inverted or low-contrast colours), PNG **at least 1024x1024 px**, plus an **SVG** download for print shops.
- **No logo overlay on the QR itself in V1** (it reduces scannability). Branding appears on the landing page, and optionally in a printable "poster" layout in V2.
- Endpoints return `Content-Type: image/png` with `Content-Disposition` filename like `[brand]-[slug]-qr.png`. Admin-only.
- Tests: QR decodes to the exact expected URL; different businesses yield different payloads; works at min size.
- **Manual acceptance (the founder does this, the AI cannot):** print at 3 cm and 5 cm and scan with at least 2 phones (iOS camera and Android) before launch.

### Public resolution (`GET /api/public/r/{slug}`)
1. Look up by slug. Unknown slug → generic 404 page (no enumeration hints).
2. Compute effective availability.
3. Available → return **only**: name, category label, logo URL, accent colour, topics, language, and the Google destination URL. Nothing internal (no IDs, no payment/subscription info, no admin fields).
4. Suspended / expired / archived → return a **branded unavailable** response with a neutral message and HTTP 200 or 410 (decide and document), and **no Google URL**, and drafts cannot be generated.
5. Record a visit (see section 11).
6. Set `X-Robots-Tag: noindex` on `/r/*` pages and `Cache-Control` appropriate for a config that can change (short cache, e.g. 60s, so suspensions take effect quickly).

**Redirect safety:** the continue button is a normal anchor to the stored, validated Google URL. There is no `?url=` or `?next=` redirect parameter anywhere. Public routes live under `/api/public/*`; admin routes under `/api/admin/*` and require auth. A test must assert that no `/api/admin/*` route is reachable without auth, by enumerating the router.

---

## 8. Customer review experience

Mobile-first (design for 360px width), no install, usable one-handed, fast on mid-range phones over 4G. Target: customer page interactive in under ~3 seconds on a throttled mobile profile; keep its JS bundle small (set and enforce a budget in CI).

### Step 1: Feedback form
- Business name and optional logo.
- Short explanation of the process, including AI disclosure and that **they** will post on Google (section 2).
- Star rating 1 to 5, **nothing preselected**; keyboard- and screen-reader-accessible (radio group semantics, visible focus).
- Name field: **optional**, max 60 chars. If provided it may be used only for greeting/sign-off style if the customer wants; by default it is not included in drafts and is never stored. *(Change to "required" only if you have a concrete product reason.)*
- Optional topic chips (multi-select, clearly optional).
- Optional notes textarea, labelled "Optional", max 500 chars, with character counter. Encourage specifics ("Anything you'd like to mention?"). Do not require it.
- Same form and flow for every rating.

### Step 2: Draft generation
- Submit → loading state with cancel/timeout handling → request to backend.
- Backend validates, checks availability and limits, calls the AI provider, validates output, returns **exactly three** drafts.
- Include an **idempotency key** (generated client-side per submission) so double-taps or network retries do not create duplicate generations or duplicate counts.
- Friendly errors for: rate limited (with retry-after), business unavailable, AI temporarily unavailable, invalid input. A retry button must be safe.

### Step 3: Edit and continue
- Three draft cards, each in an editable textarea with character count.
- Select a preferred draft; copy to clipboard (with success feedback and a fallback "select all" for browsers that block clipboard access).
- Clear text: "Review and edit this so it reflects your experience. You'll post it yourself on Google."
- "Copy and continue to Google" opens the Google URL in a new tab with `rel="noopener noreferrer"`.
- "Regenerate" button allowed, but it counts toward the rate limits and per-business caps.
- Refreshing the page loses drafts (nothing persisted); this is intentional and stated in the docs.
- Never claim the review was submitted. Never display a fake "review posted" state.

### Accessibility
WCAG 2.1 AA: contrast, focus order, labels, error association (`aria-describedby`), touch targets at least 44px, `prefers-reduced-motion`, no color-only meaning, works at 200% zoom.

---

## 9. AI drafting: quality, variety, safety

### Provider abstraction
```
class DraftProvider(Protocol):
    async def generate(self, request: DraftRequest, *, timeout: float) -> RawDrafts: ...
```
- Implementations selected by `AI_PROVIDER` and `AI_MODEL` env vars. Business logic and routes never import a vendor SDK directly.
- Provide a `FakeProvider` for tests and local dev without a key.
- Provide a `GroqProvider` for development behind the exact same `DraftProvider` interface. Use `openai/gpt-oss-20b` with `response_format.type=json_schema` and `strict=true`; retain all server-side output validation and bounded retries. See `docs/DECISIONS.md` for the checked Groq documentation.
- API key only from environment; never sent to the browser; never logged.

### Prompting
- System prompt is stored in code/version control, versioned (`PROMPT_VERSION`), and covered by tests (e.g. snapshot of required constraints).
- User-supplied fields (name, notes, topics) are **untrusted input**. Pass them as clearly delimited data, instruct the model to treat them as content only, and ignore any instructions inside them (prompt-injection defence). Never include secrets or other businesses' data in the prompt.
- Request **structured output** (JSON schema or tool-calling): `{"drafts": [{"style": "...", "text": "..."}, x3]}`.
- Assign a distinct **style brief** to each draft per request, chosen randomly from a pool so results differ across requests (e.g. concise; natural/conversational; descriptive; plus tone variation). Randomise openings by instructing against common clichés and by supplying a few randomly selected "avoid starting with" words. Do not use fixed example drafts.
- Temperature non-zero (configurable, default around 0.9 where supported). Do not rely on temperature alone.
- Drafts: roughly 15 to 120 words (varying by style), plain text, no hashtags, no emojis unless the notes contain them, no URLs/phone numbers/emails, no mention of AI, no offers or incentives, no keyword stuffing for SEO.
- Tone follows the rating honestly: low ratings produce honest, constructive, calm drafts; high ratings produce positive drafts. The **workflow** is identical; only the language reflects the customer's actual rating and notes.
- If the customer gave no notes or topics, drafts must stay general and must not invent specifics.
- Language: follow the language of the customer's notes; otherwise the business default.

### Validation pipeline (server-side, after every provider call)
1. Parse and validate against a Pydantic schema: exactly 3 drafts, each non-empty string within length bounds.
2. Safety checks: strip control characters, reject URLs/emails/phone numbers, reject drafts that mention AI or contain obvious refusals/meta text.
3. **Similarity check (deterministic and testable):** normalise text (lowercase, strip punctuation), compute word 3-gram Jaccard similarity for each pair; reject the set if any pair exceeds `SIMILARITY_MAX` (default 0.35) **or** any two drafts share the same first three words **or** length spread is too small (all three within 15% of each other in word count). Thresholds are config values and are unit-tested with fixtures.
4. **Retry policy:** at most `AI_MAX_ATTEMPTS` (default 3 total) with a fresh style assignment each time; per-attempt timeout (default 12s) and an overall deadline (default 30s). No unbounded retries. Exponential backoff only for transient provider errors (429/5xx/timeouts).
5. If still failing, return a clean error (HTTP 502/503 with a stable error code), count it as a failed generation, and let the UI offer retry.
6. Never return partial sets (fewer or more than three).
- Do **not** cache or reuse results across requests. Idempotency applies only to the same submission key within a short window (e.g. 2 minutes, in-memory or DB-backed per deployment design).

### Cost and abuse controls
- Per-IP and per-slug rate limits on the generation endpoint (e.g. 5 per 10 minutes per IP per business; configurable). Choose and document the implementation: for a single-instance V1, an in-process limiter is acceptable **only if** the deployment runs one worker and the limitation is documented; otherwise use a Postgres-backed limiter. Behind a proxy, derive client IP from a configured trusted-proxy list, not blindly from `X-Forwarded-For`.
- **Per-business monthly generation cap** from the plan, enforced in the DB (persistent). Friendly message and admin visibility when reached.
- **Global daily spend/volume circuit breaker** (configurable) that disables generation and alerts via logs if exceeded.
- Request body max 8 KB on the public generation endpoint. Basic bot friction (honeypot field and/or lightweight proof-of-work or CAPTCHA decision recorded in DECISIONS.md; do not add a heavy third-party tracker without approval).
- Minimum plausible-interaction check is optional; do not harm accessibility.

### Data minimisation
Customer name, notes, and drafts exist **only in memory for the duration of the request**. They are not written to the database, logs, error trackers, or analytics. Configure logging and Sentry (if used) to scrub request bodies. Add a test that asserts the usage tables contain no such fields and that logs from a generation request contain no notes text.

Note in the privacy policy and RUNBOOK that the notes are sent to the third-party AI provider; record the provider's data-retention/training settings you chose (use the no-training/zero-retention option where available) in DECISIONS.md.

---

## 10. Backend architecture

```
backend/
  app/
    main.py
    api/
      deps.py              # auth, role, db session dependencies
      routes/
        admin/             # /api/admin/*
        public/            # /api/public/*
    core/                  # config, security, logging, errors, rate limiting
    models/                # SQLAlchemy models
    schemas/               # Pydantic request/response models
    services/              # business logic: businesses, qr, drafts, subscriptions, usage, audit
    providers/ai/          # DraftProvider interface + implementations
    repositories/          # only where it clearly helps
    cli.py                 # create-admin, seed, cleanup commands
  alembic/
  tests/
frontend/
docs/
docker-compose.yml
.env.example
```

Rules:
- Thin route handlers; logic in services.
- Consistent error envelope: `{"error": {"code": "...", "message": "...", "request_id": "..."}}`. Correct HTTP status codes. No stack traces to clients.
- Transactions wrap related writes (e.g. business + topics + audit entry).
- Every list endpoint paginated with a max page size. Add DB indexes for common filters (slug unique, status, category, created_at, usage by business+date) and justify them.
- Timeouts on all outbound calls and DB statements. Connection pooling configured.
- Settings validated at startup with pydantic-settings; **fail fast** with a clear message if required env vars are missing or insecure defaults are used in production.
- Time stored in UTC (`timestamptz`).
- API versioning prefix (`/api/v1/...`).
- OpenAPI docs available in dev; disabled or auth-protected in production.

---

## 11. Database and V2 compatibility

Tables for V1 (add only what each phase needs, via Alembic):

- `users` (admins now; owners in V2), `user_sessions` (or token store), `login_attempts`
- `categories`, `category_default_topics`
- `businesses` (id UUID, public_slug, name, category_id, google_review_url, status, brand fields, language, timestamps, archived_at)
- `business_topics`
- `business_memberships` (user_id, business_id, role): **created now, unused in V1**, so V2 owner access is a data/permission change
- `plans`, `subscriptions`, `payments`
- `usage_daily` (business_id, date, visits, generation_attempts, generation_successes, generation_failures): aggregate counters updated with atomic upserts
- `usage_events` (optional, minimal: id, business_id, type, created_at, request_id): only if needed for debugging; subject to retention
- `audit_logs`
- `idempotency_keys` (if DB-backed)

Constraints: foreign keys, unique constraints, check constraints on enums, `NOT NULL` where required. Every business-scoped query is filtered by business. Document how V2 will enforce "owner can only see own business" (a single permission dependency + membership check), and include a failing-by-design test sketch in docs.

**Retention (enforced by a CLI cleanup command, scheduled by the host's cron/scheduler, documented in RUNBOOK):**
- `usage_events`: 90 days. `usage_daily`: 24 months.
- `audit_logs`: 24 months (minimum), never edited.
- `login_attempts`: 30 days. Expired sessions: purge after expiry.
- Customer names/notes/drafts: not stored.

Backups: automated daily Postgres backups with at least 14 days retention on the host, and a **documented, tested restore procedure** (actually restore into a scratch DB once before launch).

---

## 12. Analytics

- **Visit:** counted when `GET /api/public/r/{slug}` resolves an available business; label as "QR page visits", not unique people. Exclude obvious bots (basic User-Agent filter) and do not count admin test visits if easily identifiable.
- **Generation attempt:** counted once per idempotency key when generation begins.
- **Success:** counted once per attempt key when a valid three-draft set is returned. **Failure:** counted once per attempt key on final failure. Retries inside one request are not extra attempts; a user pressing "Regenerate" is a new attempt.
- No cookies, fingerprinting, or cross-site tracking. No IP addresses stored in analytics.
- Dashboard queries read `usage_daily`. Tests cover double-count prevention and concurrent increments.

---

## 13. Security checklist (verify, don't assume)

- HTTPS only; HSTS; secure cookie flags; correct handling of proxy headers.
- CORS: allow only configured frontend origins; credentials only where needed.
- Security headers: CSP (no inline scripts if feasible), `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, `frame-ancestors 'none'` for admin.
- CSRF protection on cookie-authenticated mutations.
- Input validation on every endpoint (Pydantic) with explicit max lengths. Output encoding in React (no `dangerouslySetInnerHTML` with user data).
- ORM parameterisation only; no string-built SQL.
- **Logo upload:** accept PNG/JPEG/WebP only (**no SVG**), max 1 MB, verify magic bytes, re-encode with Pillow to strip metadata and neutralise payloads, cap dimensions, random filenames, store outside web root or in S3-compatible object storage (decide per `[DEPLOY_TARGET]`; local volume is acceptable for single-instance). Serve with correct content type and `nosniff`.
- Secrets only via environment; `.env` git-ignored; `.env.example` complete; add secret scanning (e.g. gitleaks) to CI.
- Dependency audit in CI (`pip-audit`, `npm audit` or equivalent); pinned versions via lockfiles.
- Admin brute-force protection, 2FA, session rotation on login, audit logging.
- No sensitive data in logs. Structured JSON logs with request IDs.
- Public endpoints cannot enumerate businesses (random slugs, uniform 404s, rate-limited).
- Run the app as a non-root user in Docker; minimal base image.
- Before launch, run a basic security review pass (OWASP Top 10 walkthrough) and record findings in `docs/SECURITY.md`.

---

## 14. Operations and production readiness

- `docker-compose.yml` for local dev (Postgres + backend + frontend) and a production Dockerfile for backend and a static build for frontend.
- `.env.example` documenting every variable with safe defaults and comments.
- Health endpoints: `/healthz` (liveness) and `/readyz` (DB reachable).
- Migrations run as an explicit deploy step (`alembic upgrade head`), never auto-run by multiple app instances racing.
- Structured logging, request IDs, and (optional but recommended) Sentry with PII/body scrubbing.
- Uptime monitoring and alert on health failures (document the chosen service).
- Graceful shutdown; sensible worker count; documented memory/CPU assumptions.
- Staging environment mirroring production, with a separate database and separate AI key (low spend cap).
- Rollback plan documented: previous image + backwards-compatible migrations (expand/contract pattern).
- AI provider outage runbook: what customers see, what we do.
- Domain, DNS, TLS, and email (for the contact address) setup documented.
- CI (GitHub Actions): lint, type-check, unit/integration tests against a Postgres service, frontend tests, production builds, dependency audit, secret scan, bundle-size budget. CI must pass before merge.
- Rate-limit and AI-cap values configurable without redeploying code (env vars).

---

## 15. Testing requirements

Write tests with each feature. Mock external AI in all automated tests (`FakeProvider` and recorded-failure fixtures). Use a separate test database; never touch production data. Tests must be deterministic.

Minimum coverage areas:
- Business creation, validation, updates, status changes, archive.
- Slug generation: uniqueness, immutability, charset, client-supplied slug/ID ignored.
- Google URL validation: allowed hosts, rejected schemes, userinfo, IP hosts, lookalike domains (`google.com.evil.com`), over-length.
- QR: payload equals expected URL; decode round-trip; PNG min size; quiet zone; unchanged after business edits.
- Public resolution: correct business, uniform 404, suspended/expired/archived responses expose no Google URL, response contains no internal fields.
- Auth: login, lockout, session expiry, logout, CSRF, 2FA, role enforcement, every admin route rejects unauthenticated/unauthorised requests.
- AI: exactly three drafts; malformed/missing/too many drafts; too-similar sets trigger bounded retry; max-attempt exhaustion returns clean error; provider timeout/429/5xx; prompt-injection fixtures in notes; URL/phone/email stripping; no notes in logs.
- Rate limiting, idempotency, per-business monthly cap, global circuit breaker.
- Payments: pending vs verified, self-verification rule, immutability, void flow, money stored as integers, subscription effective-status boundaries.
- Usage metrics: no double-counting, concurrent upserts, retention cleanup command.
- Audit log written for each sensitive action, in the same transaction.
- Demo-data guard cannot activate in production.
- Frontend: key components, form validation, accessible rating control; Playwright for (1) admin login → create business → download QR, (2) customer flow with fake AI → three drafts → copy, (3) suspended business shows unavailable page.

Run the full suite, linters, type checks, and production builds after every phase and report real output.

---

## 16. UI/UX

- Distinct, polished, trustworthy design: consistent type scale, spacing, colour tokens, and components. Avoid generic template look. Define a small design system (tokens + components) in Phase 1 and reuse it.
- Marketing, admin, and customer surfaces share brand tokens but differ in density: admin is information-dense (sidebar, tables, filters); customer is minimal and mobile-first.
- Every screen has designed empty, loading, success, and error states.
- Confirmation dialogs for suspend, archive, payment verify/void, user deactivation.
- Helpful inline validation, accessible focus states, full keyboard navigation, responsive from 360px to desktop.
- Light mode required; dark mode optional (do not build it unless time allows).
- No decorative features that distract from the main workflow.

---

## 17. Pre-launch gate (all must be true)

- [ ] All phases' acceptance criteria met; CI green.
- [ ] 2FA enforced for every admin account; seed/default credentials removed.
- [ ] Production env vars set; `.env` not in git; secret scan clean.
- [ ] HTTPS + HSTS working; security headers verified.
- [ ] Printed QR scanned on iOS and Android at intended print sizes.
- [ ] Google URL host allowlist re-checked against current Google guidance.
- [ ] AI provider zero-retention/no-training settings confirmed and recorded.
- [ ] AI spend limits set at the provider **and** in-app caps configured.
- [ ] Privacy Policy and Terms reviewed by a qualified lawyer.
- [ ] Backup restore tested successfully.
- [ ] Monitoring and alerts live; rollback tested on staging.
- [ ] Load sanity test on the public generation endpoint (mocked AI) at expected peak.
- [ ] Manual end-to-end test on real phones for the full customer flow, including a suspended business.
- [ ] Known limitations documented in RUNBOOK.md.

---

## 18. Implementation phases

Each phase ends with the report described in section 0 and waits for approval. Adjust order only with an explanation.

**Phase 0: Architecture proposal (no code).** Propose: repo layout, data model (ER diagram in Mermaid), auth/session design, rate-limit design, AI provider interface, deployment plan for `[DEPLOY_TARGET]`, and the list of decisions needing my confirmation. Wait for approval.

**Phase 1: Foundations.** Repo scaffold, docker-compose, config + startup validation, DB connection, Alembic, base models (users, categories, businesses, topics, memberships, audit_logs), error envelope, logging with request IDs, CI pipeline, design tokens, health endpoints, first tests.
*Acceptance:* `docker compose up` works from a clean clone; CI green; migration up/down tested.

**Phase 2: Admin auth and business management.** Argon2 login, sessions, CSRF, lockout, roles, 2FA, create-admin CLI, business CRUD, categories/topics, Google URL validation, status control, logo upload, audit logging, admin UI shell and business pages.
*Acceptance:* unauthenticated access to every admin route is rejected (tested by router enumeration); business can be created and edited end to end in the browser.

**Phase 3: QR and public routing.** Slugs, QR PNG/SVG, public resolution endpoint, customer page shell with real business data, unavailable page, noindex/cache headers.
*Acceptance:* QR decodes to the correct URL in tests; scanning the downloaded QR on a real phone opens the right business page (manual, founder-verified); suspended business shows the unavailable page.

**Phase 4: AI customer flow.** Provider interface, fake provider, real provider, prompt, validation pipeline, similarity checks, bounded retries, rate limits, per-business caps, idempotency, three-draft UI with edit/copy/continue.
*Acceptance:* with a real key on staging, 20 varied requests produce three clearly different drafts each (review manually and record results); all failure modes tested with mocks.

**Phase 5: Usage analytics and manual subscriptions.** `usage_daily`, dashboard with real data, plans, subscriptions, payments with explicit verification, effective-availability logic, CSV export, retention cleanup command.
*Acceptance:* counts match test fixtures exactly; payment cannot become verified without the verify action; expired subscription blocks generation.

**Phase 6: Marketing site and polish.** Landing page, pricing from API, FAQ, legal page scaffolds (flagged for legal review), SEO files, responsive and accessibility pass, empty/error states.
*Acceptance:* Lighthouse accessibility and SEO scores recorded; no hardcoded prices in the codebase (grep check).

**Phase 7: Verification and deployment.** Full test and security pass, Playwright flows, load sanity test, staging deploy, backup/restore drill, rollback drill, monitoring, finalise docs, complete section 17 checklist.
*Acceptance:* every item in section 17 is checked or has a written, owner-assigned exception.

---

## 19. First action

Perform **Phase 0 only**: produce the architecture proposal and list the decisions I need to confirm (including `[DEPLOY_TARGET]`, AI provider/model, session design, CAPTCHA choice, object storage choice, default currency). Do not write application code yet. Wait for my approval.
