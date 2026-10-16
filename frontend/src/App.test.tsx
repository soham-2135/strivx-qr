import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "./App";
import { MemoryRouter } from "react-router-dom";
describe("foundations", () => {
  afterEach(() => vi.unstubAllGlobals());
  it("renders the product heading", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation(async (path: string) => ({
        ok: true,
        headers: new Headers(),
        json: async () =>
          path.endsWith("/config")
            ? {
                brand: "StrivX",
                contact_email: "",
                currency: "INR",
                ai_provider: "fake",
                development_provider: true,
              }
            : [],
      })),
    );
    render(
      <QueryClientProvider client={new QueryClient()}>
        <MemoryRouter>
          <App />
        </MemoryRouter>
      </QueryClientProvider>,
    );
    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent(
      "Your experience.Your words.",
    );
  });
});
