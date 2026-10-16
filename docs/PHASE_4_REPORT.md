# Phase 4

Built: vendor-neutral DraftProvider, explicit FakeProvider fixtures and async Groq adapter (`openai/gpt-oss-20b`, strict JSON schema, no SDK retries/tools/streaming); versioned prompt; Pydantic/count/safety/similarity/length-spread validation; service-owned three-call/30-second bounded retry budget; 8-KB streaming body limit; in-process IP/business throttles; DB monthly cap, conservative global daily call reservations and content-free idempotency state.

Customer flow: no rating preselected; optional topics/name/500-character notes; loading/cancel/safe retry; three editable drafts, preferred selection, clipboard/select-all fallback and a normal safe Google anchor for real-provider results. Refresh loses drafts. Explicit FakeProvider output is visibly marked development-only and cannot continue to Google from the test-result UI. Production rejects FakeProvider; no silent fallback exists.

Evidence: `reports/phase-4.txt` contains lint/types, PostgreSQL migration round trips, backend/frontend tests/builds and three Playwright paths. Automated inference uses FakeProvider exclusively; scenario fixtures cover malformed/incorrect/too-similar output, contact/meta rejection, timeouts/transient/permanent errors, idempotent/concurrent duplicates, monthly/global caps, input/honeypot/body limits and logs/DB data minimization. Chromium exercises customer edit/copy and refresh loss.

Decision: no completed response replay; a consumed key returns already-completed/failed without another AI call. Customers explicitly start a new generation for a new attempt. Attempts and final counters are persistent; monthly units count logical attempts. Global budget reserves the maximum three calls conservatively, not exact currency spend. No names/notes/drafts are stored in DB/logs/browser storage or retained in the provider singleton.

Not done: no authenticated/live Groq call; no 20-request real-key staging quality/latency/language exercise; no account-level ZDR confirmation. The adapter's syntax/types and application path are checked, but actual vendor acceptance/quality is a launch gate. Structural validators do not prove truth or full prompt-injection resistance.

Understand: JSON structure is a first check; the shared service validates meaning-related rules and bounds retries. A key reserves one logical submission before network I/O, so retries cannot duplicate counts or calls after a terminal result.

Failures fixed: concurrent duplicate/monthly-cap tests exposed sync row-lock waits blocking the async event loop. Reservation/finalization now run through the thread pool with sequential session use. Type checking also caught a React Testing Library query option that belongs to Playwright; corrected the query without removing the test. A regression revokes a subscription during generation and asserts that no drafts return.
