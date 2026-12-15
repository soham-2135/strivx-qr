import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, message } from "../api";
import { Alert, Empty } from "../ui";
import { inr } from "../money";
export interface Plan {
  id: string;
  name: string;
  price_minor: number;
  currency: string;
  billing_period: string;
  monthly_draft_cap: number;
  published: boolean;
}
export default function Plans() {
  const cache = useQueryClient();
  const [page, setPage] = useState(1);
  const [edit, setEdit] = useState<Plan | null>(null);
  const result = useQuery({
    queryKey: ["plans", page],
    queryFn: () => api<Plan[]>(`/admin/plans?page=${page}`),
  });
  return (
    <>
      <h1>Plans</h1>
      <p>
        Enter prices in integer paise: ₹500 = 50,000 paise. Published plans
        appear on the website. Displayed prices are rupees.
      </p>
      <PlanForm
        key={edit?.id ?? "new"}
        initial={edit}
        onSaved={() => {
          setEdit(null);
          void cache.invalidateQueries({ queryKey: ["plans"] });
        }}
      />
      {edit && (
        <button className="secondary" onClick={() => setEdit(null)}>
          Create a different plan
        </button>
      )}
      {result.error ? (
        <Alert>{message(result.error)}</Alert>
      ) : result.isLoading ? (
        <p role="status">Loading plans…</p>
      ) : !result.data?.length ? (
        <Empty>No plans on this page.</Empty>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Price (INR)</th>
                <th>Monthly cap</th>
                <th>Published</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {result.data.map((plan) => (
                <tr key={plan.id}>
                  <td>{plan.name}</td>
                  <td>
                    {inr(plan.price_minor)} / {plan.billing_period}
                  </td>
                  <td>{plan.monthly_draft_cap}</td>
                  <td>{plan.published ? "Yes" : "No"}</td>
                  <td>
                    <button className="secondary" onClick={() => setEdit(plan)}>
                      Edit {plan.name}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="actions">
        <button
          className="secondary"
          disabled={page === 1}
          onClick={() => setPage(page - 1)}
        >
          Previous
        </button>
        <span>Page {page}</span>
        <button
          className="secondary"
          disabled={(result.data?.length ?? 0) < 100}
          onClick={() => setPage(page + 1)}
        >
          Next
        </button>
      </div>
    </>
  );
}
function PlanForm({
  initial,
  onSaved,
}: {
  initial: Plan | null;
  onSaved: () => void;
}) {
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    const element = event.currentTarget;
    const form = new FormData(element);
    try {
      await api(initial ? `/admin/plans/${initial.id}` : "/admin/plans", {
        method: initial ? "PUT" : "POST",
        body: JSON.stringify({
          name: form.get("name"),
          price_minor: Number(form.get("price")),
          currency: "INR",
          billing_period: form.get("period"),
          monthly_draft_cap: Number(form.get("cap")),
          published: form.get("published") === "on",
        }),
      });
      if (!initial) element.reset();
      onSaved();
    } catch (cause) {
      setError(message(cause));
    } finally {
      setPending(false);
    }
  }
  return (
    <section className="panel">
      <h2>{initial ? `Edit ${initial.name}` : "New plan"}</h2>
      {error && <Alert>{error}</Alert>}
      <form onSubmit={(event) => void submit(event)}>
        <div className="form-grid">
          <label>
            Name
            <input
              name="name"
              defaultValue={initial?.name}
              maxLength={100}
              required
            />
          </label>
          <label>
            Price in paise (INR)
            <input
              name="price"
              type="number"
              min={0}
              step={1}
              max={1000000000000}
              defaultValue={initial?.price_minor}
              required
            />
          </label>
          <label>
            Billing period
            <select
              name="period"
              defaultValue={initial?.billing_period ?? "month"}
            >
              <option value="month">Month</option>
              <option value="year">Year</option>
            </select>
          </label>
          <label>
            Monthly generation cap
            <input
              name="cap"
              type="number"
              min={0}
              step={1}
              max={1000000}
              defaultValue={initial?.monthly_draft_cap}
              required
            />
          </label>
          <label className="check">
            <input
              name="published"
              type="checkbox"
              defaultChecked={initial?.published}
            />
            Publish on website
          </label>
        </div>
        <button disabled={pending}>{pending ? "Saving…" : "Save plan"}</button>
      </form>
    </section>
  );
}
