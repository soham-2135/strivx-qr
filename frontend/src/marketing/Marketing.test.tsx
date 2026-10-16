import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import Marketing from "./Marketing";
afterEach(() => vi.unstubAllGlobals());
function setup(plans: unknown[], path = "/") {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockImplementation(async (url: string) => ({
      ok: true,
      headers: new Headers(),
      json: async () =>
        url.endsWith("/config")
          ? {
              brand: "Configured Brand",
              contact_email: "onboarding@example.test",
              currency: "INR",
              ai_provider: "fake",
              development_provider: true,
            }
          : url.endsWith("/plans")
            ? plans
            : [],
    })),
  );
  render(
    <QueryClientProvider
      client={
        new QueryClient({ defaultOptions: { queries: { retry: false } } })
      }
    >
      <MemoryRouter initialEntries={[path]}>
        <Marketing />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}
it("hides pricing without published plans and uses configured contact", async () => {
  setup([]);
  await screen.findByRole("link", { name: "Email onboarding@example.test ↗" });
  expect(
    screen.queryByRole("heading", { name: "Simple, manually managed plans." }),
  ).not.toBeInTheDocument();
});
it("renders a published API price instead of a component constant", async () => {
  setup([
    {
      name: "API plan fixture",
      price_minor: 12345,
      currency: "INR",
      billing_period: "month",
      monthly_draft_cap: 37,
    },
  ]);
  await screen.findByRole("heading", { name: "API plan fixture" });
  expect(screen.getByText(/₹123.45/)).toBeInTheDocument();
  expect(screen.getByText(/37 generation attempts/)).toBeInTheDocument();
});
it("keeps the lawyer review gate visible on legal scaffolds", async () => {
  setup([], "/privacy");
  expect(
    screen.getByRole("heading", { name: "Privacy Policy" }),
  ).toBeInTheDocument();
  expect(screen.getByRole("note")).toHaveTextContent(
    "REQUIRES REVIEW BY A QUALIFIED LAWYER BEFORE LAUNCH",
  );
});
