# Phase 6

Built: responsive marketing site, sector list from data, API-backed published pricing (hidden when no plans), manual-onboarding section/contact email from configuration, FAQ, privacy/terms scaffolds with visible lawyer-review gates, page metadata/canonical links, favicon, robots and sitemap. No testimonials, invented statistics, hardcoded plan prices, contact/signup forms or auto-posting claims. The app database contains required sector/topic configuration only, not fabricated businesses/usage/payments.

Evidence: `reports/phase-6.txt` records completion of the full lint/type/test/build/browser gate; original native output was visible in the execution session but PowerShell's transcript omitted it (corrected in Phase 7). `reports/lighthouse-phase-6.json` preserves the real Phase 6 mobile Lighthouse run on the built Docker site: performance 91, accessibility 100, SEO 100. Desktop and 360px screenshots were visually inspected; no clipping/overflow found. Customer-route JS includes entry, lazy route and shared imports: 98,566 bytes gzip against a 153,600-byte budget. A source search for currency literals/numeric price_minor constants found no hardcoded production component prices (test fixtures excluded).

Fixes: Lighthouse's default Windows launcher failed with spawn UNKNOWN; the audit script now attaches to Playwright-managed Chromium. Browser TOTP verification hit a real-clock boundary; only the isolated E2E harness clock is fixed, while production verification remains on the real clock. Tests were retained and rerun.

Decisions: no stock imagery was needed for a process-led page; use native HTML/CSS and system fonts with no external tracking/font scripts. API-configured contact remains visibly unconfigured until an operator supplies a genuine email; no fabricated address is shown. Keyless local preview explicitly selects FakeProvider and labels test draft results; live development still requires the Groq key.

Not complete: legal entity/contact/launch-jurisdiction obligations, legal review, production domain/TLS, real provider privacy controls and live 20-request AI acceptance. No local score is a legal/compliance or remote deployment claim.

Understand: published prices are database content, not frontend constants. Legal scaffolds describe actual behavior but are intentionally marked unfinished until qualified review and operator details are supplied.
