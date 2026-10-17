import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, message } from "../api";
import { Alert } from "../ui";

interface Policy {
  enabled: boolean;
  credit_minor: number;
  minimum_payment_minor: number;
}
interface Referral {
  id: string;
  referrer_id: string;
  referred_id: string;
  state: string;
  credit_minor: number;
  available_credit_minor: number;
}
const money = (paise: number) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(
    paise / 100,
  );

export default function Referrals() {
  const cache = useQueryClient();
  const [page, setPage] = useState(1);
  const [codePage, setCodePage] = useState(1);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [pending, setPending] = useState(false);
  const policy = useQuery({
    queryKey: ["referrals", "policy"],
    queryFn: () => api<{ policy: Policy | null }>("/admin/referrals/policy"),
  });
  const codes = useQuery({
    queryKey: ["referrals", "codes", codePage],
    queryFn: () =>
      api<{ id: string; business_id: string; code: string; link: string }[]>(
        `/admin/referrals/codes?page=${codePage}`,
      ),
  });
  const referrals = useQuery({
    queryKey: ["referrals", page],
    queryFn: () =>
      api<{ items: Referral[]; total: number }>(
        `/admin/referrals?page=${page}`,
      ),
  });
  async function submit(
    event: FormEvent<HTMLFormElement>,
    path: string,
    convert: (form: FormData) => object,
    method = "POST",
  ) {
    event.preventDefault();
    setPending(true);
    setError("");
    setNotice("");
    const form = new FormData(event.currentTarget);
    try {
      await api(`/admin/referrals${path}`, {
        method,
        body: JSON.stringify(convert(form)),
      });
      await cache.invalidateQueries({ queryKey: ["referrals"] });
      setNotice("Saved. Check the recorded status below.");
    } catch (cause) {
      setError(message(cause));
    } finally {
      setPending(false);
    }
  }
  const loadError = policy.error || codes.error || referrals.error;
  return (
    <>
      <h1>Business referrals</h1>
      <p>
        Super-admin pilot. Rewards concern business subscriptions only. Never
        offer customers rewards for Google reviews or ratings. Confirm distinct
        businesses and genuine payment outside this app.
      </p>
      {error && <Alert>{error}</Alert>}
      {loadError && <Alert>{message(loadError)}</Alert>}
      {notice && <p role="status">{notice}</p>}
      {policy.isLoading ? (
        <p role="status">Loading policy…</p>
      ) : (
        policy.data && (
          <section className="panel">
            <h2>Pilot policy</h2>
            <p>
              {policy.data.policy?.enabled ? "Enabled" : "Disabled"}.
              Attribution stores a snapshot of these amounts. All amounts
              entered in paise: ₹100 = 10,000 paise. Suggested trial credit
              ₹100–₹150; choose your own policy.
            </p>
            <form
              key={JSON.stringify(policy.data)}
              onSubmit={(e) =>
                void submit(
                  e,
                  "/policy",
                  (f) => ({
                    enabled: f.get("enabled") === "on",
                    credit_minor: Number(f.get("credit_minor")),
                    minimum_payment_minor: Number(
                      f.get("minimum_payment_minor"),
                    ),
                  }),
                  "PUT",
                )
              }
            >
              <label className="check">
                <input
                  type="checkbox"
                  name="enabled"
                  defaultChecked={policy.data.policy?.enabled ?? false}
                />
                Enable pilot
              </label>
              <label>
                Credit in paise
                <input
                  type="number"
                  name="credit_minor"
                  min="1"
                  max="100000000"
                  required
                  defaultValue={policy.data.policy?.credit_minor ?? ""}
                />
              </label>
              <label>
                Minimum qualifying payment in paise
                <input
                  type="number"
                  name="minimum_payment_minor"
                  min="1"
                  max="1000000000000"
                  required
                  defaultValue={policy.data.policy?.minimum_payment_minor ?? ""}
                />
              </label>
              <button disabled={pending}>Save pilot policy</button>
            </form>
          </section>
        )
      )}
      <section className="panel">
        <h2>Referral codes</h2>
        <form
          onSubmit={(e) =>
            void submit(e, "/codes", (f) => ({
              business_id: f.get("business_id"),
            }))
          }
        >
          <BusinessPicker name="business_id" label="Referring subscriber" />
          <button disabled={pending || !policy.data?.policy?.enabled}>
            Issue or retrieve code
          </button>
        </form>
        {codes.data?.map((row) => (
          <p key={row.id}>
            <Link to={`/admin/businesses/${row.business_id}`}>Referrer</Link> ·{" "}
            <code>{row.code}</code> ·{" "}
            <a href={row.link} target="_blank" rel="noreferrer">
              Open referral link ↗
            </a>
            <br />
            <small>{row.link}</small>
          </p>
        ))}
        <div className="actions">
          <button
            disabled={codePage === 1}
            onClick={() => setCodePage(codePage - 1)}
          >
            Previous codes
          </button>
          <span>Page {codePage}</span>
          <button
            disabled={(codes.data?.length ?? 0) < 50}
            onClick={() => setCodePage(codePage + 1)}
          >
            Next codes
          </button>
        </div>
      </section>
      <section className="panel">
        <h2>Attribute new onboarding</h2>
        <p>
          Record attribution before the new business pays. Payment must later be
          verified, meet the policy minimum and carry a unique external receipt
          reference. Both businesses must have active subscriptions when
          granting.
        </p>
        <form
          onSubmit={(e) =>
            void submit(e, "/attribute", (f) => ({
              code: f.get("code"),
              referred_id: f.get("referred_id"),
              distinct_businesses_confirmed: f.get("distinct") === "on",
              identity_check: f.get("identity_check"),
            }))
          }
        >
          <label>
            Referral code
            <input
              name="code"
              required
              minLength={12}
              maxLength={24}
              pattern="[A-Za-z0-9_-]+"
            />
          </label>
          <BusinessPicker name="referred_id" label="New referred business" />
          <label>
            Identity check reference (no sensitive documents)
            <input
              name="identity_check"
              required
              minLength={10}
              maxLength={300}
            />
          </label>
          <label className="check">
            <input type="checkbox" name="distinct" required />I checked these
            are distinct businesses with a genuine referral.
          </label>
          <button disabled={pending || !policy.data?.policy?.enabled}>
            Record attribution
          </button>
        </form>
      </section>
      <h2>Recorded referrals</h2>
      {referrals.isLoading && <p role="status">Loading referrals…</p>}
      {referrals.data?.items.length === 0 && <p>No referrals recorded.</p>}
      {referrals.data?.items.map((row) => (
        <section className="panel" key={row.id}>
          <p>
            <Link to={`/admin/businesses/${row.referrer_id}`}>Referrer</Link> →{" "}
            <Link to={`/admin/businesses/${row.referred_id}`}>
              Referred business
            </Link>
          </p>
          <p>
            Status: <strong>{row.state}</strong> · Reward{" "}
            {money(row.credit_minor)} · Available credit{" "}
            {money(row.available_credit_minor)}
          </p>
          {row.available_credit_minor < 0 && (
            <Alert>
              Credit was applied before reversal. Recover or offset it manually
              and retain the billing reference.
            </Alert>
          )}
          {row.state === "attributed" && (
            <form
              onSubmit={(e) =>
                void submit(e, `/${row.id}/grant`, (f) => ({
                  payment_id: f.get("payment_id"),
                  confirmed: f.get("confirmed") === "on",
                }))
              }
            >
              <label>
                Verified payment ID
                <input name="payment_id" required pattern="[0-9a-fA-F-]{36}" />
              </label>
              <p>Copy the payment ID from this business’s payment history.</p>
              <label className="check">
                <input type="checkbox" name="confirmed" required />I verified
                eligibility and the genuine external receipt.
              </label>
              <button disabled={pending || !policy.data?.policy?.enabled}>
                Grant subscription credit
              </button>
            </form>
          )}
          {["attributed", "granted", "applied"].includes(row.state) && (
            <form
              onSubmit={(e) =>
                void submit(
                  e,
                  `/${row.id}/${new FormData(e.currentTarget).get("action")}`,
                  (f) => ({
                    reference: f.get("reference"),
                    confirmed: f.get("confirmed") === "on",
                  }),
                )
              }
            >
              <label>
                Action
                <select name="action">
                  <option value="cancel">Cancel or reverse reward</option>
                  {row.state === "granted" && (
                    <option value="apply">
                      Confirm credit applied manually to billing
                    </option>
                  )}
                </select>
              </label>
              <label>
                Reason / external billing reference
                <input
                  name="reference"
                  minLength={10}
                  maxLength={300}
                  required
                />
              </label>
              <label className="check">
                <input type="checkbox" name="confirmed" required />I confirm
                this action. Applying records an external credit already issued;
                it does not change a subscription or payment.
              </label>
              <button disabled={pending}>Record action</button>
            </form>
          )}
        </section>
      ))}
      <div className="actions">
        <button disabled={page === 1} onClick={() => setPage(page - 1)}>
          Previous referrals
        </button>
        <span>Page {page}</span>
        <button
          disabled={page * 50 >= (referrals.data?.total ?? 0)}
          onClick={() => setPage(page + 1)}
        >
          Next referrals
        </button>
      </div>
    </>
  );
}

function BusinessPicker({ name, label }: { name: string; label: string }) {
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const result = useQuery({
    queryKey: ["referral-business-picker", search, page],
    queryFn: () =>
      api<{ items: { id: string; name: string }[]; total: number }>(
        `/admin/businesses?search=${encodeURIComponent(search)}&page=${page}`,
      ),
  });
  return (
    <fieldset>
      <legend>{label}</legend>
      <label>
        Search businesses
        <input
          value={search}
          maxLength={100}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
        />
      </label>
      {result.error && <Alert>{message(result.error)}</Alert>}
      <select
        aria-label={label}
        name={name}
        required
        key={`${search}-${page}`}
        defaultValue=""
      >
        <option value="">Choose business</option>
        {result.data?.items.map((row) => (
          <option key={row.id} value={row.id}>
            {row.name}
          </option>
        ))}
      </select>
      <div className="actions">
        <button
          type="button"
          disabled={page === 1}
          onClick={() => setPage(page - 1)}
        >
          Earlier businesses
        </button>
        <span>Page {page}</span>
        <button
          type="button"
          disabled={page * 20 >= (result.data?.total ?? 0)}
          onClick={() => setPage(page + 1)}
        >
          More businesses
        </button>
      </div>
    </fieldset>
  );
}
