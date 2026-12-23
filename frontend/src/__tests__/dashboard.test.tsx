import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  ApiError,
  argoService,
  authService,
  DashboardAIAnalysisResponse,
  mlService,
  ModelInfoResponse,
} from "../api/client";
import { AuthProvider } from "../context/AuthContext";
import { DashboardPage } from "../pages/DashboardPage";

const emptyModelInfo: ModelInfoResponse = {
  metadata: { model_version: "1.1.0", limitations: ["Indian Ocean 2024 training horizon"] },
  metrics: {
    test_rows: 87449,
    ctd_regression: {
      overall: {
        temperature: { rmse: 0.7749, mae: 0.4596, r2: 0.987 },
        salinity: { rmse: 0.1539, mae: 0.0744, r2: 0.9139 },
      },
      by_depth_zone: {
        surface_0_100_dbar: {
          sample_count: 7207,
          temperature: { rmse: 1.458, mae: 1.03, r2: 0.746 },
          salinity: { rmse: 0.278, mae: 0.18, r2: 0.917 },
        },
        deep_500_plus_dbar: {
          sample_count: 56609,
          temperature: { rmse: 0.322, mae: 0.235, r2: 0.984 },
          salinity: { rmse: 0.113, mae: 0.047, r2: 0.863 },
        },
      },
    },
    anomaly_detection: {
      normal_inlier_rate: 0.9788,
      roc_auc_vs_qc_flagged: 0.7488,
    },
  },
};

function setupAuthMock() {
  window.localStorage.setItem("argo_access_token", "valid-jwt");
  vi.spyOn(authService, "me").mockResolvedValue({
    id: 1,
    email: "dash@incois.org",
    username: "dash_user",
    full_name: "Dash Researcher",
    role: "researcher",
    is_active: true,
    created_at: "2026-12-23T00:00:00Z",
  });
  vi.spyOn(authService, "sessions").mockResolvedValue([
    {
      id: 11,
      ip_address: "127.0.0.1",
      user_agent: "Vitest",
      created_at: "2026-12-23T00:00:00Z",
      last_seen_at: "2026-12-23T01:00:00Z",
      expires_at: "2026-12-30T00:00:00Z",
      is_current: true,
    },
  ]);
}

