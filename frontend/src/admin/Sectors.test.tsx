import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, expect, it, vi } from "vitest";
import Sectors from "./Sectors";

afterEach(() => vi.unstubAllGlobals());
it("requires review and saves edited suggestions", async () => {
  const fetcher = vi.fn(async (_url: string, options?: RequestInit) => ({
    ok: true,
    headers: new Headers(),
    json: async () =>
      options?.method === "POST"
        ? _url.endsWith("/suggest")
          ? {
              topics: ["service"],
              attributes: ["clarity"],
              guidance: "Use supplied experience.",
              development_provider: true,
            }
          : { id: "saved" }
        : [],
  }));
  vi.stubGlobal("fetch", fetcher);
  render(
    <QueryClientProvider
      client={
        new QueryClient({ defaultOptions: { queries: { retry: false } } })
      }
    >
      <Sectors />
    </QueryClientProvider>,
  );
  fireEvent.change(screen.getByLabelText("Sector name"), {
    target: { value: "Test sector" },
  });
  expect(
    screen.getByRole("button", { name: "Save approved sector" }),
  ).toBeDisabled();
  fireEvent.click(screen.getByRole("button", { name: "Suggest with AI" }));
  await screen.findByDisplayValue("Use supplied experience.");
  fireEvent.change(screen.getByLabelText("Review topics, one per line"), {
    target: { value: "communication" },
  });
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(screen.getByRole("button", { name: "Save approved sector" }));
  await waitFor(() =>
    expect(
      fetcher.mock.calls.some(
        (call) =>
          call[0] === "/api/v1/admin/sectors" && call[1]?.method === "POST",
      ),
    ).toBe(true),
  );
  const saved = fetcher.mock.calls.find(
    (call) => call[0] === "/api/v1/admin/sectors" && call[1]?.method === "POST",
  )!;
  expect(JSON.parse(String(saved[1]?.body))).toMatchObject({
    topics: ["communication"],
    approved: true,
  });
});
