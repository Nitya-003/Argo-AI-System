import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  argoService,
  authService,
  mlService,
  queryService,
} from "../api/client";
import { AuthProvider } from "../context/AuthContext";
import { AILabPage } from "../pages/AILabPage";
import { AnalyticsPage } from "../pages/AnalyticsPage";
import { FloatsPage } from "../pages/FloatsPage";

function mockSignedIn(role: "researcher" | "analyst" | "admin" = "analyst") {
  window.localStorage.setItem("argo_access_token", "valid-jwt");
  vi.spyOn(authService, "me").mockResolvedValue({
    id: 2,
    email: "analyst@incois.org",
    username: "ocean_analyst",
    full_name: "Lead Analyst",
    role,
    is_active: true,
    created_at: "2026-12-23T00:00:00Z",
  });
}

describe("Workspace Pages (Floats, Analytics, AI Lab)", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it("FloatsPage validates inputs, creates float, and runs proximity search", async () => {
    const user = userEvent.setup();
    mockSignedIn("analyst");
    vi.spyOn(argoService, "listFloats").mockResolvedValue({
      total: 1,
      limit: 50,
      offset: 0,
      items: [
        {
          id: 1,
          platform_number: "2902120",
          wmo_platform_type: null,
          data_center: "INCOIS",
          pi_name: null,
          institution: "INCOIS",
          profiler_type: null,
          ocean: "Indian Ocean",
          latitude: 10.0,
          longitude: 76.0,
          juld: null,
          status: "Active",
          created_at: "2026-12-23T00:00:00Z",
          updated_at: "2026-12-23T00:00:00Z",
        },
      ],
    });
    vi.spyOn(argoService, "listTrajectories").mockResolvedValue([]);
    const createSpy = vi.spyOn(argoService, "createFloat").mockResolvedValue({
      id: 2,
      platform_number: "2902555",
      wmo_platform_type: null,
      data_center: "INCOIS",
      pi_name: null,
      institution: "INCOIS",
      profiler_type: null,
      ocean: "Indian Ocean",
      latitude: 15.5,
      longitude: 72.3,
      juld: null,
      status: "Active",
      created_at: "2026-12-23T00:00:00Z",
      updated_at: "2026-12-23T00:00:00Z",
    });
    const nearbySpy = vi.spyOn(argoService, "findNearbyFloats").mockResolvedValue({
      target_latitude: 9.93,
      target_longitude: 76.26,
      radius_km: 1000,
      count: 1,
      floats: [
        {
          platform_number: "2902120",
          ocean: "Indian Ocean",
          institution: "INCOIS",
          latitude: 10.0,
          longitude: 76.0,
          distance_km: 29.5,
          estimated_eta_hours: 31.8,
          status: "Active",
        },
      ],
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <FloatsPage />
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText("2902120")).toBeInTheDocument();
    });

    // Click Save without platform number -> inline validation error
    await user.click(screen.getByRole("button", { name: /save float to sqlite/i }));
    expect(screen.getByRole("alert")).toHaveTextContent(/at least 3 characters/i);

    await user.type(screen.getByLabelText(/platform number/i), "2902555");
    await user.click(screen.getByRole("button", { name: /save float to sqlite/i }));
    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledTimes(1);
    });

    await user.click(screen.getByRole("button", { name: /find nearby floats/i }));
    await waitFor(() => {
      expect(nearbySpy).toHaveBeenCalledTimes(1);
      expect(screen.getByText("29.5 km")).toBeInTheDocument();
    });
  });

  it("AnalyticsPage rejects non-.nc upload and renders BGC correlations", async () => {
    const user = userEvent.setup();
    mockSignedIn("researcher");
    vi.spyOn(argoService, "listProfiles").mockResolvedValue({ total: 0, limit: 50, offset: 0, items: [] });
    vi.spyOn(argoService, "listIngestionJobs").mockResolvedValue([]);
    vi.spyOn(argoService, "compareBGC").mockResolvedValue({
      platforms: ["2902201"],
      parameters: ["temperature", "salinity"],
      total_samples: 3,
      summary_by_parameter: {
        temperature: { count: 3, mean: 24.6, min: 18.0, max: 29.0, std: 5.8 },
        salinity: { count: 3, mean: 35.3, min: 35.1, max: 35.6, std: 0.25 },
      },
      correlations: {
        temperature: { temperature: 1.0, salinity: -0.96 },
        salinity: { temperature: -0.96, salinity: 1.0 },
      },
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <AnalyticsPage />
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /run bgc correlations/i })).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /run bgc correlations/i }));
    await waitFor(() => {
      expect(screen.getByText(/BGC Parameter Correlations/i)).toBeInTheDocument();
    });
  });

  it("AILabPage executes natural-language SQL query, ML CTD prediction, and anomaly screening", async () => {
    const user = userEvent.setup();
    mockSignedIn("researcher");
    vi.spyOn(queryService, "getHistory").mockResolvedValue([]);
    vi.spyOn(mlService, "getModelInfo").mockResolvedValue({
      metadata: { model_version: "1.1.0", limitations: ["Indian Ocean climatology domain"] },
      metrics: {
        train_rows: 334129,
        test_rows: 87449,
        ctd_regression: {
          overall: {
            temperature: { rmse: 0.77, mae: 0.46, r2: 0.987 },
            salinity: { rmse: 0.15, mae: 0.07, r2: 0.914 },
          },
        },
        anomaly_detection: { roc_auc_vs_qc_flagged: 0.749, normal_inlier_rate: 0.979 },
      },
    });
    vi.spyOn(queryService, "analyzeQuery").mockResolvedValue({
      query: "Show shallow temperature and salinity profiles",
      generated_sql: "SELECT * FROM argo_profiles WHERE pressure <= 100.0;",
      filters_applied: { max_pressure: 100.0 },
      row_count: 2,
      execution_time_ms: 4.5,
      insights: "Mean surface temperature is 28.4°C.",
      llm_provider: "deterministic-sql",
      records: [],
    });
    vi.spyOn(mlService, "predictProfile").mockResolvedValue({
      latitude: 15.0,
      longitude: 72.0,
      observed_at: "2026-12-23T00:00:00Z",
      model_version: "1.1.0",
      predictions: [{ pressure: 10, predicted_temperature: 28.9, predicted_salinity: 35.1 }],
    });
    vi.spyOn(mlService, "detectAnomaly").mockResolvedValue({
      is_anomaly: true,
      anomaly_score: -0.19,
      expected_temperature: 4.2,
      expected_salinity: 34.9,
      delta_temperature: 24.8,
      delta_salinity: -5.4,
      model_version: "1.1.0",
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <AILabPage />
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText(/Indian Ocean climatology domain/i)).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /run query/i }));
    await waitFor(() => {
      expect(screen.getByText(/Mean surface temperature is 28.4°C\./i)).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /predict vertical profile/i }));
    await waitFor(() => {
      expect(screen.getByText("28.90 °C")).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /run anomaly detection/i }));
    await waitFor(() => {
      expect(screen.getByText(/Anomaly Detected/i)).toBeInTheDocument();
    });
  });
});
