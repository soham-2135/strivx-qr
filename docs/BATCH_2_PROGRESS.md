# Batch 2 implementation record

Approved by the founder on 2026-10-17 after Phase 1 commit `2e195ec`. Follow phases 2–11 without additional phase approval gates. Docker single VPS remains the target. SPEC.md section 2 applies throughout. The pre-existing phone-access report modification remains outside these commits.

## Phase 2: providers

OpenAI uses the documented Chat Completions REST endpoint through the existing httpx dependency, avoiding an unnecessary second SDK. Both adapters implement DraftProvider and feed the same prompt, strict wire schema and application validation. Production requires OpenAI, its key, and explicit AI_MODEL; no silent Groq fallback. Local `.env` stays unchanged. Select an account-accessible supported JSON-schema model before deployment; no live OpenAI smoke test is claimed. HTTP `store=false` is set; this does not certify account-level zero retention. Groq retains its working model-specific settings.

Adapter HTTP/SDK boundaries are mocked in tests; all app-flow tests still use FakeProvider. Ambiguous network timeouts/connections and 5xx are not automatically retried by real adapters; only explicit 429 rejection or unusable structured output can use the bounded retry policy. Each attempt emits provider, model, outcome, latency and available token counts as content-free JSON logs. No customer text, exception body or key is logged; token counts support cost review without invented prices. Operator must collect logs and configure provider spend/privacy controls. No database migration in this phase.

Full gates: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1 -Phase N -Batch2`; outputs and any failed prior runs are preserved as `reports/batch-2-phase-*`. Each gate backs up the private local DB before isolated test migrations and preserves the original V1 mobile evidence. Restore procedure is in the audit/runbook.

Official documentation checked 2026-10-17: [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=chat), [Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create). Existing older model pages mark some snapshots deprecated; production model selection is explicit rather than silently selecting one from memory.

Phase 2 verification history: first gate found 16 import-sort errors from a mismatched formatter invocation; corrected using exact repository commands. Second gate passed 94 backend tests but uv build encountered a transient PyPI DNS failure. Failures are preserved in previous transcripts. A direct escalated build retry was run; the full gate is repeated before committing.

Phase 2 final gate PASS: 94 backend tests (61.07s), 9 frontend tests, 3 E2E (22.6s), ruff/format/mypy (34 files), tsc, ESLint/Prettier, isolated migration round trip, Python package and frontend production builds. Customer JS 98,735/153,600 gzip bytes. No live API charges. Raw output: reports/batch-2-phase-2.txt.
