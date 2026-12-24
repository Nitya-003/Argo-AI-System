import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { mlService } from "../api/client";
import { AuthProvider } from "../context/AuthContext";
import { HomePage } from "../pages/HomePage";

describe("HomePage & Animated Boat Opening Experience", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.sessionStorage.clear();
    window.localStorage.clear();
  });

  it("displays the ocean boat opening overlay on first visit and transitions into the sky-blue homepage", async () => {
    const user = userEvent.setup();
    vi.spyOn(mlService, "getModelInfo").mockResolvedValue({
      metadata: { model_version: "1.1.0" },
      metrics: {
        clean_qc_rows: 421578,
        ctd_regression: { overall: { temperature: { rmse: 0.7749, mae: 0.4596, r2: 0.987 } } },
      },
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <HomePage />
        </AuthProvider>
      </MemoryRouter>,
    );

    const dialog = screen.getByRole("dialog", { name: /ARGO AI System Ocean Opening Experience/i });
    expect(dialog).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /enter observatory/i }));

    await waitFor(() => {
      expect(
        screen.queryByRole("dialog", { name: /ARGO AI System Ocean Opening Experience/i }),
      ).not.toBeInTheDocument();
      expect(screen.getByText("421,578")).toBeInTheDocument();
      expect(screen.getByText("0.9870")).toBeInTheDocument();
    });
    expect(screen.getByText(/Autonomous ARGO Telemetry Meets Real Ocean AI/i)).toBeInTheDocument();

    // Clicking Replay Voyage brings the animated boat opening screen back cleanly
    await user.click(screen.getByRole("button", { name: /replay voyage/i }));
    expect(
      screen.getByRole("dialog", { name: /ARGO AI System Ocean Opening Experience/i }),
    ).toBeInTheDocument();
  });
});
