import { useEffect } from "react";
import { Link, useLocation } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api, message } from "../api";
import { Alert } from "../ui";
interface PublicConfig {
  brand: string;
  contact_email: string;
  currency: string;
  ai_provider: string;
  development_provider: boolean;
  public_base_url?: string;
}
interface Plan {
  name: string;
  price_minor: number;
  currency: string;
  billing_period: string;
  monthly_draft_cap: number;
}
const questions = [
  [
    "What does the AI write?",
    "Three editable suggestions based on the customer’s rating, chosen topics and optional notes. Drafts should reflect only the customer’s own real experience.",
  ],
  [
    "Who publishes the review?",
    "The customer. They edit and copy their text, continue to Google and post it themselves. We never auto-post or promise that Google will prefill the text.",
  ],
  [
    "Does every rating follow the same process?",
    "Yes. Every rating from one to five follows the same workflow and destination. There are no incentives, rewards or separate routes for unhappy customers.",
  ],
  [
    "What customer information is saved?",
    "Names, notes and review drafts are not saved in our database, logs or browser storage. Notes are processed by the selected third-party AI provider. We retain aggregate visit and generation counts, plus administrative security records.",
  ],
  [
    "How do we get started?",
    "Our team onboards each business manually. We confirm your business details and Google destination, choose topics, arrange your plan and provide the QR files. There is no self-service signup or online checkout in V1.",
  ],
];
export default function Marketing() {
  const config = useQuery({
    queryKey: ["public-config"],
    queryFn: () => api<PublicConfig>("/public/config"),
  });
  const plans = useQuery({
    queryKey: ["published-plans"],
    queryFn: () => api<Plan[]>("/public/plans"),
  });
  const categories = useQuery({
    queryKey: ["public-categories"],
    queryFn: () => api<{ key: string; label: string }[]>("/public/categories"),
  });
  const location = useLocation();
  const referralValue = new URLSearchParams(location.search).get("ref") ?? "";
  const referralCode = /^[A-Za-z0-9_-]{12,24}$/.test(referralValue)
    ? referralValue
    : "";
  const brand = config.data?.brand ?? "StrivX";
  const legal =
    location.pathname === "/privacy" || location.pathname === "/terms";
  useEffect(() => {
    document.title = legal
      ? `${location.pathname === "/privacy" ? "Privacy Policy" : "Terms of Service"} — ${brand}`
      : `${brand} — Your experience, your words`;
  }, [brand, legal, location.pathname]);
  useEffect(() => {
    const description = legal
      ? "Draft policy documents requiring qualified legal review before launch."
      : "Help genuine customers turn their own experience into an editable Google review draft. Customers edit and publish themselves.";
    document
      .querySelector('meta[name="description"]')
      ?.setAttribute("content", description);
    document
      .querySelector('meta[property="og:title"]')
      ?.setAttribute("content", document.title);
    document
      .querySelector('meta[property="og:description"]')
      ?.setAttribute("content", description);
    let canonical = document.querySelector<HTMLLinkElement>(
      'link[rel="canonical"]',
    );
    if (!canonical) {
      canonical = document.createElement("link");
      canonical.rel = "canonical";
      document.head.appendChild(canonical);
    }
    canonical.href =
      (config.data?.public_base_url ?? window.location.origin).replace(
        /\/$/,
        "",
      ) + location.pathname;
  }, [brand, legal, location.pathname, config.data?.public_base_url]);
  return (
    <div className="marketing">
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      <header className="marketing-nav container">
        <Link className="wordmark" to="/">
          {brand.toLowerCase()}
          <span className="brand-dot" aria-hidden="true">
            ↗
          </span>
        </Link>
        <nav aria-label="Main navigation">
          <a href="/#how-it-works">How it works</a>
          <a href="/#sectors">For your business</a>
          <a href="/#faq">Questions</a>
        </nav>
        <a className="button" href="/#get-started">
          Let’s get started ↗
        </a>
      </header>
      {legal ? (
        <Legal
          type={location.pathname === "/privacy" ? "privacy" : "terms"}
          provider={config.data?.ai_provider ?? "configured AI provider"}
        />
      ) : (
        <main id="main-content">
          <section className="hero container">
            <div className="hero-copy">
              <p className="eyebrow">
                <span className="tiny-dot" /> THOUGHTFUL REVIEW DRAFTING
              </p>
              <h1>
                Your experience.
                <br />
                <span>Your words.</span>
              </h1>
              <p className="hero-description">
                Help genuine customers turn their own experience into an
                editable Google review draft.
              </p>
              <div className="actions">
                <a className="button" href="#get-started">
                  Bring it to your business <span aria-hidden="true">↗</span>
                </a>
                <a className="text-link" href="#how-it-works">
                  See how it works <span aria-hidden="true">↓</span>
                </a>
              </div>
              <p className="quiet">
                No auto-posting. No incentives. A person behind every review.
              </p>
            </div>
            <div
              className="hero-process"
              aria-label="The customer remains in control"
            >
              <div className="process-top">
                <span>THE CUSTOMER’S JOURNEY</span>
                <span aria-hidden="true">↗</span>
              </div>
              <div className="process-step">
                <span className="step-number">01</span>
                <div>
                  <strong>A real experience</strong>
                  <p>A rating. A few thoughts. Their perspective.</p>
                </div>
              </div>
              <div className="process-connector" aria-hidden="true">
                ↓
              </div>
              <div className="process-step">
                <span className="step-number">02</span>
                <div>
                  <strong>Three starting points</strong>
                  <p>Different drafts, ready to make personal.</p>
                </div>
              </div>
              <div className="process-connector" aria-hidden="true">
                ↓
              </div>
              <div className="process-step final">
                <span className="step-number">03</span>
                <div>
                  <strong>The final word is theirs.</strong>
                  <p>Edit, copy and publish on Google themselves.</p>
                </div>
              </div>
              <div className="process-stamp">
                YOUR VOICE <span aria-hidden="true">✳</span> YOUR CHOICE
              </div>
            </div>
          </section>
          <section className="principle">
            <div className="container">
              <p>
                Less blank-page hesitation.
                <br />
                <strong>More room for an honest voice.</strong>
              </p>
              <span>
                Built around genuine experiences
                <br />
                and customer control.
              </span>
            </div>
          </section>
          <section className="section container" id="how-it-works">
            <div className="section-heading">
              <p className="eyebrow">FROM EXPERIENCE TO EXPRESSION</p>
              <h2>
                A little help.
                <br />
                Every step stays human.
              </h2>
            </div>
            <div className="steps-grid">
              {[
                [
                  "01",
                  "Scan & reflect",
                  "A QR code opens the business’s page. Customers choose their rating and can add topics or notes.",
                ],
                [
                  "02",
                  "Draft & make it yours",
                  "AI suggests three different starting points. Customers choose one and edit it to reflect what actually happened.",
                ],
                [
                  "03",
                  "Copy & publish yourself",
                  "Customers copy their own words and continue to Google. The final decision to post is always theirs.",
                ],
              ].map(([number, title, description]) => (
                <article key={number}>
                  <span className="large-number">{number}</span>
                  <h3>{title}</h3>
                  <p>{description}</p>
                </article>
              ))}
            </div>
          </section>
          <section className="feature-band">
            <div className="container feature-grid">
              <div>
                <p className="eyebrow">CONSIDERED BY DESIGN</p>
                <h2>
                  Useful support.
                  <br />
                  Clear boundaries.
                </h2>
                <p>
                  Designed for the small moments that make a local business
                  personal.
                </p>
              </div>
              <div className="feature-list">
                {[
                  [
                    "A QR that stays useful",
                    "Update the Google destination without reprinting the app’s permanent business QR.",
                  ],
                  [
                    "Topics that fit your business",
                    "Start with sector-specific topics, then tailor their wording and order. Topics stay optional for customers.",
                  ],
                  [
                    "Privacy with a purpose",
                    "No stored customer notes or draft library. Aggregate counts show visits and generation activity.",
                  ],
                  [
                    "One consistent experience",
                    "Every rating has the same steps and destination. Customers can express praise or criticism honestly.",
                  ],
                ].map(([title, description]) => (
                  <article key={title}>
                    <span aria-hidden="true">↗</span>
                    <div>
                      <h3>{title}</h3>
                      <p>{description}</p>
                    </div>
                  </article>
                ))}
              </div>
            </div>
          </section>
          <section className="section container" id="sectors">
            <div className="section-heading">
              <p className="eyebrow">
                LOCAL BUSINESSES. INDIVIDUAL EXPERIENCES.
              </p>
              <h2>
                Made for the places
                <br />
                people come back to.
              </h2>
            </div>
            {categories.error ? (
              <Alert>{message(categories.error)}</Alert>
            ) : categories.isLoading ? (
              <p role="status">Loading sectors…</p>
            ) : categories.data?.length ? (
              <div className="sector-list">
                {categories.data.map((sector, index) => (
                  <div key={sector.key}>
                    <span>{String(index + 1).padStart(2, "0")}</span>
                    <h3>{sector.label}</h3>
                    <span aria-hidden="true">↗</span>
                  </div>
                ))}
              </div>
            ) : (
              <p>Business sectors are configured during setup.</p>
            )}
          </section>
          {plans.data && plans.data.length > 0 && (
            <section className="section pricing-section" id="pricing">
              <div className="container">
                <p className="eyebrow">A PLAN FOR YOUR BUSINESS</p>
                <h2>Simple, manually managed plans.</h2>
                <div className="plans-grid">
                  {plans.data.map((plan, index) => (
                    <article
                      className="price-card"
                      key={`${plan.name}-${index}`}
                    >
                      <h3>{plan.name}</h3>
                      <p className="price">
                        {new Intl.NumberFormat("en-IN", {
                          style: "currency",
                          currency: plan.currency,
                          maximumFractionDigits: 2,
                        }).format(plan.price_minor / 100)}
                        <small> / {plan.billing_period}</small>
                      </p>
                      <p>
                        {plan.monthly_draft_cap.toLocaleString()} generation
                        attempts per UTC month.
                      </p>
                      <a className="button secondary" href="#get-started">
                        Arrange onboarding ↗
                      </a>
                      <small>
                        Our team confirms plan details and records payments
                        manually.
                      </small>
                    </article>
                  ))}
                </div>
              </div>
            </section>
          )}
          {plans.error && (
            <div className="container">
              <Alert>
                Plans could not be loaded. Please try refreshing this page.
              </Alert>
            </div>
          )}
          <section className="section container faq-grid" id="faq">
            <div>
              <p className="eyebrow">GOOD QUESTIONS</p>
              <h2>
                Clear answers.
                <br />
                No fine-print surprises.
              </h2>
            </div>
            <div>
              {questions.map(([question, answer]) => (
                <details key={question}>
                  <summary>{question}</summary>
                  <p>{answer}</p>
                </details>
              ))}
            </div>
          </section>
          <section className="onboarding container" id="get-started">
            <div>
              <p className="eyebrow">LET’S MAKE IT PERSONAL</p>
              <h2>
                Your business.
                <br />A thoughtful first step.
              </h2>
              <p>
                We’ll confirm your business and Google destination, tailor the
                topics, arrange your plan and send your printable QR files. Our
                team handles onboarding directly.
              </p>
              {config.error ? (
                <Alert>{message(config.error)}</Alert>
              ) : config.data?.contact_email ? (
                <a
                  className="button"
                  href={`mailto:${config.data.contact_email}${referralCode ? `?subject=${encodeURIComponent(`Business onboarding referral ${referralCode}`)}` : ""}`}
                >
                  Email {config.data.contact_email} ↗
                </a>
              ) : (
                <p className="notice">
                  The onboarding contact email has not been configured yet.
                </p>
              )}
              {referralCode && (
                <p>
                  Business referral code: <code>{referralCode}</code>. Share
                  this with our onboarding team before payment. Eligibility is
                  checked manually; visiting this link does not grant a reward.
                </p>
              )}
            </div>
            <div className="onboarding-note">
              <span aria-hidden="true">✳</span>
              <p>
                Real experiences.
                <br />
                Editable suggestions.
                <br />
                <strong>Always their choice.</strong>
              </p>
            </div>
          </section>
        </main>
      )}
      <footer className="container marketing-footer">
        <Link className="wordmark" to="/">
          {brand.toLowerCase()}
          <span className="brand-dot" aria-hidden="true">
            ↗
          </span>
        </Link>
        <p>Thoughtful drafting. Customer-led publishing.</p>
        <nav aria-label="Footer">
          <Link to="/privacy">Privacy</Link>
          <Link to="/terms">Terms</Link>
          {config.data?.contact_email && (
            <a href={`mailto:${config.data.contact_email}`}>Contact</a>
          )}
          <Link to="/admin">Team sign-in</Link>
        </nav>
      </footer>
    </div>
  );
}
function Legal({
  type,
  provider,
}: {
  type: "privacy" | "terms";
  provider: string;
}) {
  return (
    <main id="main-content" className="container legal">
      <p className="eyebrow">POLICY DRAFT / INTERNAL REVIEW REQUIRED</p>
      <h1>{type === "privacy" ? "Privacy Policy" : "Terms of Service"}</h1>
      <p className="alert" role="note">
        INTERNAL TODO — REQUIRES REVIEW BY A QUALIFIED LAWYER BEFORE LAUNCH.
        This scaffold is not approved legal advice or a statement that launch
        obligations have been met.
      </p>
      {type === "privacy" ? (
        <>
          <h2>What this service does</h2>
          <p>
            Customers can supply an optional name, a rating, optional topics and
            notes to generate editable review suggestions. The customer chooses
            whether to publish on Google. We do not automatically publish
            reviews.
          </p>
          <h2>Customer text and AI processing</h2>
          <p>
            Names, notes and generated drafts are processed in request memory
            and are not saved in our database, application logs or browser
            storage. Refreshing the page discards drafts. Names are not sent to
            the AI provider by default. Notes, rating, chosen topics and
            relevant business context are sent to{" "}
            {provider === "fake"
              ? "an explicit development test provider in this environment"
              : provider}{" "}
            for drafting. Provider processing, retention controls and
            international transfers must be confirmed before launch. We have not
            represented that account-level zero-retention settings are already
            enabled.
          </p>
          <h2>Security checks</h2>
          <p>
            When enabled, Cloudflare Turnstile processes browser security
            signals to verify generation requests. Tokens are single-use; we
            retain only keyed token hashes for up to ten minutes. Notes and
            drafts are not sent to the challenge service. Protection requires
            server configuration and successful verification.
          </p>
          <h2>Operational and administrative records</h2>
          <p>
            If IP reputation checks are enabled, the server sends the public
            source IP to its configured reputation provider. Customer notes and
            drafts are excluded. Short-lived abuse counters use keyed hashes,
            not stored raw customer IPs. Shared networks and VPN use alone do
            not identify a person or prove abuse.
          </p>
          <p>
            We keep aggregate page-visit and generation counts, content-free
            submission identifiers, business settings, subscription/payment
            records and administrative audit/security records. Analytics contain
            no IP addresses. Administrative login protections use keyed hashes
            of email/IP, while administrative audit records may include the
            administrator’s IP and browser identifier.
          </p>
          <h2>Cookies and retention</h2>
          <p>
            Administrators use an authentication session cookie. Customers use a
            separate anonymous security cookie, normally for 24 hours, to detect
            repeated fresh sessions and request bursts. It is not proof of a
            unique person: clearing cookies, private browsing and changing
            networks can bypass some signals. We do not use analytics cookies or
            fingerprinting. Security counters normally expire after ten minutes.
            Login-attempt records are retained for 30 days, submission metadata
            for up to 24 hours and aggregate activity for 24 months. Audit
            records are retained for at least 24 months. A scheduled operator
            cleanup enforces configured retention; launch operations must
            confirm it is scheduled. Financial-record retention and lawful
            exceptions require review.
          </p>
          <h2>Requests and launch jurisdiction</h2>
          <p>
            Before launch, the operator must publish its legal identity, valid
            privacy contact, applicable rights/request process, lawful basis or
            consent notices, child-data handling and any required cross-border
            safeguards. For an India launch, counsel must review applicability
            and commencement of the Digital Personal Data Protection Act, 2023
            and the relevant rules. These items are unresolved launch
            obligations, not completed compliance claims.
          </p>
        </>
      ) : (
        <>
          <h2>Genuine experiences only</h2>
          <p>
            Use the service only to express your own genuine customer
            experience. Do not fabricate a visit, impersonate another person,
            include another person’s private details or offer/seek incentives
            for a review. Every rating receives the same drafting flow.
          </p>
          <h2>Suggestions and publishing</h2>
          <p>
            AI-generated text may be inaccurate or unsuitable. Review and edit
            every suggestion so it reflects your experience. You decide whether
            to copy and publish it yourself on Google, subject to Google’s terms
            and policies. We do not guarantee posting, text prefilling, more
            reviews, higher ratings or search rankings.
          </p>
          <h2>Business onboarding and plans</h2>
          <p>
            Our team onboards businesses manually and confirms plan terms and
            payment arrangements directly. There is no online payment gateway or
            automatic renewal in V1. Business drafting may be unavailable while
            suspended, outside subscription validity, after limits are reached
            or during outages.
          </p>
          <h2>Terms requiring legal completion</h2>
          <p>
            Before launch, qualified counsel and the operator must confirm legal
            entity/contact details, jurisdiction, dispute process, business
            contracting, taxes/refunds/cancellation, appropriate liability
            terms, intellectual-property permissions, acceptable use and
            applicable consumer/privacy obligations. This page is an internal
            scaffold until that review is completed.
          </p>
        </>
      )}
      <Link to="/">← Back to the website</Link>
    </main>
  );
}
