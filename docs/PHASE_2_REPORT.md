# Phase 2

Built: argon2id login, PostgreSQL sessions, CSRF/Origin checks, DB-backed lockout, mandatory encrypted TOTP enrollment/verification and session rotation/revocation; role dependencies; bootstrap/category CLI; business list/search/filter/sort/pagination, detail/settings/topics/status/archive, image validation/reencoding, audit, account create/deactivate/reset; code-split admin screens.

Checks and output: `reports/phase-2.txt`. Tests cover anonymous router enumeration, incomplete 2FA, role denial, logout/idle/absolute expiry, persistent lockout, business lifecycle/default topics, data-only sixth category, URL attacks, image payload rejection and database slug/audit invariants. Lint/type checks, PostgreSQL migration up/down/metadata check, backend/frontend tests/builds run before commit. FastAPI's installed version lazily includes routers; the enumeration test uses its flattened OpenAPI registry and asserts a nonzero route count. Windows pytest temp permissions were corrected by using a workspace temp directory. No tests removed or skipped.

Decision: auth entry points are `/api/v1/auth/*`, so every `/api/v1/admin/*` operation uniformly requires completed authentication. Category defaults are an idempotent CLI seed, never sample businesses. URL changes clear manual verification.

Browser acceptance: Chromium signed in with real server-side 2FA, created a business, edited it and observed the updated heading. The E2E server generates private ephemeral credentials and seeds only the separately named strivx_e2e database. No account exists in the app database until the operator runs bootstrap. No production or remote CI claim.

Understand: knowing a URL or receiving a password challenge is not permission; the backend checks both the server session and its completed second factor.

An additional rerun exposed a TOTP time-step boundary race. The verifier now captures one time step consistently; API fixtures inject a deterministic TOTP clock. The regression suite is retained and rerun, not skipped.
