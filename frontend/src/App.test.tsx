import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "./App";
import { MemoryRouter } from "react-router-dom";
describe("foundations", () => {
  it("renders the product heading", () => {
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    );
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "Your experience.Your words.",
    );
  });
});
