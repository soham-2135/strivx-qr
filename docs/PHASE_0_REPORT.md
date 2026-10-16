# Phase 0 report

Date: 2026-10-16. Status: proposal prepared; awaiting founder approval before Phase 1.

## Files changed

- `SPEC.md`: saved the supplied specification with the requested Groq development-provider amendment in sections 3 and 9. Other requirements preserved.
- `docs/ARCHITECTURE.md`: repository layout, ER diagram, tenant model, auth, provider contract, limits, ephemeral idempotency, deployment proposal and phase dependency adjustment.
- `docs/DECISIONS.md`: requested Groq selection, model/documentation evidence, proposed choices and founder decision list.
- `docs/RUNBOOK.md`: operational plan, privacy/provider configuration gates and explicit unverified launch tasks.
- `docs/LEARN.md`: plain-English concepts introduced by the proposal.
- `docs/PHASE_0_REPORT.md`: this report and actual verification status.

## Key decisions and known issues

Use Groq in development behind DraftProvider, selecting `openai/gpt-oss-20b` for strict JSON-schema support. No adapter has been implemented yet because the supplied spec explicitly requires Phase 0 only before approval.

Remaining decisions include brand/domain/contact, hosting/region, production AI/model, session choices, bot friction, logo storage and currency. Two spec conflicts need explicit resolution: RAM retention for completed-response idempotency versus request-duration-only privacy, and subscription-aware Phase 3/4 behavior before Phase 5 tables. Concrete alternatives/proposals are in ARCHITECTURE.md and DECISIONS.md.

The API-prefix inconsistency is resolved provisionally with `/api/v1/public/*` and `/api/v1/admin/*`. Admin auth router enumeration must recognize the narrowly scoped login/2FA entry points while rejecting unauthenticated access to every protected operation.

## Checks run and results

- Initial `Get-ChildItem -Force`: workspace contained only `.git`; no application existed.
- Initial `rg --files -g AGENTS.md -g '!node_modules' -g '!vendor' -g '!dist'`: no matches (exit 1), not an application test failure. Checked parent instruction locations; none found.
- `git status --short --branch`: initial branch `master`, no commits yet, no existing changes.
- Official Groq documentation checked for model support, structured outputs, API and data controls; evidence links recorded in DECISIONS.md. No key/account access or inference call used.
- First documentation-check invocation failed because Windows file paths used backslashes while the expected list used slashes. Normalized path separators in the check and reran successfully; no document content change was needed.
- Final documentation check: PASS, six Markdown files present/nonempty, SPEC.md exactly matches the supplied text after the two documented amendments and newline normalization, local Markdown links resolve, fences are balanced, and no application files were created.
- `git diff --check`: exit 0. Documents are new/untracked; this command alone does not lint untracked content, so the separate content check also checked trailing whitespace.

Application tests, linters, type checks, production builds, migrations, Docker startup and CI were **not run**: there is no application in this no-code phase. No live Groq generation, deployment, QR scan, privacy-account configuration or restore is claimed to work.

## Remaining work and phase explanation

Review the proposal and resolve/approve the listed choices. Only then start Phase 1 foundations. Real provider implementation belongs to Phase 4, with startup/provider configuration introduced when needed. No subsequent phase is authorized by completing these documents.

What to understand: the shared interface isolates the vendor choice, strict JSON is only the first output check, server-side sessions protect administration, and database transactions protect money/counters. Hosting topology and brief RAM replay must agree with the privacy commitment.
