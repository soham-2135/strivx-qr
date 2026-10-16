# Decision register

Updated 2026-10-16. Phase 0 approved; founder authorized Phases 1–7 in one run with a commit and checks after each phase. The decisions below supersede earlier proposals.

## Implementation decisions (approved scope)

- Phase 6: marketing uses genuine configuration/API data only, no promotional statistics/review examples/testimonials. Empty pricing is hidden; missing onboarding email is disclosed plainly rather than inventing a contact address. The local preview is deliberately keyless FakeProvider development, never a fallback.
- Legal scaffolds keep the required visible internal TODO. [MeitY’s official DPDP Act page](https://www.meity.gov.in/digital-personal-data-protection-act-2023-4) and [official DPDP Rules 2025 material](https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa?pageTitle=Digital-Personal-Data-Protection-Rules-2025) were checked on 2026-10-16. Applicability/commencement, identity/contact, notices/rights/children/transfers and financial retention need counsel/operator confirmation; no compliance conclusion is asserted.
- Lighthouse is a development-only verification dependency. Its Windows launcher is replaced by attachment to a working Playwright-managed Chromium. Test TOTP clocks are deterministic only in the isolated harness; the app does not expose a test-clock setting.

- Phase 5: INR/paise is the only supported V1 currency, avoiding incorrect minor-unit conversion for other currencies. Payments use positive strict integer amounts, never floats. Price zero is permitted for explicitly configured plans.
- Only super-admins edit subscription validity, as a least-privilege billing choice. Recording/verifying payments never silently changes subscriptions. The sole-super-admin self-verification exception is serialized with user administration, warning-logged and audit-flagged.
- Verified financial fields and voided records are immutable via PostgreSQL triggers, and payment history has no delete operation. CSV strings that could be interpreted as spreadsheet formulas receive a protective apostrophe.
- Cleanup runs from the host scheduler via CLI, with no queue/cron inside the service. Stale pending generations become failed once after two minutes; no AI replay is attempted. Audit deletes require the privileged retention flag and a minimum 24-month age. Login/session auth commits its short last-seen update before administrative lock acquisition.

- Phase 4: Groq `reasoning_effort=low` and a 2048 completion-token budget bound reasoning plus output cost. Wire schema uses the documented basic strict shape; exactly-three and length constraints are rechecked server-side. Actual account/model/schema acceptance is pending a real-key smoke test.
- FakeProvider responses are explicitly development fixtures, carry a visible warning and have no Google-publish action in that mode. This is not sample application data; no businesses/prices/payments/analytics are fabricated. Missing Groq credentials fail startup when that provider is selected.
- Idempotency metadata expires after 24 hours; the client retries the same key and never automatically upgrades a terminal failure into another paid attempt. Cleanup later reconciles stale pending states as failures, without calling AI again.

- Phase 3: no-store resolution was chosen over a short cache so suspension takes effect on the next request. Known-unavailable responses use the configured product brand and omit all Google URLs. Exact Google link verification remains an administrator responsibility. Private logo files use random names, reencoded PNG and nosniff.
- CSP allows validated colour style attributes via `style-src-attr 'unsafe-inline'`; inline scripts remain forbidden. nginx sets noindex using the original request URI so internal SPA redirects preserve the header and other security headers.

- Docker on one VPS, one backend instance and one worker. In-process public rate limits reset on restart and cannot safely scale to multiple workers; startup rejects other worker counts. Persistent DB login lockout and monthly/global accounting remain database-backed.
- Database server-side sessions; 30-minute idle, 12-hour absolute lifetime; argon2id and mandatory TOTP. Honeypot bot friction; no third-party CAPTCHA.
- Private local Docker logo volume, INR currency. StrivX is the provisional display brand from the workspace; production domain/contact are operator configuration, never invented addresses.
- Preserve the stricter privacy requirement: no completed draft response retained on the server. A consumed idempotency key returns a stable already-completed error; automatic retry never repeats a provider call. In-flight duplicates return retryable in-progress. Regenerate deliberately creates a new key. Metadata/HMAC only is stored.
- Bring minimal plans/subscriptions/usage schema into Phase 3 so public availability never bypasses real subscription validity. Administrative payment workflows remain Phase 5.
- Groq remains the only real implemented provider for this run, development and opt-in production after account/privacy review. No unused Anthropic SDK/model is introduced. Provider interface allows a later adapter. Production forbids FakeProvider.
- Monthly caps count attempted logical submissions including final failures. Global daily cap conservatively reserves the maximum provider calls per submission. UTC boundaries use an exclusive end time. Only active/trialing subscriptions within validity/grace are available.
- New config secrets are generated locally and ignored by Git. CI-only ephemeral credentials are explicitly test fixtures, not production secrets. Automated tests use FakeProvider; tests never make inference calls.
- Versioned API paths, 410 for known unavailable businesses, a 150-KiB initial-JS gzip budget, native accessible components and Tailwind tokens retain Phase 0 proposals.

| ID | Status | Choice and reason |
| --- | --- | --- |
| D01 | Requested; model selected | Groq for development behind the same DraftProvider. Select `openai/gpt-oss-20b` for strict JSON-schema output. Production selection remains separate. |
| D02 | Proposed | Server-side opaque sessions in PostgreSQL, session-bound CSRF, argon2id and TOTP in Phase 2. Immediate revocation and no token-refresh machinery. |
| D03 | Proposed | One origin, one backend worker/instance, PostgreSQL-backed throttles and cap reservations. No Redis; single process bounds ephemeral response replay. |
| D04 | Needs explicit confirmation | Replay draft responses in RAM for <=120 seconds, then discard. Exception to request-duration-only wording; never persist text. Alternative: no completed-response replay. |
| D05 | Proposed | Single host with persistent logo volume and same-origin hosting. Actual deployment vendor and region remain undecided. Object storage only if target lacks persistent disk. |
| D06 | Proposed | Accessible honeypot as initial bot friction. No third-party CAPTCHA initially; reassess on measured abuse. It is not the primary abuse control. |
| D07 | Proposed | INR default currency, integer paise. Confirm launch country and currency before config. |
| D08 | Proposed | Hand-built semantic components and Tailwind tokens; avoid an extra UI dependency. Light mode only. |
| D09 | Proposed | `/api/v1/public/*` and `/api/v1/admin/*` resolve version-prefix inconsistency in SPEC.md. Actual HTML `/r/*` also receives noindex. Known unavailable pages use 410. |
| D10 | Needs explicit confirmation | Bring minimal plan/subscription schema and availability logic into Phase 3; retain payment workflows/analytics UI in Phase 5. Earlier phases depend on real validity/caps. |
| D11 | Proposed | Monthly cap counts logical generation submissions including failures; retries inside one request count once. Global breaker counts reserved outbound-call volume, plus provider monetary cap. |
| D12 | Unresolved | Production AI provider/model, account-level no-training/retention settings, spend limits and acceptance results. Anthropic is the original proposed production default. |

## Groq evidence and adapter requirements

Phase 2 Google link review (2026-10-16): [Google Business Profile guidance](https://support.google.com/business/answer/16816815?hl=en) instructs businesses to copy the review link from Get more reviews. It does not publish an exhaustive host/path allowlist. Retain the spec's exact six-host allowlist with conservative path validation and mandatory human destination verification; do not infer that Google certifies every allowed URL. The backend never fetches supplied URLs. Recheck before launch.

Phase 2: auth endpoints live under `/api/v1/auth/*`; all `/api/v1/admin/*` routes require completed 2FA. Audit append-only and slug immutability also have PostgreSQL triggers. A retention-only audit delete is restricted to entries at least 24 months old. Failed login audits commit before returning the generic denial so they survive rollback.

Verified against official documentation on 2026-10-16; no authenticated API call was made.

- Groq lists `openai/gpt-oss-20b` as supporting strict schema-constrained output. Use `json_schema` with `strict=true`, required properties and `additionalProperties=false`. This supports the requested JSON contract; application validators still check count, quality and safety. [Structured Outputs](https://console.groq.com/docs/structured-outputs)
- The selected model is listed among Groq's production models. Development credentials must still be checked for access during the staging smoke test. [Supported Models](https://console.groq.com/docs/models)
- Groq exposes Chat Completions under its own API. SDK configuration, timeouts and disabled internal retries are adapter responsibilities; application retries stay vendor-neutral. [API Reference](https://console.groq.com/docs/api-reference)
- Groq documents organization controls for Zero Data Retention; usage metadata is retained separately. Real account settings have not been inspected or enabled. Confirm ZDR and review processing/retention terms before real customer data. [Your Data](https://console.groq.com/docs/your-data)

No automatic provider/model substitution: a configuration error must remain visible. FakeProvider is explicit test/offline development mode. Model access, accepted schema, three-draft quality, latency and language coverage require actual Phase 4 verification. Do not interpret documentation support as a passed integration test.

## Decisions requested from the founder

1. Brand, production domain and contact email. Workspace name is not treated as confirmation.
2. Deployment target/vendor and region; approve the proposed single-instance/one-worker topology or name a different target.
3. Approve server-side session/TOTP design and proposed 30-minute idle/12-hour absolute timeouts.
4. Approve honeypot without third-party CAPTCHA initially, and local private logo volume if persistent disk is available.
5. Confirm default currency (proposed INR) and launch jurisdiction.
6. Approve the 120-second RAM-only replay exception, or select no completed-response replay.
7. Approve the minimal Phase 3 subscription prerequisite move and generation-cap semantics.
8. Confirm production AI choice/model, or explicitly defer it to Phase 4. Groq development choice is already requested and need not be reapproved.

Google host/path guidance will be checked when implementing Phase 2, as required by SPEC.md. No URL validation or legal compliance has been verified in this architecture phase.
