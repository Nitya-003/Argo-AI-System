import React, { useCallback, useEffect, useState } from "react";
import { motion } from "framer-motion";
import { AlertCircle, Cpu, Database, RefreshCw, Users } from "lucide-react";
import {
  ApiError,
  argoService,
  ARGOFloatRead,
  authService,
  CTDPredictResponse,
  DashboardAIAnalysisResponse,
  HealthResponse,
  mlService,
  ModelInfoResponse,
  ProfileStatsRead,
  UserRead,
  UserRole,
  UserSessionRead,
} from "../api/client";
import { AppShell } from "../components/AppShell";
import {
  BenchmarkAndForecastCharts,
  LiveCTDAnalysisCharts,
} from "../components/DashboardMLCharts";
import { useAuth } from "../context/AuthContext";

const DEFAULT_FORECAST_PRESSURES = [10, 50, 100, 250, 500, 1000, 1500, 2000];

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [sessions, setSessions] = useState<UserSessionRead[]>([]);
  const [floats, setFloats] = useState<ARGOFloatRead[]>([]);
  const [floatCount, setFloatCount] = useState<number>(0);
  const [stats, setStats] = useState<ProfileStatsRead | null>(null);
  const [modelInfo, setModelInfo] = useState<ModelInfoResponse | null>(null);
  const [aiAnalysis, setAiAnalysis] = useState<DashboardAIAnalysisResponse | null>(null);
  const [selectedPlatform, setSelectedPlatform] = useState<string>("");
  const [users, setUsers] = useState<UserRead[]>([]);

  // Real-time ML coordinate forecast state
  const [forecastLat, setForecastLat] = useState<string>("");
  const [forecastLon, setForecastLon] = useState<string>("");
  const [forecast, setForecast] = useState<CTDPredictResponse | null>(null);
  const [forecastLoading, setForecastLoading] = useState<boolean>(false);

  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const runFloatForecast = useCallback(async (lat: number, lon: number) => {
    setForecastLoading(true);
    try {
      const pred = await mlService.predictProfile({
        latitude: lat,
        longitude: lon,
        pressures: DEFAULT_FORECAST_PRESSURES,
      });
      setForecast(pred);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to compute ML CTD forecast.");
    } finally {
      setForecastLoading(false);
    }
  }, []);

  const loadWorkspaceData = useCallback(
    async (platformFilter: string) => {
      setLoading(true);
      setError(null);
      const platformArg = platformFilter || undefined;
      try {
        const [readyResp, sessList, floatResp, statsResp, mlResp, analysisResp] = await Promise.all([
          argoService.checkReadiness(),
          authService.sessions(),
          argoService.listFloats({ limit: 15 }),
          argoService.getProfileStats({ platform_number: platformArg }),
          mlService.getModelInfo(),
          mlService.getDashboardAnalysis({ platform_number: platformArg, limit: 80 }),
        ]);

        setHealth(readyResp);
        setSessions(sessList);
        setFloats(floatResp.items);
        setFloatCount(floatResp.total);
        setStats(statsResp);
        setModelInfo(mlResp);
        setAiAnalysis(analysisResp);

        const targetFloat =
          (platformArg
            ? floatResp.items.find((f) => f.platform_number === platformArg)
            : floatResp.items.find((f) => f.latitude != null && f.longitude != null)) ?? null;

        if (targetFloat && targetFloat.latitude != null && targetFloat.longitude != null) {
          setForecastLat(String(targetFloat.latitude));
          setForecastLon(String(targetFloat.longitude));
          void runFloatForecast(targetFloat.latitude, targetFloat.longitude);
        }

        if (user?.role === "admin") {
          const allUsers = await authService.listUsers();
          setUsers(allUsers);
        }
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Failed to load dashboard data from backend.");
      } finally {
        setLoading(false);
      }
    },
    [runFloatForecast, user?.role],
  );

  useEffect(() => {
    void loadWorkspaceData(selectedPlatform);
  }, [loadWorkspaceData, selectedPlatform]);

  const handleManualForecast = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const lat = Number(forecastLat);
    const lon = Number(forecastLon);
    if (
      !forecastLat.trim() ||
      !forecastLon.trim() ||
      Number.isNaN(lat) ||
      Number.isNaN(lon) ||
      lat < -90 ||
      lat > 90 ||
      lon < -180 ||
      lon > 180
    ) {
      setError("Enter valid coordinates (Latitude -90..90, Longitude -180..180) before running ML forecast.");
      return;
    }
    await runFloatForecast(lat, lon);
  };

  const handleRoleChange = async (userId: number, role: UserRole) => {
    setError(null);
    setStatusMessage(null);
    try {
      const updated = await authService.updateUserRole(userId, role);
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
      setStatusMessage(`Updated ${updated.username} role to ${updated.role}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update role.");
    }
  };

  const tempR2 = modelInfo?.metrics?.ctd_regression?.overall?.temperature?.r2;
  const tempRmse = modelInfo?.metrics?.ctd_regression?.overall?.temperature?.rmse;
  const rocAuc = modelInfo?.metrics?.anomaly_detection?.roc_auc_vs_qc_flagged;
  const availablePlatforms = aiAnalysis?.available_platforms ?? [];

  return (
    <AppShell
      title="Ocean Intelligence Overview"
      subtitle="Live SQLite telemetry, AI CTD predictions, residual diagnostics, and Recharts visualizations."
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "0.75rem",
          flexWrap: "wrap",
          marginBottom: "1rem",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "0.6rem", flexWrap: "wrap" }}>
          <label htmlFor="dash-platform-filter" style={{ fontSize: "0.84rem", fontWeight: 700, color: "#0c4a6e" }}>
            Float Scope:
          </label>
          <select
            id="dash-platform-filter"
            className="compact-select"
            style={{ height: 38 }}
            value={selectedPlatform}
            onChange={(e) => setSelectedPlatform(e.target.value)}
          >
            <option value="">All Persisted Floats ({floatCount})</option>
            {availablePlatforms.map((plat) => (
              <option key={plat} value={plat}>
                Float {plat}
              </option>
            ))}
          </select>
        </div>

        <button
          type="button"
          className="secondary-btn"
          disabled={loading}
          onClick={() => void loadWorkspaceData(selectedPlatform)}
        >
          <RefreshCw size={15} className={loading ? "spin" : ""} />
          <span>{loading ? "Syncing..." : "Refresh Live Data"}</span>
        </button>
      </div>

      {error && (
        <div className="alert-error" role="alert">
          <AlertCircle size={17} />
          <span>{error}</span>
        </div>
      )}
      {statusMessage && <div className="alert-success">{statusMessage}</div>}

      <motion.div
        className="kpi-grid"
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35 }}
      >
        <div className="surface-card" style={{ marginBottom: 0 }}>
          <div className="kpi-label">Registered Floats</div>
          <div className="kpi-value">{loading ? "—" : floatCount}</div>
          <div className="kpi-sub">
            <Database size={12} style={{ verticalAlign: "middle", marginRight: 4 }} />
            DB: {health?.database || "checking..."}
          </div>
        </div>
        <div className="surface-card" style={{ marginBottom: 0 }}>
          <div className="kpi-label">Profile Measurements</div>
          <div className="kpi-value">{loading ? "—" : stats?.total_profiles ?? 0}</div>
          <div className="kpi-sub">
            {aiAnalysis ? `${aiAnalysis.summary.total_evaluated} scored by ML` : `${stats?.unique_platforms ?? 0} active float(s)`}
          </div>
        </div>
        <div className="surface-card" style={{ marginBottom: 0 }}>
          <div className="kpi-label">CTD Model Temp R²</div>
          <div className="kpi-value">{tempR2 != null ? tempR2.toFixed(4) : "—"}</div>
          <div className="kpi-sub">
            {aiAnalysis?.summary.temperature_rmse != null
              ? `Live DB RMSE: ${aiAnalysis.summary.temperature_rmse}°C`
              : tempRmse != null
                ? `Test RMSE: ${tempRmse}°C`
                : "Model diagnostics"}
          </div>
        </div>
        <div className="surface-card" style={{ marginBottom: 0 }}>
          <div className="kpi-label">Anomaly Screening</div>
          <div className="kpi-value">
            {aiAnalysis && aiAnalysis.summary.total_evaluated > 0
              ? `${aiAnalysis.summary.anomaly_count} Flagged`
              : rocAuc != null
                ? `AUC ${rocAuc.toFixed(3)}`
                : "—"}
          </div>
          <div className="kpi-sub">
            {aiAnalysis && aiAnalysis.summary.anomaly_rate != null
              ? `${(aiAnalysis.summary.anomaly_rate * 100).toFixed(1)}% of ${aiAnalysis.summary.total_evaluated} live rows`
              : `${sessions.length} active session(s)`}
          </div>
        </div>
      </motion.div>

      <LiveCTDAnalysisCharts analysis={aiAnalysis} loading={loading} />

      <BenchmarkAndForecastCharts
        modelInfo={modelInfo}
        forecast={forecast}
        forecastLoading={forecastLoading}
        forecastLat={forecastLat}
        forecastLon={forecastLon}
        onChangeLat={setForecastLat}
        onChangeLon={setForecastLon}
        onRunForecast={handleManualForecast}
        loadingModelInfo={loading && !modelInfo}
      />

      <div className="surface-card">
        <h3 style={{ marginTop: 0 }}>Persisted ARGO Floats</h3>
        {floats.length === 0 ? (
          <p style={{ color: "#64748b", margin: 0 }}>
            No floats persisted in the database yet. Use <strong>Floats &amp; Proximity</strong> or{" "}
            <strong>Profiles &amp; NetCDF</strong> to register or ingest ARGO observations.
          </p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Platform</th>
                  <th>Ocean</th>
                  <th>Data Center</th>
                  <th>Coordinates</th>
                  <th>Status</th>
                  <th>ML Forecast</th>
                </tr>
              </thead>
              <tbody>
                {floats.map((f) => (
                  <tr key={f.id}>
                    <td><strong>{f.platform_number}</strong></td>
                    <td>{f.ocean}</td>
                    <td>{f.data_center || "—"}</td>
                    <td>
                      {f.latitude != null && f.longitude != null
                        ? `${f.latitude.toFixed(2)}°, ${f.longitude.toFixed(2)}°`
                        : "—"}
                    </td>
                    <td><span className="role-pill">{f.status}</span></td>
                    <td>
                      {f.latitude != null && f.longitude != null ? (
                        <button
                          type="button"
                          className="link-btn"
                          style={{ display: "inline-flex", alignItems: "center", gap: "0.28rem" }}
                          onClick={() => {
                            setForecastLat(String(f.latitude));
                            setForecastLon(String(f.longitude));
                            void runFloatForecast(f.latitude as number, f.longitude as number);
                          }}
                        >
                          <Cpu size={13} />
                          <span>Predict Depth Curve</span>
                        </button>
                      ) : (
                        <span style={{ color: "#94a3b8", fontSize: "0.8rem" }}>No coordinates</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="surface-card">
        <h3 style={{ marginTop: 0 }}>Active Authenticated Sessions</h3>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Session ID</th>
                <th>IP Address</th>
                <th>Client</th>
                <th>Last Seen</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {sessions.map((s) => (
                <tr key={s.id}>
                  <td>#{s.id}</td>
                  <td>{s.ip_address || "local"}</td>
                  <td style={{ maxWidth: 280, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {s.user_agent || "Browser Session"}
                  </td>
                  <td>{new Date(s.last_seen_at).toLocaleString()}</td>
                  <td>
                    <span className="role-pill">{s.is_current ? "Current" : "Active"}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {user?.role === "admin" && (
        <div className="surface-card">
          <h3 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <Users size={18} />
            <span>Admin RBAC User Directory</span>
          </h3>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Username</th>
                  <th>Email</th>
                  <th>Role</th>
                  <th>Assign Role</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td>{u.username}</td>
                    <td>{u.email}</td>
                    <td><span className="role-pill">{u.role}</span></td>
                    <td>
                      <select
                        value={u.role}
                        onChange={(e) => void handleRoleChange(u.id, e.target.value as UserRole)}
                        className="compact-select"
                      >
                        <option value="researcher">researcher</option>
                        <option value="analyst">analyst</option>
                        <option value="admin">admin</option>
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </AppShell>
  );
};
