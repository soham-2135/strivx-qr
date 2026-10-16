import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, message } from "../api";
import { Alert, Empty } from "../ui";
interface Usage {
  totals: Record<string, number>;
  daily: ({ date: string } & Record<string, string | number>)[];
}
export default function UsagePanel({ id }: { id: string }) {
  const [days, setDays] = useState(30);
  const result = useQuery({
    queryKey: ["usage", id, days],
    queryFn: () => api<Usage>(`/admin/businesses/${id}/usage?days=${days}`),
  });
  return (
    <section className="panel">
      <div className="page-heading">
        <h2>Usage</h2>
        <label>
          Date range
          <select
            value={days}
            onChange={(event) => setDays(Number(event.target.value))}
          >
            {[7, 30, 90].map((value) => (
              <option key={value} value={value}>
                {value} days
              </option>
            ))}
          </select>
        </label>
      </div>
      {result.error ? (
        <Alert>{message(result.error)}</Alert>
      ) : result.isLoading ? (
        <p role="status">Loading usage…</p>
      ) : (
        result.data && (
          <>
            <div className="metric-grid">
              {Object.entries(result.data.totals).map(([label, value]) => (
                <div className="metric" key={label}>
                  <p>
                    {label === "visits"
                      ? "QR page visits"
                      : label.replaceAll("_", " ")}
                  </p>
                  <strong>{value}</strong>
                </div>
              ))}
            </div>
            {!result.data.daily.length ? (
              <Empty>No activity in this date range.</Empty>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>UTC date</th>
                      <th>Visits</th>
                      <th>Attempts</th>
                      <th>Successes</th>
                      <th>Failures</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.data.daily.map((row) => (
                      <tr key={row.date}>
                        <td>{row.date}</td>
                        <td>{row.visits}</td>
                        <td>{row.generation_attempts}</td>
                        <td>{row.generation_successes}</td>
                        <td>{row.generation_failures}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )
      )}
    </section>
  );
}
