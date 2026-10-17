import { useEffect } from "react";
import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api, ApiError, message } from "../api";
import DraftFlow from "./DraftFlow";

export interface PublicBusiness {
  turnstile?: { enabled: boolean; site_key: string; required?: boolean };
  name: string;
  category: string;
  logo_url: string | null;
  accent_colour: string;
  topics: string[];
  language: string;
  google_review_url: string;
}
export function textColour(hex: string): string {
  const channels = [1, 3, 5]
    .map((offset) => parseInt(hex.slice(offset, offset + 2), 16) / 255)
    .map((value) =>
      value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4,
    );
  return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722 >
    0.179
    ? "#000000"
    : "#ffffff";
}
export default function Customer() {
  const { slug } = useParams();
  const business = useQuery({
    queryKey: ["public-business", slug],
    queryFn: () => api<PublicBusiness>(`/public/r/${slug}`),
    staleTime: 0,
    refetchOnWindowFocus: false,
  });
  useEffect(() => {
    document.title = business.data
      ? `${business.data.name} — Your experience`
      : "Review drafting";
  }, [business.data]);
  if (business.isLoading)
    return (
      <main className="customer" role="status">
        <p className="eyebrow">YOUR EXPERIENCE MATTERS</p>
        <h1>Getting things ready…</h1>
      </main>
    );
  if (business.error) {
    const unavailable =
      business.error instanceof ApiError && business.error.status === 410;
    const missing =
      business.error instanceof ApiError && business.error.status === 404;
    return (
      <main className="customer">
        <p className="eyebrow">STRIVX</p>
        <h1>
          {unavailable
            ? "Currently unavailable."
            : missing
              ? "Page not found."
              : "Could not load this page."}
        </h1>
        <p>
          {unavailable
            ? "Review drafting is currently unavailable for this business."
            : missing
              ? "This review page could not be found. Check the QR code and try again."
              : message(business.error)}
        </p>
        {!missing && (
          <button onClick={() => void business.refetch()}>Check again</button>
        )}
      </main>
    );
  }
  const value = business.data;
  if (!value) return null;
  return (
    <main className="customer">
      <header
        className="business-banner"
        style={{
          backgroundColor: value.accent_colour,
          color: textColour(value.accent_colour),
        }}
      >
        {value.logo_url && (
          <img src={value.logo_url} alt="" width={60} height={60} />
        )}
        <p className="eyebrow">{value.category}</p>
        <h1>{value.name}</h1>
      </header>
      <DraftFlow business={value} slug={slug!} />
      <p className="customer-footer">
        Powered by StrivX · Every rating follows the same process.
      </p>
    </main>
  );
}
