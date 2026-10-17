import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, message } from "../api";
import { Alert, ConfirmButton, Empty } from "../ui";
import type { Plan } from "./Plans";
interface Subscription {
  plan_id: string;
  status: string;
  valid_from: string;
  valid_until: string;
  grace_days: number;
}
interface Payment {
  id: string;
  amount_minor: number;
  currency: string;
  paid_at: string;
  method: string;
  status: string;
  external_reference: string;
}
export default function BillingPanel({
  id,
  superAdmin,
}: {
  id: string;
  superAdmin: boolean;
}) {
  const cache = useQueryClient();
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [pending, setPending] = useState(false);
  const [page, setPage] = useState(1);
  const plans = useQuery({
    queryKey: ["plans", 1],
    queryFn: () => api<Plan[]>("/admin/plans"),
  });
  const subscription = useQuery({
    queryKey: ["subscription", id],
    queryFn: () =>
      api<{
        subscription: Subscription | null;
        available: boolean;
        monthly_attempts: number;
        monthly_cap: number | null;
      }>(`/admin/businesses/${id}/subscription`),
  });
  const payments = useQuery({
    queryKey: ["payments", id, page],
    queryFn: () =>
      api<{ items: Payment[]; total: number }>(
        `/admin/businesses/${id}/payments?page=${page}`,
      ),
  });
  async function refresh() {
    await cache.invalidateQueries({ queryKey: ["subscription", id] });
    await cache.invalidateQueries({ queryKey: ["payments", id] });
    await cache.invalidateQueries({ queryKey: ["dashboard"] });
    setNotice("Record saved.");
  }
  async function record(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const element = event.currentTarget;
    const form = new FormData(element);
    setError("");
    setPending(true);
    try {
      await api(`/admin/businesses/${id}/payments`, {
        method: "POST",
        body: JSON.stringify({
          plan_id: form.get("plan") || null,
          amount_minor: Number(form.get("amount")),
          currency: "INR",
          paid_at: new Date(String(form.get("paid_at")) + "Z").toISOString(),
          method: form.get("method"),
          external_reference: form.get("reference"),
          notes: form.get("notes"),
        }),
      });
      element.reset();
      await refresh();
    } catch (cause) {
      setError(message(cause));
    } finally {
      setPending(false);
    }
  }
  return (
    <>
      {error && <Alert>{error}</Alert>}
      {notice && <p role="status">{notice}</p>}
      <section className="panel">
        <h2>Subscription</h2>
        {subscription.error ? (
          <Alert>{message(subscription.error)}</Alert>
        ) : subscription.isLoading ? (
          <p role="status">Loading subscription…</p>
        ) : (
          <>
            <p>
              Public drafting:{" "}
              <strong>
                {subscription.data?.available ? "Available" : "Unavailable"}
              </strong>
            </p>
            <p>
              This UTC month: {subscription.data?.monthly_attempts} /{" "}
              {subscription.data?.monthly_cap ?? "no plan"} generation attempts.
            </p>
            {superAdmin && plans.data ? (
              <SubscriptionForm
                key={JSON.stringify(subscription.data?.subscription)}
                id={id}
                plans={plans.data}
                initial={subscription.data?.subscription ?? null}
                onSaved={() => void refresh()}
              />
            ) : (
              <p>Subscription changes require a super-admin.</p>
            )}
          </>
        )}
      </section>
      <section className="panel">
        <h2>Record a payment</h2>
        <p>
          Entries start pending verification. A super-admin must verify the
          payment separately after checking it outside this app.
        </p>
        <p className="notice">
          Never enter card numbers, CVV, bank credentials or a UPI PIN.
        </p>
        <form onSubmit={(event) => void record(event)}>
          <div className="form-grid">
            <label>
              Amount in paise (INR)
              <input
                name="amount"
                type="number"
                min={1}
                max={1000000000000}
                step={1}
                required
              />
            </label>
            <label>
              Payment date and time (UTC)
              <input
                name="paid_at"
                type="datetime-local"
                defaultValue={new Date().toISOString().slice(0, 16)}
                required
              />
            </label>
            <label>
              Method
              <select name="method">
                <option value="bank">Bank transfer</option>
                <option value="upi">UPI</option>
                <option value="cash">Cash</option>
                <option value="other">Other</option>
              </select>
            </label>
            <label>
              Plan (optional)
              <select name="plan">
                <option value="">No plan reference</option>
                {plans.data?.map((plan) => (
                  <option key={plan.id} value={plan.id}>
                    {plan.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="wide">
              External reference (optional)
              <input name="reference" maxLength={100} />
            </label>
            <label className="wide">
              Internal note (optional)
              <textarea name="notes" maxLength={500} />
            </label>
          </div>
          <button disabled={pending}>
            {pending ? "Recording…" : "Record pending payment"}
          </button>
        </form>
      </section>
      <section className="panel">
        <div className="page-heading">
          <h2>Payment history</h2>
          {superAdmin && (
            <a
              className="button secondary"
              href={`/api/v1/admin/businesses/${id}/payments.csv`}
              download
            >
              Export CSV
            </a>
          )}
        </div>
        {payments.error ? (
          <Alert>{message(payments.error)}</Alert>
        ) : payments.isLoading ? (
          <p role="status">Loading payments…</p>
        ) : !payments.data?.items.length ? (
          <Empty>No recorded payments.</Empty>
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Amount (paise)</th>
                    <th>Method / reference</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {payments.data.items.map((payment) => (
                    <tr key={payment.id}>
                      <td>
                        {new Date(payment.paid_at).toLocaleString()}
                        <br />
                        <small>
                          Payment ID: <code>{payment.id}</code>
                        </small>
                      </td>
                      <td>
                        {payment.amount_minor} {payment.currency}
                      </td>
                      <td>
                        {payment.method}
                        <br />
                        {payment.external_reference}
                      </td>
                      <td>{payment.status.replaceAll("_", " ")}</td>
                      <td>
                        {superAdmin && payment.status !== "void" && (
                          <div className="actions">
                            {(payment.status === "pending_verification"
                              ? ["verify", "reject", "void"]
                              : ["void"]
                            ).map((action) => (
                              <ConfirmButton
                                key={action}
                                label={
                                  action === "verify"
                                    ? "Verify payment"
                                    : action === "reject"
                                      ? "Reject payment"
                                      : "Void payment"
                                }
                                description={
                                  action === "verify"
                                    ? "Verify only after independently confirming receipt. Subscription validity is managed separately."
                                    : "This action is audit logged. Voiding requires a reason; record a replacement to correct financial fields."
                                }
                                requireReason={action === "void"}
                                onConfirm={async (reason) => {
                                  await api(
                                    `/admin/businesses/${id}/payments/${payment.id}/${action}`,
                                    {
                                      method: "POST",
                                      body: JSON.stringify({
                                        confirmed: true,
                                        reason,
                                      }),
                                    },
                                  );
                                  await refresh();
                                }}
                              />
                            ))}
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="actions">
              <button
                className="secondary"
                disabled={page === 1}
                onClick={() => setPage(page - 1)}
              >
                Previous
              </button>
              <span>
                Page {page} · {payments.data.total} records
              </span>
              <button
                className="secondary"
                disabled={page * 20 >= payments.data.total}
                onClick={() => setPage(page + 1)}
              >
                Next
              </button>
            </div>
          </>
        )}
      </section>
    </>
  );
}
function SubscriptionForm({
  id,
  plans,
  initial,
  onSaved,
}: {
  id: string;
  plans: Plan[];
  initial: Subscription | null;
  onSaved: () => void;
}) {
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  if (!plans.length) return <Empty>Create a plan first from Plans.</Empty>;
  return (
    <form
      onSubmit={async (event) => {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        setPending(true);
        try {
          await api(`/admin/businesses/${id}/subscription`, {
            method: "PUT",
            body: JSON.stringify({
              plan_id: form.get("plan"),
              status: form.get("status"),
              valid_from: new Date(
                String(form.get("from")) + "Z",
              ).toISOString(),
              valid_until: new Date(
                String(form.get("until")) + "Z",
              ).toISOString(),
              grace_days: Number(form.get("grace")),
            }),
          });
          onSaved();
        } catch (cause) {
          setError(message(cause));
        } finally {
          setPending(false);
        }
      }}
    >
      {error && <Alert>{error}</Alert>}
      <div className="form-grid">
        <label>
          Plan
          <select name="plan" defaultValue={initial?.plan_id ?? plans[0].id}>
            {plans.map((plan) => (
              <option key={plan.id} value={plan.id}>
                {plan.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Subscription status
          <select name="status" defaultValue={initial?.status ?? "trialing"}>
            {["trialing", "active", "past_due", "expired", "cancelled"].map(
              (value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ),
            )}
          </select>
        </label>
        <label>
          Valid from (UTC)
          <input
            name="from"
            type="datetime-local"
            defaultValue={initial?.valid_from.slice(0, 16)}
            required
          />
        </label>
        <label>
          Valid until (UTC)
          <input
            name="until"
            type="datetime-local"
            defaultValue={initial?.valid_until.slice(0, 16)}
            required
          />
        </label>
        <label>
          Grace period (days)
          <input
            name="grace"
            type="number"
            min={0}
            max={30}
            step={1}
            defaultValue={initial?.grace_days ?? 0}
            required
          />
        </label>
      </div>
      <button disabled={pending}>
        {pending ? "Saving…" : "Save subscription"}
      </button>
    </form>
  );
}
