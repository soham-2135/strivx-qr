import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import Customer, { textColour } from "./Customer";
afterEach(() => vi.unstubAllGlobals());
it("unavailable businesses expose no Google destination", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: false,
      status: 410,
      headers: new Headers(),
      json: async () => ({ available: false }),
    }),
  );
  render(
    <QueryClientProvider
      client={
        new QueryClient({ defaultOptions: { queries: { retry: false } } })
      }
    >
      <MemoryRouter initialEntries={["/r/abcdefghjk"]}>
        <Routes>
          <Route path="/r/:slug" element={<Customer />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  await screen.findByRole("heading", { name: "Currently unavailable." });
  expect(
    screen.queryByRole("link", { name: /Google/ }),
  ).not.toBeInTheDocument();
});
it("picks readable text for both background extremes", () => {
  expect(textColour("#ffffff")).toBe("#000000");
  expect(textColour("#000000")).toBe("#ffffff");
});
