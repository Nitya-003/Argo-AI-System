import React, { useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  Cpu,
  Layers,
  Loader2,
  Waves,
} from "lucide-react";
import { Link } from "react-router-dom";
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type {
  CTDPredictResponse,
  DashboardAIAnalysisResponse,
  ModelInfoResponse,
} from "../api/client";

const tooltipStyle: React.CSSProperties = {
  backgroundColor: "#ffffff",
  border: "1px solid #bae6fd",
  borderRadius: "12px",
  boxShadow: "0 10px 28px rgba(2, 132, 199, 0.12)",
  fontSize: "0.8rem",
  color: "#0c4a6e",
};

interface LiveCTDChartsProps {
  analysis: DashboardAIAnalysisResponse | null;
  loading: boolean;
}

export const LiveCTDAnalysisCharts: React.FC<LiveCTDChartsProps> = ({ analysis, loading }) => {
  const [metricMode, setMetricMode] = useState<"temperature" | "salinity">("temperature");

  const { normalPoints, flaggedPoints } = useMemo(() => {
    const obs = analysis?.observations ?? [];
    return {
      normalPoints: obs.filter((o) => !o.is_anomaly),
      flaggedPoints: obs.filter((o) => o.is_anomaly),
    };
  }, [analysis]);

  if (loading) {
    return (
      <div className="two-col-grid">
        <div className="chart-card">
          <div className="skeleton-block" style={{ height: 22, width: "55%", marginBottom: 14 }} />
          <div className="skeleton-block" style={{ height: 280, width: "100%" }} />
        </div>
        <div className="chart-card">
          <div className="skeleton-block" style={{ height: 22, width: "55%", marginBottom: 14 }} />
          <div className="skeleton-block" style={{ height: 280, width: "100%" }} />
        </div>
      </div>
    );
  }

  if (!analysis || analysis.observations.length === 0) {
    return (
      <motion.div
        className="surface-card"
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
      >
        <div className="empty-state-box">
          <Waves size={30} color="#0284c7" />
          <h4>No Persisted SQLite Profiles Evaluated Yet</h4>
          <p>
            Live observed-vs-predicted CTD and IsolationForest anomaly charts automatically activate once ARGO profile
            measurements exist in SQLite. Ingest a NetCDF file or add float measurements to see real residual
            telemetry here.
          </p>
          <div style={{ display: "flex", justifyContent: "center", gap: "0.75rem", flexWrap: "wrap" }}>
            <Link to="/analytics" className="primary-btn" style={{ width: "auto", padding: "0 1.2rem", textDecoration: "none" }}>
              Ingest NetCDF / Profiles
            </Link>
            <Link to="/floats" className="secondary-btn" style={{ textDecoration: "none" }}>
              Register ARGO Float
            </Link>
          </div>
        </div>
      </motion.div>
    );
  }

  const isTemp = metricMode === "temperature";

  return (
    <>
      <div className="two-col-grid">
        <motion.div
          className="chart-card"
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
        >
          <div className="chart-header">
            <div>
              <h3 className="chart-title">
                <Activity size={17} color="#0284c7" />
                <span>SQLite Observed vs. ML Predicted</span>
              </h3>
              <p className="chart-subtitle">
                {analysis.summary.total_evaluated} real depth measurements scored against v{analysis.model_version}
              </p>
            </div>
            <div className="pill-toggle-group" role="tablist" aria-label="CTD Variable Selector">
              <button
                type="button"
                className={`pill-toggle-btn ${isTemp ? "active" : ""}`}
                onClick={() => setMetricMode("temperature")}
              >
                Temp (°C)
              </button>
              <button
                type="button"
                className={`pill-toggle-btn ${!isTemp ? "active" : ""}`}
                onClick={() => setMetricMode("salinity")}
              >
                Salinity (PSU)
              </button>
            </div>
          </div>

          <ResponsiveContainer width="100%" height={290}>
            <ComposedChart data={analysis.observations} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
              <defs>
                <linearGradient id="obsAreaGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.28} />
                  <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0.03} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="#e0f2fe" strokeDasharray="3 3" />
              <XAxis
                dataKey="pressure"
                tickFormatter={(v) => `${v} dbar`}
                tick={{ fontSize: 11, fill: "#475569" }}
                stroke="#bae6fd"
              />
              <YAxis
                tick={{ fontSize: 11, fill: "#475569" }}
                stroke="#bae6fd"
                unit={isTemp ? "°" : ""}
              />
              <Tooltip
                contentStyle={tooltipStyle}
                labelFormatter={(label) => `Depth: ${label} dbar`}
              />
              <Legend wrapperStyle={{ fontSize: "0.78rem" }} />
              <Area
                type="monotone"
                dataKey={isTemp ? "observed_temperature" : "observed_salinity"}
                name={isTemp ? "Observed Temp (°C)" : "Observed Salinity (PSU)"}
                stroke="#0284c7"
                strokeWidth={2.4}
                fill="url(#obsAreaGrad)"
              />
              <Line
                type="monotone"
                dataKey={isTemp ? "predicted_temperature" : "predicted_salinity"}
                name={isTemp ? "ML Predicted Temp (°C)" : "ML Predicted Salinity (PSU)"}
                stroke="#f97316"
                strokeWidth={2.2}
                strokeDasharray="5 4"
                dot={{ r: 3, fill: "#f97316" }}
              />
            </ComposedChart>
          </ResponsiveContainer>

          <div className="mini-stat-strip">
            <span className="mini-stat-pill">
              Live Temp RMSE:{" "}
              <strong>
                {analysis.summary.temperature_rmse != null ? `${analysis.summary.temperature_rmse}°C` : "—"}
              </strong>
            </span>
            <span className="mini-stat-pill">
              Live Salinity RMSE:{" "}
              <strong>
                {analysis.summary.salinity_rmse != null ? `${analysis.summary.salinity_rmse} PSU` : "—"}
              </strong>
            </span>
          </div>
        </motion.div>

        <motion.div
          className="chart-card"
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, delay: 0.05 }}
        >
          <div className="chart-header">
            <div>
              <h3 className="chart-title">
                <AlertTriangle size={17} color="#0284c7" />
                <span>IsolationForest Anomaly Score vs. ΔT</span>
              </h3>
              <p className="chart-subtitle">
                Scores &lt; 0 indicate statistical anomaly against learned ocean climatology
              </p>
            </div>
            <span className={analysis.summary.anomaly_count > 0 ? "badge-anomaly" : "badge-normal"}>
              {analysis.summary.anomaly_count > 0 ? (
                <>
                  <AlertTriangle size={13} />
                  <span>{analysis.summary.anomaly_count} Flagged</span>
                </>
              ) : (
                <>
                  <CheckCircle2 size={13} />
                  <span>All Normal</span>
                </>
              )}
            </span>
          </div>

          <ResponsiveContainer width="100%" height={290}>
            <ScatterChart margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
              <CartesianGrid stroke="#e0f2fe" strokeDasharray="3 3" />
              <XAxis
                type="number"
                dataKey="delta_temperature"
                name="ΔT"
                unit="°C"
                tick={{ fontSize: 11, fill: "#475569" }}
                stroke="#bae6fd"
              />
              <YAxis
                type="number"
                dataKey="anomaly_score"
                name="Score"
                tick={{ fontSize: 11, fill: "#475569" }}
                stroke="#bae6fd"
              />
              <Tooltip
                cursor={{ strokeDasharray: "3 3" }}
                contentStyle={tooltipStyle}
                formatter={(val, name) => [String(val), String(name)]}
              />
              <Legend wrapperStyle={{ fontSize: "0.78rem" }} />
              <ReferenceLine y={0} stroke="#e11d48" strokeDasharray="4 4" label={{ value: "Boundary", fontSize: 10, fill: "#be123c" }} />
              <Scatter name="Normal CTD" data={normalPoints} fill="#0ea5e9" />
              <Scatter name="Flagged Anomaly" data={flaggedPoints} fill="#e11d48" />
            </ScatterChart>
          </ResponsiveContainer>

          <div className="mini-stat-strip">
            <span className="mini-stat-pill">
              Mean Score:{" "}
              <strong>
                {analysis.summary.mean_anomaly_score != null ? analysis.summary.mean_anomaly_score : "—"}
              </strong>
            </span>
            <span className="mini-stat-pill">
              Anomaly Rate:{" "}
              <strong>
                {analysis.summary.anomaly_rate != null
                  ? `${(analysis.summary.anomaly_rate * 100).toFixed(1)}%`
                  : "—"}
              </strong>
            </span>
          </div>
        </motion.div>
      </div>

      <motion.div
        className="surface-card"
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, delay: 0.08 }}
      >
        <h3 style={{ marginTop: 0 }}>AI-Scored SQLite Profile Observations</h3>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Platform</th>
                <th>Cycle</th>
                <th>Pressure</th>
                <th>Obs / Pred Temp</th>
                <th>Obs / Pred Sal</th>
                <th>ΔT / ΔS</th>
                <th>Score</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {analysis.observations.slice(0, 12).map((row) => (
                <tr key={row.profile_id}>
                  <td><strong>{row.platform_number}</strong></td>
                  <td>#{row.cycle_number}</td>
                  <td>{row.pressure} dbar</td>
                  <td>
                    {row.observed_temperature.toFixed(2)}° / <strong>{row.predicted_temperature.toFixed(2)}°</strong>
                  </td>
                  <td>
                    {row.observed_salinity.toFixed(2)} / <strong>{row.predicted_salinity.toFixed(2)}</strong>
                  </td>
                  <td>
                    {row.delta_temperature >= 0 ? "+" : ""}
                    {row.delta_temperature.toFixed(2)}° / {row.delta_salinity >= 0 ? "+" : ""}
                    {row.delta_salinity.toFixed(2)}
                  </td>
                  <td>{row.anomaly_score.toFixed(4)}</td>
                  <td>
                    <span className={row.is_anomaly ? "badge-anomaly" : "badge-normal"}>
                      {row.is_anomaly ? "Anomaly" : "Normal"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </motion.div>
    </>
  );
};

interface BenchmarkAndForecastProps {
  modelInfo: ModelInfoResponse | null;
  forecast: CTDPredictResponse | null;
  forecastLoading: boolean;
  forecastLat: string;
  forecastLon: string;
  onChangeLat: (v: string) => void;
  onChangeLon: (v: string) => void;
  onRunForecast: (e: React.FormEvent) => void;
  loadingModelInfo: boolean;
}

export const BenchmarkAndForecastCharts: React.FC<BenchmarkAndForecastProps> = ({
  modelInfo,
  forecast,
  forecastLoading,
  forecastLat,
  forecastLon,
  onChangeLat,
  onChangeLon,
  onRunForecast,
  loadingModelInfo,
}) => {
  const depthZoneChartData = useMemo(() => {
    const zones = modelInfo?.metrics?.ctd_regression?.by_depth_zone;
    if (!zones) return [];
    const labelMap: Record<string, string> = {
      surface_0_100_dbar: "Surface (0-100)",
      thermocline_100_500_dbar: "Thermocline (100-500)",
      deep_500_plus_dbar: "Deep (500+)",
    };
    return Object.entries(zones).map(([key, val]) => ({
      zone: labelMap[key] || key,
      temp_r2_pct: Number((val.temperature.r2 * 100).toFixed(2)),
      sal_r2_pct: Number((val.salinity.r2 * 100).toFixed(2)),
      temp_rmse: val.temperature.rmse,
      sal_rmse: val.salinity.rmse,
      samples: val.sample_count,
    }));
  }, [modelInfo]);

  return (
    <div className="two-col-grid">
      <motion.div
        className="chart-card"
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, delay: 0.1 }}
      >
        <div className="chart-header">
          <div>
            <h3 className="chart-title">
              <Cpu size={17} color="#0284c7" />
              <span>Real-Time Vertical CTD Forecast</span>
            </h3>
            <p className="chart-subtitle">
              {forecast
                ? `Model v${forecast.model_version} output at ${forecast.latitude.toFixed(2)}°, ${forecast.longitude.toFixed(2)}°`
                : "Predict subsurface Temperature & Salinity across 10–2000 dbar"}
            </p>
          </div>
        </div>

        <form onSubmit={onRunForecast} className="inline-form" style={{ marginBottom: "0.95rem" }}>
          <input
            type="number"
            step="any"
            className="plain-input"
            aria-label="Forecast Latitude"
            placeholder="Latitude (-90..90)"
            value={forecastLat}
            onChange={(e) => onChangeLat(e.target.value)}
          />
          <input
            type="number"
            step="any"
            className="plain-input"
            aria-label="Forecast Longitude"
            placeholder="Longitude (-180..180)"
            value={forecastLon}
            onChange={(e) => onChangeLon(e.target.value)}
          />
          <button
            type="submit"
            className="primary-btn"
            style={{ width: "auto", padding: "0 1.15rem", height: 42 }}
            disabled={forecastLoading}
          >
            {forecastLoading ? <Loader2 size={15} className="spin" /> : <Cpu size={15} />}
            <span>{forecastLoading ? "Predicting..." : "Run ML Forecast"}</span>
          </button>
        </form>

        {forecastLoading ? (
          <div className="skeleton-block" style={{ height: 245, width: "100%" }} />
        ) : forecast && forecast.predictions.length > 0 ? (
          <ResponsiveContainer width="100%" height={255}>
            <ComposedChart data={forecast.predictions} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
              <CartesianGrid stroke="#e0f2fe" strokeDasharray="3 3" />
              <XAxis
                dataKey="pressure"
                tickFormatter={(v) => `${v}m`}
                tick={{ fontSize: 11, fill: "#475569" }}
                stroke="#bae6fd"
              />
              <YAxis
                yAxisId="temp"
                tick={{ fontSize: 11, fill: "#0284c7" }}
                stroke="#bae6fd"
                unit="°C"
              />
              <YAxis
                yAxisId="sal"
                orientation="right"
                domain={["auto", "auto"]}
                tick={{ fontSize: 11, fill: "#0d9488" }}
                stroke="#99f6e4"
              />
              <Tooltip contentStyle={tooltipStyle} labelFormatter={(l) => `Depth: ${l} dbar`} />
              <Legend wrapperStyle={{ fontSize: "0.78rem" }} />
              <Line
                yAxisId="temp"
                type="monotone"
                dataKey="predicted_temperature"
                name="Predicted Temp (°C)"
                stroke="#0284c7"
                strokeWidth={2.5}
                dot={{ r: 3.5, fill: "#0284c7" }}
              />
              <Line
                yAxisId="sal"
                type="monotone"
                dataKey="predicted_salinity"
                name="Predicted Salinity (PSU)"
                stroke="#0d9488"
                strokeWidth={2.2}
                dot={{ r: 3.5, fill: "#0d9488" }}
              />
            </ComposedChart>
          </ResponsiveContainer>
        ) : (
          <div className="empty-state-box" style={{ padding: "1.45rem 1rem" }}>
            <Layers size={24} color="#0284c7" />
            <h4>Ready for Coordinate Inference</h4>
            <p style={{ marginBottom: 0 }}>
              Click <strong>Run ML Forecast</strong> (or select a float) to query <code>/api/v1/ml/predict</code> and
              plot deterministic depth profiles.
            </p>
          </div>
        )}
      </motion.div>

      <motion.div
        className="chart-card"
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, delay: 0.14 }}
      >
        <div className="chart-header">
          <div>
            <h3 className="chart-title">
              <BarChart3 size={17} color="#0284c7" />
              <span>Model Evaluation by Depth Zone</span>
            </h3>
            <p className="chart-subtitle">
              Real unseen-float test R² (%) across {modelInfo?.metrics?.test_rows?.toLocaleString() ?? "—"} ARGO observations
            </p>
          </div>
        </div>

        {loadingModelInfo ? (
          <div className="skeleton-block" style={{ height: 295, width: "100%" }} />
        ) : depthZoneChartData.length === 0 ? (
          <div className="empty-state-box">
            <h4>Model Evaluation Report Unavailable</h4>
            <p style={{ marginBottom: 0 }}>Could not load depth-zone evaluation metrics from backend.</p>
          </div>
        ) : (
          <>
            <ResponsiveContainer width="100%" height={265}>
              <BarChart data={depthZoneChartData} margin={{ top: 8, right: 14, left: 0, bottom: 4 }}>
                <CartesianGrid stroke="#e0f2fe" strokeDasharray="3 3" />
                <XAxis dataKey="zone" tick={{ fontSize: 11, fill: "#475569" }} stroke="#bae6fd" />
                <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11, fill: "#475569" }} stroke="#bae6fd" />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: "0.78rem" }} />
                <Bar dataKey="temp_r2_pct" name="Temperature R² (%)" fill="#0284c7" radius={[6, 6, 0, 0]} />
                <Bar dataKey="sal_r2_pct" name="Salinity R² (%)" fill="#38bdf8" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
            <div className="mini-stat-strip">
              <span className="mini-stat-pill">
                Anomaly ROC-AUC:{" "}
                <strong>{modelInfo?.metrics?.anomaly_detection?.roc_auc_vs_qc_flagged ?? "—"}</strong>
              </span>
              <span className="mini-stat-pill">
                Normal Inlier Rate:{" "}
                <strong>
                  {modelInfo?.metrics?.anomaly_detection?.normal_inlier_rate != null
                    ? `${(modelInfo.metrics.anomaly_detection.normal_inlier_rate * 100).toFixed(2)}%`
                    : "—"}
                </strong>
              </span>
            </div>
          </>
        )}
      </motion.div>
    </div>
  );
};
