import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, message } from "../api";
import { Alert, Empty } from "../ui";
interface Summary {
  security: {
    ip_risk_configured: boolean;
    ip_risk_provider: string;
    risk_action: string;
  };
  global_today: {
    date: string;
    successful_requests: number;
    pending_requests: number;
    limit: number;
    business_daily_limit: number;
    provider_calls_reserved: number;
  };
  total_businesses: number;
  business_status: Record<string, number>;
  expired_subscriptions: number;
  businesses_by_category: { category: string; count: number }[];
  usage: Record<string, number>;
  subscription_status: Record<string, number>;
  payment_status: Record<string, number>;
}
export default function Dashboard() {
  const [days, setDays] = useState(30);
  const result = useQuery({
    queryKey: ["dashboard", days],
    queryFn: () => api<Summary>(`/admin/dashboard?days=${days}`),
  });
  return (
    <>
      <header className="page-heading">
        <div>
          <p className="eyebrow">WORKSPACE OVERVIEW</p>
          <h1>A clear view.</h1>
          <p>Actual business records and aggregate activity.</p>
        </div>
        <label>
          Date range
          <select
            value={days}
            onChange={(event) => setDays(Number(event.target.value))}
          >
            {[7, 30, 90].map((value) => (
              <option value={value} key={value}>
                Last {value} days
              </option>
            ))}
          </select>
        </label>
      </header>
      {result.isLoading ? (
        <p role="status">Loading dashboard…</p>
      ) : result.error ? (
        <Alert>{message(result.error)}</Alert>
      ) : (
        result.data && (
          <>
            <section className="panel">
              <h2>Today’s platform drafting quota</h2>
              <p>
                IP reputation:{" "}
                {result.data.security.ip_risk_configured
                  ? result.data.security.ip_risk_provider
                  : "unconfigured"}
                . Risk action: {result.data.security.risk_action}.
              </p>
              <p>
                {result.data.global_today.successful_requests} /{" "}
                {result.data.global_today.limit} successful requests ·{" "}
                {result.data.global_today.pending_requests} in progress
              </p>
              <p>
                Each request produces three drafts. Per-business daily
                allowance: {result.data.global_today.business_daily_limit}.
                Resets at 00:00 UTC ({result.data.global_today.date}). Monthly
                attempt limits still apply.
              </p>
              <small>
                Provider calls reserved for cost safety:{" "}
                {result.data.global_today.provider_calls_reserved}. This is
                separate from successful requests.
              </small>
            </section>
            <div className="metric-grid">
              {[
                ["Businesses", result.data.total_businesses],
                ["Active records", result.data.business_status.active ?? 0],
                [
                  "Suspended records",
                  result.data.business_status.suspended ?? 0,
                ],
                ["Expired subscriptions", result.data.expired_subscriptions],
                ["QR page visits", result.data.usage.visits],
                ["Generation attempts", result.data.usage.generation_attempts],
                [
                  "Successful generations",
                  result.data.usage.generation_successes,
                ],
                ["Failed generations", result.data.usage.generation_failures],
              ].map(([label, value]) => (
                <article className="panel metric" key={label}>
                  <p>{label}</p>
                  <strong>{value}</strong>
                </article>
              ))}
            </div>
            <small>
              Visits are page loads, not unique people. Business record status
              and subscription validity are separate.
            </small>
            <section className="panel">
              <h2>Businesses by sector</h2>
              {result.data.businesses_by_category.length ? (
                <dl>
                  {result.data.businesses_by_category.map((value) => (
                    <div className="data-row" key={value.category}>
                      <dt>{value.category}</dt>
                      <dd>{value.count}</dd>
                    </div>
                  ))}
                </dl>
              ) : (
                <Empty>No businesses yet.</Empty>
              )}
            </section>
            <div className="form-grid">
              {[
                ["Subscriptions", result.data.subscription_status],
                ["Payments", result.data.payment_status],
              ].map(([label, counts]) => (
                <section className="panel" key={String(label)}>
                  <h2>{String(label)}</h2>
                  {Object.entries(counts).length ? (
                    <dl>
                      {Object.entries(counts).map(([key, value]) => (
                        <div className="data-row" key={key}>
                          <dt>{key.replaceAll("_", " ")}</dt>
                          <dd>{value}</dd>
                        </div>
                      ))}
                    </dl>
                  ) : (
                    <p>No records yet.</p>
                  )}
                </section>
              ))}
            </div>
          </>
        )
      )}
    </>
  );
}
