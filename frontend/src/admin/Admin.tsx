import { useEffect, useState, type FormEvent } from "react";
import QRPanel from "./QRPanel";
import Dashboard from "./Dashboard";
import Plans from "./Plans";
import BillingPanel from "./BillingPanel";
import UsagePanel from "./UsagePanel";
import Sectors from "./Sectors";
import Referrals from "./Referrals";
import { Link, Route, Routes, useNavigate, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, message, setCSRF } from "../api";
import { Alert, ConfirmButton, Empty } from "../ui";

interface Identity {
  email: string;
  role: "admin" | "super_admin";
  authenticated: boolean;
  enrollment_required: boolean;
  csrf_token: string;
}
export interface Category {
  id: string;
  label: string;
  topics: string[];
}
export interface Business {
  id: string;
  public_slug: string;
  name: string;
  category_id: string;
  google_review_url: string;
  google_url_verified: boolean;
  topics: string[];
  accent_colour: string;
  language: string;
  status: string;
  archived_at: string | null;
}

export default function Admin() {
  const cache = useQueryClient();
  const [error, setError] = useState("");
  const [secret, setSecret] = useState("");
  const [pending, setPending] = useState(false);
  const current = useQuery({
    queryKey: ["identity"],
    queryFn: async () => {
      const value = await api<Identity>("/auth/me");
      setCSRF(value.csrf_token);
      return value;
    },
  });
  const identity = current.data;
  async function authenticate(
    event: FormEvent<HTMLFormElement>,
    code: boolean,
  ) {
    event.preventDefault();
    setError("");
    setPending(true);
    const form = new FormData(event.currentTarget);
    try {
      const result = await api<Identity>(
        code ? "/auth/totp/verify" : "/auth/login",
        {
          method: "POST",
          body: JSON.stringify(
            code
              ? { code: form.get("code") }
              : { email: form.get("email"), password: form.get("password") },
          ),
        },
      );
      setCSRF(result.csrf_token);
      cache.setQueryData(["identity"], result);
      setSecret("");
    } catch (cause) {
      setError(message(cause));
    } finally {
      setPending(false);
    }
  }
  if (current.isLoading)
    return (
      <main className="container" role="status">
        Loading session…
      </main>
    );
  if (!identity?.authenticated)
    return (
      <main className="auth-card">
        <Link to="/" className="wordmark">
          strivx<span aria-hidden="true">↗</span>
        </Link>
        <p className="eyebrow">INTERNAL WORKSPACE</p>
        <h1>{identity ? "One more step." : "Welcome back."}</h1>
        <p>
          {identity
            ? "Verify your authenticator to access administration."
            : "Sign in with your team account."}
        </p>
        {error && <Alert>{error}</Alert>}
        {!identity ? (
          <form onSubmit={(event) => void authenticate(event, false)}>
            <label>
              Email
              <input
                name="email"
                type="email"
                autoComplete="username"
                maxLength={254}
                required
              />
            </label>
            <label>
              Password
              <input
                name="password"
                type="password"
                autoComplete="current-password"
                maxLength={128}
                required
              />
            </label>
            <button disabled={pending}>
              {pending ? "Checking…" : "Continue securely"}
            </button>
          </form>
        ) : (
          <>
            {identity.enrollment_required && (
              <section>
                <p>Set up an authenticator before your first sign-in.</p>
                <button
                  disabled={pending}
                  onClick={async () => {
                    setPending(true);
                    try {
                      const result = await api<{ secret: string }>(
                        "/auth/totp/setup",
                        { method: "POST" },
                      );
                      setSecret(result.secret);
                    } catch (cause) {
                      setError(message(cause));
                    } finally {
                      setPending(false);
                    }
                  }}
                >
                  Get setup key
                </button>
                {secret && (
                  <p>
                    Add this private key to your authenticator:{" "}
                    <code className="setup-key">{secret}</code>
                  </p>
                )}
              </section>
            )}
            <form onSubmit={(event) => void authenticate(event, true)}>
              <label>
                Six-digit authenticator code
                <input
                  name="code"
                  inputMode="numeric"
                  pattern="[0-9]{6}"
                  autoComplete="one-time-code"
                  required
                  maxLength={6}
                />
              </label>
              <button disabled={pending}>
                {pending ? "Verifying…" : "Verify and sign in"}
              </button>
            </form>
          </>
        )}
      </main>
    );
  return (
    <div className="admin-layout">
      <aside>
        <Link to="/" className="wordmark">
          strivx<span aria-hidden="true">↗</span>
        </Link>
        <p className="eyebrow">TEAM WORKSPACE</p>
        <nav aria-label="Administration">
          <Link to="/admin">Overview</Link>
          <Link to="/admin/businesses">Businesses</Link>
          <Link to="/admin/sectors">Sectors</Link>
          {identity.role === "super_admin" && (
            <Link to="/admin/referrals">Referrals</Link>
          )}
          {identity.role === "super_admin" && (
            <Link to="/admin/plans">Plans</Link>
          )}
          {identity.role === "super_admin" && (
            <Link to="/admin/users">Team accounts</Link>
          )}
        </nav>
        <div className="account">
          <p>
            {identity.email}
            <br />
            <small>{identity.role.replace("_", " ")}</small>
          </p>
          <button
            className="secondary"
            onClick={async () => {
              try {
                await api("/auth/logout", { method: "POST" });
                cache.clear();
                setCSRF("");
              } catch (cause) {
                setError(message(cause));
              }
            }}
          >
            Sign out
          </button>
        </div>
      </aside>
      <main className="admin-main">
        {error && <Alert>{error}</Alert>}
        <Routes>
          <Route index element={<Dashboard />} />
          <Route path="businesses" element={<Businesses />} />
          <Route path="sectors" element={<Sectors />} />
          {identity.role === "super_admin" && (
            <Route path="referrals" element={<Referrals />} />
          )}
          <Route path="plans" element={<Plans />} />
          <Route path="new" element={<BusinessEditor />} />
          <Route
            path="businesses/:id"
            element={
              <BusinessDetail superAdmin={identity.role === "super_admin"} />
            }
          />
          <Route path="users" element={<Users />} />
          <Route
            path="*"
            element={
              <Empty>
                Page not found. <Link to="/admin">Back to businesses</Link>
              </Empty>
            }
          />
        </Routes>
      </main>
    </div>
  );
}