describe("DashboardPage Recharts & Live AI Integration", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it("shows empty state cleanly without fabricated stats when DB has no persisted observations", async () => {
    setupAuthMock();
    vi.spyOn(argoService, "checkReadiness").mockResolvedValue({
      status: "ready",
      service: "ARGO AI System API",
      version: "1.0.0",
      database: "connected",
    });
    vi.spyOn(argoService, "listFloats").mockResolvedValue({ total: 0, limit: 15, offset: 0, items: [] });
    vi.spyOn(argoService, "getProfileStats").mockResolvedValue({
      total_profiles: 0,
      unique_platforms: 0,
      temperature: { count: 0, mean: null, min: null, max: null, std: null },
      salinity: { count: 0, mean: null, min: null, max: null, std: null },
      pressure: { count: 0, mean: null, min: null, max: null, std: null },
      doxy: { count: 0, mean: null, min: null, max: null, std: null },
      chla: { count: 0, mean: null, min: null, max: null, std: null },
    });
    vi.spyOn(mlService, "getModelInfo").mockResolvedValue(emptyModelInfo);
    vi.spyOn(mlService, "getDashboardAnalysis").mockResolvedValue({
      model_version: "1.1.0",
      platform_filter: null,
      ocean_filter: null,
      available_platforms: [],
      summary: {
        total_evaluated: 0,
        anomaly_count: 0,
        anomaly_rate: null,
        temperature_rmse: null,
        temperature_mae: null,
        salinity_rmse: null,
        salinity_mae: null,
        mean_anomaly_score: null,
      },
      depth_zones: [],
      observations: [],
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <DashboardPage />
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText("No Persisted SQLite Profiles Evaluated Yet")).toBeInTheDocument();
    });
    expect(screen.getByText("0.9870")).toBeInTheDocument();
    expect(screen.getByText("Ready for Coordinate Inference")).toBeInTheDocument();
  });

  it("renders Recharts visualizations, live anomaly table, and interactive CTD forecast", async () => {
    const user = userEvent.setup();
    setupAuthMock();
    vi.spyOn(argoService, "checkReadiness").mockResolvedValue({
      status: "ready",
      service: "ARGO AI System API",
      version: "1.0.0",
      database: "connected",
    });
    vi.spyOn(argoService, "listFloats").mockResolvedValue({
      total: 1,
      limit: 15,
      offset: 0,
      items: [
        {
          id: 1,
          platform_number: "2902999",
          wmo_platform_type: "ARVOR",
          data_center: "INCOIS",
          pi_name: null,
          institution: "INCOIS",
          profiler_type: null,
          ocean: "Indian Ocean",
          latitude: 12.5,
          longitude: 74.8,
          juld: null,
          status: "Active",
          created_at: "2026-12-23T00:00:00Z",
          updated_at: "2026-12-23T00:00:00Z",
        },
      ],
    });
    vi.spyOn(argoService, "getProfileStats").mockResolvedValue({
      total_profiles: 2,
      unique_platforms: 1,
      temperature: { count: 2, mean: 28.5, min: 28.0, max: 29.0, std: 0.7 },
      salinity: { count: 2, mean: 31.6, min: 28.0, max: 35.2, std: 5.0 },
      pressure: { count: 2, mean: 905, min: 10, max: 1800, std: 1265 },
      doxy: { count: 0, mean: null, min: null, max: null, std: null },
      chla: { count: 0, mean: null, min: null, max: null, std: null },
    });
    vi.spyOn(mlService, "getModelInfo").mockResolvedValue(emptyModelInfo);

    const liveAnalysis: DashboardAIAnalysisResponse = {
      model_version: "1.1.0",
      platform_filter: null,
      ocean_filter: null,
      available_platforms: ["2902999"],
      summary: {
        total_evaluated: 2,
        anomaly_count: 1,
        anomaly_rate: 0.5,
        temperature_rmse: 17.85,
        temperature_mae: 12.9,
        salinity_rmse: 4.9,
        salinity_mae: 3.5,
        mean_anomaly_score: -0.02,
      },
      depth_zones: [],
      observations: [
        {
          profile_id: 1,
          platform_number: "2902999",
          ocean: "Indian Ocean",
          cycle_number: 1,
          latitude: 12.5,
          longitude: 74.8,
          pressure: 10,
          observed_temperature: 28.8,
          predicted_temperature: 28.7,
          delta_temperature: 0.1,
          observed_salinity: 35.2,
          predicted_salinity: 35.3,
          delta_salinity: -0.1,
          anomaly_score: 0.145,
          is_anomaly: false,
          measured_at: "2024-04-15T00:00:00Z",
        },
        {
          profile_id: 2,
          platform_number: "2902999",
          ocean: "Indian Ocean",
          cycle_number: 1,
          latitude: 12.5,
          longitude: 74.8,
          pressure: 1800,
          observed_temperature: 29.0,
          predicted_temperature: 3.5,
          delta_temperature: 25.5,
          observed_salinity: 28.0,
          predicted_salinity: 34.9,
          delta_salinity: -6.9,
          anomaly_score: -0.185,
          is_anomaly: true,
          measured_at: "2024-04-15T00:00:00Z",
        },
      ],
    };
    vi.spyOn(mlService, "getDashboardAnalysis").mockResolvedValue(liveAnalysis);
    const predictSpy = vi.spyOn(mlService, "predictProfile").mockResolvedValue({
      latitude: 12.5,
      longitude: 74.8,
      observed_at: "2026-12-23T12:00:00Z",
      model_version: "1.1.0",
      predictions: [
        { pressure: 10, predicted_temperature: 28.9, predicted_salinity: 35.2 },
        { pressure: 500, predicted_temperature: 10.4, predicted_salinity: 35.1 },
      ],
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <DashboardPage />
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText("AI-Scored SQLite Profile Observations")).toBeInTheDocument();
    });

    expect(screen.getAllByTestId("recharts-responsive").length).toBeGreaterThanOrEqual(4);
    expect(screen.getAllByText("1 Flagged").length).toBe(2);
    expect(screen.getByText("Normal")).toBeInTheDocument();
    expect(screen.getByText("Anomaly")).toBeInTheDocument();
    expect(predictSpy).toHaveBeenCalled();

    // Toggle Salinity chart tab cleanly
    await user.click(screen.getByRole("button", { name: /salinity \(psu\)/i }));
    expect(screen.getByRole("button", { name: /salinity \(psu\)/i })).toHaveClass("active");
  });

  it("renders error alert cleanly if dashboard backend load fails", async () => {
    setupAuthMock();
    vi.spyOn(argoService, "checkReadiness").mockRejectedValueOnce(
      new ApiError("Database gateway unreachable", 503, "model_unavailable"),
    );

    render(
      <MemoryRouter>
        <AuthProvider>
          <DashboardPage />
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("Database gateway unreachable");
    });
  });
});

