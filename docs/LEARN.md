# Concepts introduced in Phase 0

Batch 2: a QR scan, generation request, provider call and individual draft are different units. A successful request returns three drafts; scanning does not consume generation allowance. Monthly accepted attempts include failures; daily success counters do not. A pending database reservation holds capacity before network work; a terminal transition charges or releases once, with stale recovery after a crash. UTC daily reset is 05:30 IST; monthly attempts use UTC calendar months, not subscription anniversaries.

A challenge verifies a short-lived token, while an anonymous cookie is only a weak continuity signal. Neither proves a unique human. Shared mobile IPs make soft responses important. A referral receipt claim plus immutable ledger prevents duplicate software awards, but a human must still verify distinct businesses, bank receipts, actual credit application and refunds. Tests cannot establish legal compliance, AI factual quality or live provider-account protection.

Phase 1 update: the foundations are implemented. Health means the process can answer; readiness additionally opens PostgreSQL. A lockfile records exact installed versions. The phase verifier captures real command output, stopping on a failure. Later-phase behavior is still described as proposed until its own report records verification.

Phase 2: a password challenge is a restricted session, not dashboard access. Completing TOTP rotates the cookie into a full session. The browser also sends a CSRF token for changes. Failed sign-ins are recorded persistently even though the request is denied. Business destinations require manual verification; the server validates syntax without visiting a potentially hostile URL.

Phase 3: an atomic upsert either creates today's aggregate counter or increments it in the database. It avoids lost counts when several visitors arrive together. Availability uses UTC and an exclusive end time; at the exact end of validity plus grace, drafting is unavailable without waiting for a scheduled job.

Phase 4: an AI provider can return valid JSON containing unusable reviews. Validation checks structure, text safety and deterministic variety. A request has at most three provider calls within an overall deadline; nested SDK retries are disabled. Idempotency tracks that one submission happened while discarding the actual customer text. No-cache privacy means a completed request cannot replay its drafts after a lost response.

Phase 5: paise are stored as integers so rounding cannot change financial records. Payment status is a human-controlled workflow; a successful form submission means only that a pending entry was saved. A void preserves the original facts and correction trail. Calendar retention periods are applied in PostgreSQL, and recovery changes pending counters once without storing a customer's review.

Phase 6: a lazy route loads only when needed, keeping the customer's bundle separate from administration. Lighthouse measures a particular build/browser/profile; a good score is evidence from that run, not a guarantee for every phone or network. Legal templates and code checks cannot replace legal review or confirm settings in a third-party provider account.

Phase 7: a passing build is separate from a deployed service. A restore drill reads an actual backup into a different database and compares its contents. An image rollback checks that the previous application can still read the current schema. A live provider response proves account/model access, while schema/variety checks still cannot prove truthfulness. Native dialogs also require real browser focus checks; the added acceptance check found and fixed initial focus.

**Provider adapter:** the application asks for review drafts through one agreed interface. Groq, Anthropic and the fake test provider translate that request into their own formats. Changing a provider changes configuration and an adapter, without rewriting customer routes or business rules.

**JSON versus useful drafts:** valid JSON means the response can be read as structured data. A strict schema further limits its shape. Neither proves that a review is truthful, appropriately worded or different from the other two. The backend still checks all three drafts and may reject the set.

**Database transaction:** related changes succeed together or fail together. Creating a business and its audit entry must be one transaction. An AI network call happens outside a long-running transaction so it does not hold database locks while waiting.

**Session and CSRF:** an admin's browser holds a secret cookie; the server checks its matching session on each protected request. Logout revokes it immediately. CSRF protection additionally checks that an authorized browser action came through the application, rather than an unrelated website.

**TOTP:** a time-based second factor proves possession of an authenticator in addition to a password. A password alone must not open the admin dashboard.

**Tenant isolation:** a business is a tenant. Queries must be scoped to the intended business. Future owners receive permission through memberships; merely knowing another business's identifier must never grant access.

**Idempotency:** double-tapping or safely retrying one submission should not call AI or increment analytics twice. A submission key identifies that one action. V1 favors privacy: completed text is never retained, so a lost successful response cannot be replayed. A new generation is an explicit new attempt.

**Rate limit versus cap:** a rate limit slows bursts; a monthly cap bounds a business's total submissions. A global volume breaker and provider spend limit protect the whole account. These checks must be atomic so simultaneous requests cannot slip past them.

**Stable QR routing:** a printed QR points to our immutable business slug. Our app reads current business settings and subscription availability, so changing the Google link does not require reprinting.

**Migration and backup:** migrations describe database structure changes; backups preserve actual data. Having a backup file does not prove recovery works. A real scratch restore must be tested before launch.

Phase 0 approval selects a design. Phase 1 builds and tests the foundations; each subsequent phase adds its own behavior and evidence.

## Batch 2: audit checkpoint (2026-10-17)

An audit separates tested existing behavior from planned features. A Git tag marks the committed baseline; it does not include uncommitted files or database contents. A database backup is separate and must be restored safely into a new database before switching the app.

One customer generation produces three drafts but may make several provider calls. The current app caps monthly submitted attempts and reserves provider calls globally. The next quota phase will additionally cap successful customer generations per UTC day, with temporary database reservations so concurrent requests cannot all spend the same remaining slot. Failed accepted submissions will still count toward the existing monthly allowance.

Current cookies authenticate internal admins. They do not identify a customer or limit a phone to one scan. Future anonymous-session abuse signals must be separate, privacy-limited, and tolerant of shared mobile IPs. See [the audit](BATCH_2_PHASE_1_AUDIT.md) for the approval boundary.
