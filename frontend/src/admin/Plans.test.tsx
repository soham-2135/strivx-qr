import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, expect, it, vi } from "vitest";
import Plans from "./Plans";

afterEach(() => vi.unstubAllGlobals());
it("displays stored 500 paise as five rupees and keeps input units explicit", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => ({
      ok: true,
      headers: new Headers(),
      json: async () => [
        {
          id: "test",
          name: "Fixture plan",
          price_minor: 500,
          currency: "INR",
          billing_period: "month",
          monthly_draft_cap: 100,
          published: false,
        },
      ],
    })),
  );
  render(
    <QueryClientProvider client={new QueryClient()}>
      <Plans />
    </QueryClientProvider>,
  );
  expect(await screen.findByText("₹5.00 / month")).toBeInTheDocument();
  expect(screen.getByLabelText("Price in paise (INR)")).toBeInTheDocument();
  expect(screen.queryByText("500 INR / month")).not.toBeInTheDocument();
});
