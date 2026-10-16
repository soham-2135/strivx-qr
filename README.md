# StrivX QR

Multi-sector review drafting SaaS: React/Vite frontend, FastAPI backend, PostgreSQL, Docker on one VPS. Customers receive three editable drafts and publish themselves. Groq development adapter uses `openai/gpt-oss-20b` strict JSON output behind DraftProvider; automated tests use FakeProvider.

Local preview: http://localhost:18080. Setup, bootstrap, deployment and recovery: [RUNBOOK](docs/RUNBOOK.md). Actual verification, limitations and founder launch checklist: [REPORT](REPORT.md). [Decisions](docs/DECISIONS.md), [architecture](docs/ARCHITECTURE.md), [security review](docs/SECURITY.md), [specification](SPEC.md).

No default admin, fake business data, hardcoded prices or public signup. Configure actual contacts/domain, bootstrap your account through CLI, create plans and actual businesses, then assign subscriptions. `.env` and backups are private and ignored. Never use app/production databases for tests.

Run all local checks on Windows:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1 -Phase 7
```

Remote staging, DNS/TLS, monitoring, legal approval, provider account controls and physical phone/QR checks remain explicit launch gates. See REPORT.md before publishing.
