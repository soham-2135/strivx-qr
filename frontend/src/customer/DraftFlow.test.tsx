import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import DraftFlow from "./DraftFlow";
const business = {
  name: "Test fixture",
  category: "Sector",
  logo_url: null,
  accent_colour: "#11665b",
  topics: ["service"],
  language: "en",
  google_review_url: "https://g.page/r/Test/review",
};
afterEach(() => vi.unstubAllGlobals());
it("starts without a rating and offers accessible stars", () => {
  render(<DraftFlow business={business} slug="drafts2345" />);
  expect(
    screen.getByRole("button", { name: /Generate three drafts/ }),
  ).toBeDisabled();
  for (const rating of screen.getAllByRole("radio"))
    expect(rating).not.toBeChecked();
  fireEvent.click(screen.getByRole("radio", { name: "1 star" }));
  expect(
    screen.getByRole("button", { name: /Generate three drafts/ }),
  ).toBeEnabled();
});
it("retries a network failure using the same idempotency key", async () => {
  const fetcher = vi.fn().mockRejectedValue(new TypeError("offline"));
  vi.stubGlobal("fetch", fetcher);
  render(<DraftFlow business={business} slug="drafts2345" />);
  fireEvent.click(screen.getByRole("radio", { name: "3 stars" }));
  fireEvent.click(
    screen.getByRole("button", { name: /Generate three drafts/ }),
  );
  await screen.findByRole("alert");
  fireEvent.click(screen.getByRole("button", { name: "Retry safely" }));
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
  expect(fetcher.mock.calls[0][1].headers.get("Idempotency-Key")).toBe(
    fetcher.mock.calls[1][1].headers.get("Idempotency-Key"),
  );
});
