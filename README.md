# StrivX QR

Multi-sector review drafting SaaS: React/Vite frontend, FastAPI backend, PostgreSQL, Docker on one VPS. Customers receive three editable drafts and publish themselves. Groq development and OpenAI production adapters share DraftProvider and validated JSON output; automated application tests use FakeProvider, adapter tests mock SDK/HTTP calls. Development Groq model: `openai/gpt-oss-20b`. Production requires an explicit supported model and separate key.

Local preview: http://localhost:18080. Setup, bootstrap, deployment and recovery: [RUNBOOK](docs/RUNBOOK.md). Actual verification, limitations and founder launch checklist: [REPORT](REPORT.md). [Decisions](docs/DECISIONS.md), [architecture](docs/ARCHITECTURE.md), [security review](docs/SECURITY.md), [specification](SPEC.md).

No default admin, fake business data, hardcoded prices or public signup. Configure actual contacts/domain, bootstrap your account through CLI, create plans and actual businesses, then assign subscriptions. `.env` and backups are private and ignored. Never use app/production databases for tests.

Run all local checks on Windows:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1 -Phase 11 -Batch2
```

Remote staging, DNS/TLS, monitoring, legal approval, provider account controls and physical phone/QR checks remain explicit launch gates. See REPORT.md before publishing.

Batch 2 adds atomic daily success quotas and business fairness alongside existing monthly attempt caps, optional Turnstile/IP reputation checks, soft anonymous-session signals, reviewed custom sectors and an internal business referral pilot. Turnstile/IP reputation require real configuration; the referral pilot starts disabled. Persistent local logo storage remains appropriate for this single-VPS deployment. See [referral operations](docs/REFERRALS.md), [storage](docs/STORAGE.md), [CI/deployment](docs/CI_DEPLOYMENT.md) and `.env.production.example`.