function Businesses() {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [category, setCategory] = useState("");
  const [subscriptionStatus, setSubscriptionStatus] = useState("");
  const [sort, setSort] = useState("created_at");
  const [page, setPage] = useState(1);
  const categories = useQuery({
    queryKey: ["categories"],
    queryFn: () => api<Category[]>("/admin/categories"),
  });
  const result = useQuery({
    queryKey: [
      "businesses",
      search,
      status,
      category,
      subscriptionStatus,
      sort,
      page,
    ],
    queryFn: () =>
      api<{ items: Business[]; total: number }>(
        `/admin/businesses?${new URLSearchParams({ search, sort, page: String(page), ...(status ? { status } : {}), ...(category ? { category } : {}), ...(subscriptionStatus ? { subscription_status: subscriptionStatus } : {}) })}`,
      ),
  });
  return (
    <>
      <header className="page-heading">
        <div>
          <p className="eyebrow">YOUR DIRECTORY</p>
          <h1>Businesses</h1>
          <p>Manage destinations, topics and availability.</p>
        </div>
        <Link className="button" to="/admin/new">
          Add business +
        </Link>
      </header>
      <div className="filters">
        <label>
          Subscription record status
          <select
            value={subscriptionStatus}
            onChange={(event) => {
              setSubscriptionStatus(event.target.value);
              setPage(1);
            }}
          >
            <option value="">All</option>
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
          Search
          <input
            value={search}
            maxLength={100}
            onChange={(event) => {
              setSearch(event.target.value);
              setPage(1);
            }}
            placeholder="Name or QR slug"
          />
        </label>
        <label>
          Status
          <select
            value={status}
            onChange={(event) => {
              setStatus(event.target.value);
              setPage(1);
            }}
          >
            {["", "active", "inactive", "suspended", "archived"].map(
              (value) => (
                <option key={value} value={value}>
                  {value || "All current"}
                </option>
              ),
            )}
          </select>
        </label>
        <label>
          Sector
          <select
            value={category}
            onChange={(event) => {
              setCategory(event.target.value);
              setPage(1);
            }}
          >
            <option value="">All sectors</option>
            {categories.data?.map((item) => (
              <option key={item.id} value={item.id}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Sort
          <select
            value={sort}
            onChange={(event) => setSort(event.target.value)}
          >
            <option value="created_at">Newest first</option>
            <option value="name">Name</option>
          </select>
        </label>
      </div>
      {result.isLoading ? (
        <p role="status">Loading businesses…</p>
      ) : result.error ? (
        <Alert>{message(result.error)}</Alert>
      ) : !result.data?.items.length ? (
        <Empty>
          No businesses match this view. Create your first business to get
          started.
        </Empty>
      ) : (
        <>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Business</th>
                  <th>QR slug</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {result.data.items.map((item) => (
                  <tr key={item.id}>
                    <td>{item.name}</td>
                    <td>
                      <code>{item.public_slug}</code>
                    </td>
                    <td>
                      <span className="badge">
                        {item.archived_at ? "Archived" : item.status}
                      </span>
                    </td>
                    <td>
                      <Link to={`/admin/businesses/${item.id}`}>Manage →</Link>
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
              Page {page} · {result.data.total} businesses
            </span>
            <button
              className="secondary"
              disabled={page * 20 >= result.data.total}
              onClick={() => setPage(page + 1)}
            >
              Next
            </button>
          </div>
        </>
      )}
    </>
  );
}

export function BusinessEditor({
  initial,
  onSaved,
}: {
  initial?: Business;
  onSaved?: () => void;
}) {
  const navigate = useNavigate();
  const cache = useQueryClient();
  const categories = useQuery({
    queryKey: ["categories"],
    queryFn: () => api<Category[]>("/admin/categories"),
  });
  const [category, setCategory] = useState(initial?.category_id ?? "");
  const [topics, setTopics] = useState(initial?.topics.join("\n") ?? "");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  useEffect(() => {
    if (!initial && !category && categories.data?.length) {
      setCategory(categories.data[0].id);
      setTopics(categories.data[0].topics.join("\n"));
    }
  }, [categories.data, category, initial]);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError("");
    const form = new FormData(event.currentTarget);
    try {
      const result = await api<Business>(
        initial ? `/admin/businesses/${initial.id}` : "/admin/businesses",
        {
          method: initial ? "PUT" : "POST",
          body: JSON.stringify({
            name: form.get("name"),
            category_id: category,
            google_review_url: form.get("url"),
            google_url_verified: form.get("verified") === "on",
            topics: topics
              .split("\n")
              .map((value) => value.trim())
              .filter(Boolean),
            accent_colour: form.get("accent"),
            language: form.get("language"),
            status: initial?.status ?? "inactive",
          }),
        },
      );
      await cache.invalidateQueries({ queryKey: ["businesses"] });
      if (onSaved) onSaved();
      else navigate(`/admin/businesses/${result.id}`);
    } catch (cause) {
      setError(message(cause));
    } finally {
      setPending(false);
    }
  }
  return (
    <section className="panel">
      <h2>{initial ? "Business settings" : "Add a business"}</h2>
      <p>
        Start inactive. Confirm the destination and set a subscription before
        activation.
      </p>
      {error && <Alert>{error}</Alert>}
      {categories.error && <Alert>{message(categories.error)}</Alert>}
      <form onSubmit={(event) => void submit(event)}>
        <div className="form-grid">
          <label>
            Business name
            <input
              name="name"
              defaultValue={initial?.name}
              required
              maxLength={100}
            />
          </label>
          <label>
            Sector
            <select
              value={category}
              required
              onChange={(event) => {
                setCategory(event.target.value);
                setTopics(
                  categories.data
                    ?.find((item) => item.id === event.target.value)
                    ?.topics.join("\n") ?? "",
                );
              }}
            >
              <option value="" disabled>
                Choose sector
              </option>
              {categories.data?.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>
          <label className="wide">
            Google review URL
            <input
              name="url"
              type="url"
              defaultValue={initial?.google_review_url}
              required
              maxLength={2048}
              placeholder="Paste the review link from Google Business Profile"
            />
          </label>
          <label className="check wide">
            <input
              name="verified"
              type="checkbox"
              defaultChecked={initial?.google_url_verified}
            />
            I opened the link and verified the correct business. A changed URL
            clears verification: save, then verify again.
          </label>
          <label>
            Accent colour
            <input
              name="accent"
              type="color"
              defaultValue={initial?.accent_colour ?? "#11665b"}
            />
          </label>
          <label>
            Default language
            <input
              name="language"
              defaultValue={initial?.language ?? "en"}
              maxLength={12}
              pattern="[a-z]{2,3}(-[A-Z]{2})?"
              required
            />
          </label>
          <label className="wide">
            Topics — optional, one per line, up to 12
            <textarea
              value={topics}
              onChange={(event) => setTopics(event.target.value)}
              rows={7}
              maxLength={491}
            />
            <small>
              Edit or move lines to rename and reorder topics. Each topic: up to
              40 characters.
            </small>
          </label>
        </div>
        <button disabled={pending || !category}>
          {pending ? "Saving…" : "Save business"}
        </button>
      </form>
    </section>
  );
}

function BusinessDetail({ superAdmin }: { superAdmin: boolean }) {
  const { id } = useParams();
  const cache = useQueryClient();
  const [tab, setTab] = useState("Overview");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const result = useQuery({
    queryKey: ["business", id],
    queryFn: () => api<Business>(`/admin/businesses/${id}`),
  });
  const audit = useQuery({
    queryKey: ["audit", id],
    queryFn: () =>
      api<{ id: string; action: string; created_at: string }[]>(
        `/admin/businesses/${id}/audit`,
      ),
    enabled: tab === "Audit",
  });
  async function refresh() {
    await cache.invalidateQueries({ queryKey: ["business", id] });
    await cache.invalidateQueries({ queryKey: ["businesses"] });
    setNotice("Changes saved.");
  }
  if (result.isLoading) return <p role="status">Loading business…</p>;
  if (result.error) return <Alert>{message(result.error)}</Alert>;
  const business = result.data;
  if (!business) return null;
  return (
    <>
      <Link to="/admin/businesses">← All businesses</Link>
      <header className="page-heading">
        <div>
          <p className="eyebrow">BUSINESS PROFILE</p>
          <h1>{business.name}</h1>
          <code>{business.public_slug}</code>
        </div>
        <span className="badge">
          {business.archived_at ? "Archived" : business.status}
        </span>
      </header>
      {error && <Alert>{error}</Alert>}
      {notice && <p role="status">{notice}</p>}
      <nav className="tabs" aria-label="Business sections">
        {[
          "Overview",
          "Settings",
          "Topics",
          "QR Code",
          "Usage",
          "Subscription & Payments",
          "Audit",
        ].map((value) => (
          <button
            className={tab === value ? "selected" : "secondary"}
            key={value}
            onClick={() => setTab(value)}
          >
            {value}
          </button>
        ))}
      </nav>
      {tab === "Overview" && (
        <section className="panel">
          <h2>Availability & destination</h2>
          <p>
            Google link:{" "}
            {business.google_url_verified ? "verified" : "not yet verified"}.
            Availability also requires a valid subscription.
          </p>
          <a
            className="button secondary"
            href={business.google_review_url}
            target="_blank"
            rel="noopener noreferrer"
          >
            Test Google link ↗
          </a>
          <div className="actions">
            {!business.archived_at &&
              ["active", "suspended", "inactive", "archived"]
                .filter((value) => value !== business.status)
                .map((status) => (
                  <ConfirmButton
                    key={status}
                    label={
                      status === "active"
                        ? "Activate"
                        : status === "suspended"
                          ? "Suspend"
                          : status === "archived"
                            ? "Archive"
                            : "Make inactive"
                    }
                    description="This changes customer availability immediately. Archiving cannot be undone here."
                    onConfirm={async (reason) => {
                      await api(`/admin/businesses/${id}/status`, {
                        method: "POST",
                        body: JSON.stringify({
                          status,
                          reason,
                          confirmed: true,
                        }),
                      });
                      await refresh();
                    }}
                  />
                ))}
          </div>
          <form
            onSubmit={async (event) => {
              event.preventDefault();
              const form = new FormData(event.currentTarget);
              try {
                await api(`/admin/businesses/${id}/logo`, {
                  method: "POST",
                  body: form,
                });
                await refresh();
              } catch (cause) {
                setError(message(cause));
              }
            }}
          >
            <label>
              Business logo (optional, max 1 MB)
              <input
                type="file"
                name="file"
                accept="image/png,image/jpeg,image/webp"
                required
              />
            </label>
            <button>Upload logo</button>
          </form>
        </section>
      )}
      {(tab === "Settings" || tab === "Topics") && (
        <BusinessEditor
          key={business.id + JSON.stringify(business.topics)}
          initial={business}
          onSaved={() => void refresh()}
        />
      )}{" "}
      {tab === "QR Code" && <QRPanel business={business} />}
      {tab === "Usage" && <UsagePanel id={business.id} />}
      {tab === "Subscription & Payments" && (
        <BillingPanel id={business.id} superAdmin={superAdmin} />
      )}
      {tab === "Audit" && (
        <section className="panel">
          <h2>Audit history</h2>
          {audit.error ? (
            <Alert>{message(audit.error)}</Alert>
          ) : audit.isLoading ? (
            <p role="status">Loading audit…</p>
          ) : !audit.data?.length ? (
            <Empty>No recorded changes.</Empty>
          ) : (
            <ol>
              {audit.data.map((item) => (
                <li key={item.id}>
                  <strong>{item.action}</strong> ·{" "}
                  {new Date(item.created_at).toLocaleString()}
                </li>
              ))}
            </ol>
          )}
        </section>
      )}
    </>
  );
}

function Users() {
  const cache = useQueryClient();
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const result = useQuery({
    queryKey: ["users"],
    queryFn: () =>
      api<
        {
          id: string;
          email: string;
          role: string;
          active: boolean;
          two_factor_enrolled: boolean;
        }[]
      >("/admin/users"),
  });
  return (
    <>
      <h1>Team accounts</h1>
      {error && <Alert>{error}</Alert>}
      <section className="panel">
        <h2>Create account</h2>
        <form
          onSubmit={async (event) => {
            event.preventDefault();
            const element = event.currentTarget;
            const form = new FormData(element);
            setPending(true);
            try {
              await api("/admin/users", {
                method: "POST",
                body: JSON.stringify(Object.fromEntries(form)),
              });
              element.reset();
              await cache.invalidateQueries({ queryKey: ["users"] });
            } catch (cause) {
              setError(message(cause));
            } finally {
              setPending(false);
            }
          }}
        >
          <label>
            Email
            <input name="email" type="email" required maxLength={254} />
          </label>
          <label>
            Initial password (12+ characters)
            <input
              name="password"
              type="password"
              autoComplete="new-password"
              minLength={12}
              maxLength={128}
              required
            />
          </label>
          <label>
            Role
            <select name="role">
              <option value="admin">Admin</option>
              <option value="super_admin">Super-admin</option>
            </select>
          </label>
          <button disabled={pending}>
            {pending ? "Creating…" : "Create account"}
          </button>
        </form>
      </section>
      {result.error ? (
        <Alert>{message(result.error)}</Alert>
      ) : result.isLoading ? (
        <p role="status">Loading accounts…</p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Email</th>
                <th>Role</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {result.data?.map((user) => (
                <tr key={user.id}>
                  <td>{user.email}</td>
                  <td>{user.role}</td>
                  <td>
                    {user.active ? "Active" : "Inactive"} ·{" "}
                    {user.two_factor_enrolled ? "2FA enrolled" : "2FA required"}
                  </td>
                  <td>
                    <div className="actions">
                      {["deactivate", "reset-totp"].map((action) => (
                        <ConfirmButton
                          key={action}
                          label={
                            action === "deactivate" ? "Deactivate" : "Reset 2FA"
                          }
                          description="Existing sessions will be revoked. Your own account and the last super-admin are protected."
                          onConfirm={async () => {
                            await api(`/admin/users/${user.id}/${action}`, {
                              method: "POST",
                              body: JSON.stringify({ confirmed: true }),
                            });
                            await cache.invalidateQueries({
                              queryKey: ["users"],
                            });
                          }}
                        />
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
