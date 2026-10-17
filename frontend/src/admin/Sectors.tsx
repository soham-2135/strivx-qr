import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, message } from "../api";
import { Alert } from "../ui";

export default function Sectors() {
  const cache = useQueryClient();
  const categories = useQuery({
    queryKey: ["categories"],
    queryFn: () =>
      api<{ id: string; label: string; is_custom: boolean }[]>(
        "/admin/categories",
      ),
  });
  const [label, setLabel] = useState("");
  const [description, setDescription] = useState("");
  const [topics, setTopics] = useState("");
  const [attributes, setAttributes] = useState("");
  const [guidance, setGuidance] = useState("");
  const [approved, setApproved] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const lines = (value: string) =>
    value
      .split("\n")
      .map((item) => item.trim())
      .filter(Boolean);
  async function suggest() {
    setPending(true);
    setError("");
    setApproved(false);
    setNotice("");
    try {
      const result = await api<{
        topics: string[];
        attributes: string[];
        guidance: string;
        development_provider: boolean;
      }>("/admin/sectors/suggest", {
        method: "POST",
        body: JSON.stringify({ label, description }),
      });
      setTopics(result.topics.join("\n"));
      setAttributes(result.attributes.join("\n"));
      setGuidance(result.guidance);
      setNotice(
        result.development_provider
          ? "Test-provider suggestions. Review before saving in this test environment."
          : "AI suggestions loaded. Review and edit every field before approval.",
      );
    } catch (cause) {
      setError(message(cause));
    } finally {
      setPending(false);
    }
  }
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError("");
    setNotice("");
    try {
      await api("/admin/sectors", {
        method: "POST",
        body: JSON.stringify({
          label,
          description,
          topics: lines(topics),
          attributes: lines(attributes),
          guidance,
          approved,
        }),
      });
      await cache.invalidateQueries({ queryKey: ["categories"] });
      setNotice(
        "Sector saved. It is now available when creating or editing a business.",
      );
      setApproved(false);
    } catch (cause) {
      setError(message(cause));
    } finally {
      setPending(false);
    }
  }
  return (
    <>
      <h1>Sectors</h1>
      <p>
        Internal team only. The five original sectors remain available. Approved
        topics and attributes share the existing customer selection list; up to
        12 combined.
      </p>
      {error && <Alert>{error}</Alert>}
      {notice && <p role="status">{notice}</p>}
      <section className="panel">
        <h2>Create a custom sector</h2>
        <form onSubmit={(event) => void save(event)}>
          <label>
            Sector name
            <input
              value={label}
              onChange={(event) => {
                setLabel(event.target.value);
                setApproved(false);
              }}
              maxLength={100}
              required
            />
          </label>
          <label>
            Description (optional)
            <textarea
              value={description}
              onChange={(event) => {
                setDescription(event.target.value);
                setApproved(false);
              }}
              maxLength={500}
            />
          </label>
          <button
            type="button"
            disabled={pending || !label.trim()}
            onClick={() => void suggest()}
          >
            {pending ? "Working…" : "Suggest with AI"}
          </button>
          <label>
            Review topics, one per line
            <textarea
              value={topics}
              onChange={(event) => {
                setTopics(event.target.value);
                setApproved(false);
              }}
              maxLength={491}
              required
            />
          </label>
          <label>
            Selectable attributes, one per line
            <textarea
              value={attributes}
              onChange={(event) => {
                setAttributes(event.target.value);
                setApproved(false);
              }}
              maxLength={491}
            />
          </label>
          <label>
            Writing guidance
            <textarea
              value={guidance}
              onChange={(event) => {
                setGuidance(event.target.value);
                setApproved(false);
              }}
              maxLength={500}
              required
            />
          </label>
          <p>
            Keep all ratings on the same flow. Guidance must never invent
            experience, pressure positive ratings, offer review incentives or
            override safety rules.
          </p>
          <label className="check">
            <input
              type="checkbox"
              checked={approved}
              onChange={(event) => setApproved(event.target.checked)}
            />
            I reviewed and approve these settings.
          </label>
          <button
            disabled={pending || !approved || !label.trim() || !topics.trim()}
          >
            Save approved sector
          </button>
        </form>
      </section>
      <section className="panel">
        <h2>Saved sectors</h2>
        {categories.error ? (
          <Alert>{message(categories.error)}</Alert>
        ) : categories.isLoading ? (
          <p role="status">Loading sectors…</p>
        ) : (
          <ul>
            {categories.data?.map((item) => (
              <li key={item.id}>
                {item.label}
                {item.is_custom ? " (custom)" : ""}
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
