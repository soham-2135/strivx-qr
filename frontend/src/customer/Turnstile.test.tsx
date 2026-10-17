import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import DraftFlow from "./DraftFlow";

afterEach(() => {
  vi.unstubAllGlobals();
  delete window.turnstile;
});
it("requires a widget token and sends it with the submission", async () => {
  let callback: (token: string) => void = () => {};
  window.turnstile = {
    render: vi.fn((_element, options) => {
      callback = options.callback as (token: string) => void;
      return "widget";
    }),
    reset: vi.fn(),
    remove: vi.fn(),
  };
  const fetcher = vi.fn().mockRejectedValue(new TypeError("offline"));
  vi.stubGlobal("fetch", fetcher);
  render(
    <DraftFlow
      slug="drafts2345"
      business={{
        name: "Fixture",
        category: "Sector",
        topics: [],
        language: "en",
        accent_colour: "#11665b",
        logo_url: null,
        google_review_url: "https://g.page/r/Test/review",
        turnstile: { enabled: true, site_key: "test-site" },
      }}
    />,
  );
  fireEvent.click(screen.getByRole("radio", { name: "1 star" }));
  expect(screen.getByRole("button", { name: /Generate three/ })).toBeDisabled();
  fireEvent.click(screen.getByRole("radio", { name: "2 stars" }));
  act(() => callback("verified-token"));
  await waitFor(() =>
    expect(
      screen.getByRole("button", { name: /Generate three/ }),
    ).toBeEnabled(),
  );
  fireEvent.click(screen.getByRole("button", { name: /Generate three/ }));
  await waitFor(() => expect(fetcher).toHaveBeenCalledOnce());
  expect(JSON.parse(fetcher.mock.calls[0][1].body).turnstile_token).toBe(
    "verified-token",
  );
  await screen.findByRole("alert");
  expect(window.turnstile.reset).toHaveBeenCalled();
});
