import { useEffect, useRef, useState, type FormEvent } from "react";
import { api, ApiError, message } from "../api";
import { Alert } from "../ui";
import type { PublicBusiness } from "./Customer";
import Turnstile from "./Turnstile";

interface Draft {
  style: string;
  text: string;
}
interface Result {
  drafts: Draft[];
  development_provider: boolean;
}
export default function DraftFlow({
  business,
  slug,
}: {
  business: PublicBusiness;
  slug: string;
}) {
  const [rating, setRating] = useState<number | null>(null);
  const [topics, setTopics] = useState<string[]>([]);
  const [notes, setNotes] = useState("");
  const [name, setName] = useState("");
  const [website, setWebsite] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [selected, setSelected] = useState(0);
  const [copied, setCopied] = useState("");
  const [fallback, setFallback] = useState(false);
  const [wait, setWait] = useState(0);
  const [token, setToken] = useState("");
  const [challengeReset, setChallengeReset] = useState(0);
  const [challengeRequested, setChallengeRequested] = useState(false);
  const challengeEnabled =
    (business.turnstile?.enabled ?? false) &&
    ((business.turnstile?.required ?? true) || challengeRequested);
  const controller = useRef<AbortController | null>(null);
  const request = useRef<{ key: string; body: string } | null>(null);
  const editors = useRef<(HTMLTextAreaElement | null)[]>([]);
  useEffect(() => {
    if (wait <= 0) return;
    const timer = setTimeout(() => setWait(wait - 1), 1000);
    return () => clearTimeout(timer);
  }, [wait]);
  useEffect(() => () => controller.current?.abort(), []);
  async function generate(fresh = false) {
    if (!rating || pending || (challengeEnabled && !token)) return;
    setError("");
    setCopied("");
    setPending(true);
    const logicalBody = JSON.stringify({
      rating,
      topics,
      notes,
      name,
      website,
    });
    if (fresh || request.current?.body !== logicalBody)
      request.current = { key: crypto.randomUUID(), body: logicalBody };
    const body = JSON.stringify({
      rating,
      topics,
      notes,
      name,
      website,
      turnstile_token: token,
    });
    controller.current = new AbortController();
    const timeout = setTimeout(() => controller.current?.abort(), 35000);
    try {
      const value = await api<Result>(`/public/r/${slug}/drafts`, {
        method: "POST",
        body,
        headers: { "Idempotency-Key": request.current!.key },
        signal: controller.current.signal,
      });
      setResult(value);
      setSelected(0);
      setFallback(false);
    } catch (cause) {
      if (cause instanceof DOMException && cause.name === "AbortError")
        setError(
          "The request was canceled or timed out. A safe retry uses the same submission key; generation may have finished on the server.",
        );
      else if (cause instanceof ApiError) {
        if (cause.code === "challenge_required") setChallengeRequested(true);
        const messages: Record<string, string> = {
          rate_limited: "Please pause before trying again.",
          challenge_required: "Complete the security check before generating.",
          challenge_failed:
            "The security check expired or could not be verified. Complete a fresh check and try again.",
          monthly_cap_reached:
            "This business has reached its monthly drafting limit.",
          global_daily_cap_reached:
            "Today’s platform drafting allowance is full or reserved by requests in progress. Try later; the daily allowance resets at 00:00 UTC.",
          business_daily_cap_reached:
            "This business’s daily drafting allowance is full or reserved by requests in progress. Try later; it resets at 00:00 UTC.",
          daily_capacity_reached:
            "Drafting has reached today’s capacity. Please try later.",
          business_unavailable:
            "Review drafting is currently unavailable for this business.",
          generation_unavailable:
            "The drafting service is temporarily unavailable. You can start a new generation.",
          generation_in_progress:
            "This submission is still processing. Wait briefly, then retry safely.",
          already_completed:
            "This submission already finished. Drafts are not retained by the server; start a new generation if you need another set.",
          generation_failed:
            "This submission finished without drafts. Start a new generation to try again.",
          idempotency_conflict:
            "This submission changed. Start a new generation.",
        };
        setError(messages[cause.code] ?? message(cause));
        setWait(Math.min(3600, cause.retryAfter));
      } else setError(message(cause));
    } finally {
      setToken("");
      setChallengeReset((value) => value + 1);
      clearTimeout(timeout);
      setPending(false);
    }
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void generate();
  }
  async function copy() {
    const value = result?.drafts[selected]?.text;
    if (!value) return;
    try {
      await navigator.clipboard.writeText(value);
      setCopied("Copied. Review it once more before posting yourself.");
      setFallback(false);
    } catch {
      setFallback(true);
      setCopied(
        "Clipboard access was blocked. Select your text, then copy it using your device.",
      );
      editors.current[selected]?.focus();
      editors.current[selected]?.select();
    }
  }
  return (
    <>
      {error && <Alert>{error}</Alert>}
      {!result ? (
        <section className="panel">
          <p className="eyebrow">STEP 1 / YOUR EXPERIENCE</p>
          <h2>What would you like to say?</h2>
          <p>
            For genuine customers. AI-generated suggestions should reflect your
            own real experience. You will edit and publish yourself on Google.
          </p>
          <form onSubmit={submit}>
            <fieldset disabled={pending}>
              <legend>
                Your rating <span aria-hidden="true">*</span>
              </legend>
              <div className="rating">
                {[1, 2, 3, 4, 5].map((value) => (
                  <label
                    className={rating === value ? "chosen" : ""}
                    key={value}
                  >
                    <input
                      type="radio"
                      name="rating"
                      value={value}
                      checked={rating === value}
                      onChange={() => setRating(value)}
                      required
                    />
                    <span aria-hidden="true">{value} ★</span>
                    <span className="sr-only">
                      {value} {value === 1 ? "star" : "stars"}
                    </span>
                  </label>
                ))}
              </div>
            </fieldset>
            <fieldset disabled={pending}>
              <legend>
                Topics <small>(optional)</small>
              </legend>
              <div className="topic-chips">
                {business.topics.map((topic) => (
                  <label
                    key={topic}
                    className={topics.includes(topic) ? "chosen" : ""}
                  >
                    <input
                      type="checkbox"
                      checked={topics.includes(topic)}
                      onChange={() =>
                        setTopics((current) =>
                          current.includes(topic)
                            ? current.filter((value) => value !== topic)
                            : [...current, topic],
                        )
                      }
                    />
                    {topic}
                  </label>
                ))}
              </div>
            </fieldset>
            <label>
              Name <small>(optional; not included in drafts)</small>
              <input
                value={name}
                onChange={(event) => setName(event.target.value)}
                maxLength={60}
                disabled={pending}
                autoComplete="off"
              />
            </label>
            <label>
              Anything you’d like to mention? <small>(optional)</small>
              <textarea
                value={notes}
                onChange={(event) => setNotes(event.target.value)}
                rows={4}
                maxLength={500}
                disabled={pending}
                aria-describedby="notes-help notes-count"
              />
              <small id="notes-help">
                Use only your real experience. Please leave out contact details
                and other people’s personal information.
              </small>
              <small id="notes-count">{notes.length}/500 characters</small>
            </label>
            <div className="honeypot" aria-hidden="true">
              <label>
                Website
                <input
                  name="website"
                  value={website}
                  onChange={(event) => setWebsite(event.target.value)}
                  tabIndex={-1}
                  autoComplete="off"
                />
              </label>
            </div>
            {challengeEnabled && (
              <Turnstile
                siteKey={business.turnstile!.site_key}
                onToken={setToken}
                reset={challengeReset}
              />
            )}
            <button
              disabled={
                pending || !rating || wait > 0 || (challengeEnabled && !token)
              }
            >
              {pending
                ? "Writing three suggestions…"
                : wait > 0
                  ? `Try again in ${wait}s`
                  : error
                    ? "Retry safely"
                    : "Generate three drafts →"}
            </button>
            {pending && (
              <button
                type="button"
                className="secondary"
                onClick={() => controller.current?.abort()}
              >
                Cancel
              </button>
            )}
            {error && !pending && (
              <button
                type="button"
                className="secondary"
                disabled={wait > 0 || (challengeEnabled && !token)}
                onClick={() => void generate(true)}
              >
                Start a new generation
              </button>
            )}
          </form>
        </section>
      ) : (
        <section className="draft-section">
          <p className="eyebrow">STEP 2 / MAKE IT YOURS</p>
          <h2>
            Three starting points.
            <br />
            One honest review.
          </h2>
          <p>
            Review and edit this so it reflects your experience. You’ll post it
            yourself on Google.
          </p>
          {result.development_provider && (
            <Alert>
              Development test provider: these are test suggestions. Do not
              publish them.
            </Alert>
          )}
          <div className="drafts">
            {result.drafts.map((draft, index) => (
              <article
                className={`panel draft-card ${selected === index ? "preferred" : ""}`}
                key={index}
              >
                <label className="check">
                  <input
                    type="radio"
                    name="preferred"
                    checked={selected === index}
                    onChange={() => {
                      setSelected(index);
                      setCopied("");
                    }}
                  />
                  Draft {index + 1} · {draft.style}
                </label>
                <label className="sr-only" htmlFor={`draft-${index}`}>
                  Edit draft {index + 1}
                </label>
                <textarea
                  id={`draft-${index}`}
                  ref={(element) => {
                    editors.current[index] = element;
                  }}
                  rows={6}
                  maxLength={1800}
                  value={draft.text}
                  onChange={(event) => {
                    setResult({
                      ...result,
                      drafts: result.drafts.map((value, position) =>
                        position === index
                          ? { ...value, text: event.target.value }
                          : value,
                      ),
                    });
                    setCopied("");
                  }}
                />
                <small>{draft.text.length}/1800 characters</small>
              </article>
            ))}
          </div>
          <div className="panel">
            <h3>Your words are ready when you are.</h3>
            {challengeEnabled && (
              <Turnstile
                siteKey={business.turnstile!.site_key}
                onToken={setToken}
                reset={challengeReset}
              />
            )}
            <div className="actions">
              <button
                disabled={!result.drafts[selected]?.text.trim()}
                onClick={() => void copy()}
              >
                Copy selected draft
              </button>
              {fallback && (
                <button
                  className="secondary"
                  onClick={() => {
                    editors.current[selected]?.focus();
                    editors.current[selected]?.select();
                  }}
                >
                  Select all text
                </button>
              )}
              {!result.development_provider && (
                <a
                  className="button secondary"
                  href={business.google_review_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={() => void copy()}
                >
                  Copy and continue to Google ↗
                </a>
              )}
            </div>
            {copied && <p role="status">{copied}</p>}
            <p>
              <small>
                Google may ask you to sign in. Paste your edited text and
                publish it yourself. Drafts disappear when this page is
                refreshed.
              </small>
            </p>
            <button
              className="secondary"
              disabled={pending || wait > 0 || (challengeEnabled && !token)}
              onClick={() => void generate(true)}
            >
              {pending
                ? "Writing…"
                : wait > 0
                  ? `Wait ${wait}s`
                  : "Regenerate (counts as a new generation)"}
            </button>
          </div>
        </section>
      )}
    </>
  );
}
