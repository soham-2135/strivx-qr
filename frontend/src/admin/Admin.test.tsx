import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import Admin from "./Admin";
afterEach(() => vi.unstubAllGlobals());
it("shows real login errors and does not pretend to authenticate", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: false,
      status: 401,
      headers: new Headers(),
      json: async () => ({ error: { code: "invalid_credentials" } }),
    }),
  );
  render(
    <QueryClientProvider
      client={
        new QueryClient({ defaultOptions: { queries: { retry: false } } })
      }
    >
      <MemoryRouter>
        <Admin />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  await screen.findByRole("heading", { name: "Welcome back." });
  fireEvent.change(screen.getByLabelText("Email"), {
    target: { value: "tester@example.test" },
  });
  fireEvent.change(screen.getByLabelText("Password"), {
    target: { value: "wrong" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Continue securely" }));
  await waitFor(() =>
    expect(screen.getByRole("alert")).toHaveTextContent(
      "could not be verified",
    ),
  );
});
