import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import Referrals from "./Referrals";

afterEach(() => vi.unstubAllGlobals());
it("keeps an unconfigured pilot disabled and sends explicit policy amounts in paise", async () => {
  const fetcher = vi.fn(async (url: string, options?: RequestInit) => ({
    ok: true,
    headers: new Headers(),
    json: async () =>
      url.endsWith("/policy")
        ? { policy: null }
        : url.includes("/codes")
          ? []
          : options?.method
            ? {}
            : { items: [], total: 0 },
  }));
  vi.stubGlobal("fetch", fetcher);
  render(
    <QueryClientProvider
      client={
        new QueryClient({ defaultOptions: { queries: { retry: false } } })
      }
    >
      <MemoryRouter>
        <Referrals />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  await screen.findByRole("heading", { name: "Pilot policy" });
  expect(
    screen.getByRole("button", { name: "Issue or retrieve code" }),
  ).toBeDisabled();
  expect(
    screen.getByRole("button", { name: "Record attribution" }),
  ).toBeDisabled();
  fireEvent.change(screen.getByLabelText("Credit in paise"), {
    target: { value: "12500" },
  });
  fireEvent.change(
    screen.getByLabelText("Minimum qualifying payment in paise"),
    { target: { value: "50000" } },
  );
  fireEvent.click(screen.getByLabelText("Enable pilot"));
  fireEvent.click(screen.getByRole("button", { name: "Save pilot policy" }));
  await waitFor(() =>
    expect(fetcher.mock.calls.some((c) => c[1]?.method === "PUT")).toBe(true),
  );
  const call = fetcher.mock.calls.find((c) => c[1]?.method === "PUT")!;
  expect(JSON.parse(String(call[1]?.body))).toEqual({
    enabled: true,
    credit_minor: 12500,
    minimum_payment_minor: 50000,
  });
});
