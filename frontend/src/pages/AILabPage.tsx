import React, { useEffect, useState } from "react";
import { AlertCircle, Cpu, Loader2, Search, ShieldAlert } from "lucide-react";
import {
  AnomalyDetectResponse,
  ApiError,
  CTDPredictResponse,
  mlService,
  ModelInfoResponse,
  NLQueryResponse,
  QueryLogRead,
  queryService,
} from "../api/client";
import { AppShell } from "../components/AppShell";

export const AILabPage: React.FC = () => {
  const [error, setError] = useState<string | null>(null);

  // NL Query state
  const [nlQuery, setNlQuery] = useState("Show shallow temperature and salinity profiles in the Indian Ocean");
  const [queryLoading, setQueryLoading] = useState(false);
  const [queryResult, setQueryResult] = useState<NLQueryResponse | null>(null);
  const [queryHistory, setQueryHistory] = useState<QueryLogRead[]>([]);

  // ML CTD Predictor state
  const [predLat, setPredLat] = useState("15.0");
  const [predLon, setPredLon] = useState("72.0");
  const [predPressures, setPredPressures] = useState("10, 50, 100, 250, 500, 1000, 1500");
  const [predLoading, setPredLoading] = useState(false);
  const [predResult, setPredResult] = useState<CTDPredictResponse | null>(null);

  // ML Anomaly Detector state
  const [anomLat, setAnomLat] = useState("15.0");
  const [anomLon, setAnomLon] = useState("72.0");
  const [anomPres, setAnomPres] = useState("1500");
  const [anomTemp, setAnomTemp] = useState("29.0");
  const [anomSal, setAnomSal] = useState("29.5");
  const [anomLoading, setAnomLoading] = useState(false);
  const [anomResult, setAnomResult] = useState<AnomalyDetectResponse | null>(null);

  // Model Info
  const [modelInfo, setModelInfo] = useState<ModelInfoResponse | null>(null);

  useEffect(() => {
    void Promise.all([queryService.getHistory(10), mlService.getModelInfo()])
      .then(([hist, info]) => {
        setQueryHistory(hist);
        setModelInfo(info);
      })
      .catch(() => {
        // handled cleanly via individual user actions if needed
      });
  }, []);

  const handleRunNLQuery = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (nlQuery.trim().length < 3) {
      setError("Enter a natural-language query of at least 3 characters.");
      return;
    }

    setQueryLoading(true);
    try {
      const res = await queryService.analyzeQuery(nlQuery.trim(), 50);
      setQueryResult(res);
      const hist = await queryService.getHistory(10);
      setQueryHistory(hist);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Query execution failed.");
    } finally {
      setQueryLoading(false);
    }
  };

  const handlePredictCTD = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const lat = Number(predLat);
    const lon = Number(predLon);
    const pressures = predPressures
      .split(",")
      .map((s) => Number(s.trim()))
      .filter((n) => !Number.isNaN(n) && n >= 0 && n <= 2500);

    if (Number.isNaN(lat) || lat < -90 || lat > 90 || Number.isNaN(lon) || lon < -180 || lon > 180) {
      setError("Provide valid latitude (-90..90) and longitude (-180..180).");
      return;
    }
    if (pressures.length === 0) {
      setError("Provide at least one pressure depth between 0 and 2500 dbar.");
      return;
    }

    setPredLoading(true);
    try {
      const res = await mlService.predictProfile({ latitude: lat, longitude: lon, pressures });
      setPredResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "ML prediction failed.");
    } finally {
      setPredLoading(false);
    }
  };

  const handleDetectAnomaly = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setAnomLoading(true);
    try {
      const res = await mlService.detectAnomaly({
        latitude: Number(anomLat),
        longitude: Number(anomLon),
        pressure: Number(anomPres),
        temperature: Number(anomTemp),
        salinity: Number(anomSal),
      });
      setAnomResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Anomaly detection failed.");
    } finally {
      setAnomLoading(false);
    }
  };

  return (
    <AppShell
      title="Natural-Language SQL & ML Inference Lab"
      subtitle="Execute natural-language queries against SQLite and run real HistGradientBoosting & IsolationForest inference."
    >
      {error && (
        <div className="alert-error" role="alert">
          <AlertCircle size={17} />
          <span>{error}</span>
        </div>
      )}

      <div className="surface-card">
        <h3 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: "0.45rem" }}>
          <Search size={18} />
          <span>Natural-Language Ocean Query Engine</span>
        </h3>
        <form onSubmit={handleRunNLQuery} className="inline-form">
          <input
            className="plain-input"
            style={{ flex: 1 }}
            value={nlQuery}
            onChange={(e) => setNlQuery(e.target.value)}
            placeholder="Ask about temperature, salinity, shallow/deep depth, or platform number..."
          />
          <button type="submit" className="primary-btn" style={{ width: "auto", padding: "0 1.35rem" }} disabled={queryLoading}>
            {queryLoading ? <Loader2 size={16} className="spin" /> : <Search size={16} />}
            <span>{queryLoading ? "Querying..." : "Run Query"}</span>
          </button>
        </form>

        {queryResult && (
          <div style={{ marginTop: "1rem" }}>
            <div className="alert-success">
              <strong>Insights ({queryResult.llm_provider}):</strong> {queryResult.insights}
            </div>
            <pre className="sql-preview">{queryResult.generated_sql}</pre>
            <div style={{ fontSize: "0.82rem", color: "#64748b", marginTop: "0.4rem" }}>
              Returned {queryResult.row_count} row(s) in {queryResult.execution_time_ms} ms
            </div>
          </div>
        )}
      </div>

      <div className="two-col-grid">
        <form className="surface-card" onSubmit={handlePredictCTD}>
          <h3 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: "0.45rem" }}>
            <Cpu size={18} />
            <span>ML Subsurface CTD Predictor</span>
          </h3>
          <div className="form-grid-2">
            <div className="field-group">
              <label className="field-label" htmlFor="ml-lat">Latitude (°)</label>
              <input
                id="ml-lat"
                type="number"
                step="any"
                className="plain-input"
                value={predLat}
                onChange={(e) => setPredLat(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="ml-lon">Longitude (°)</label>
              <input
                id="ml-lon"
                type="number"
                step="any"
                className="plain-input"
                value={predLon}
                onChange={(e) => setPredLon(e.target.value)}
              />
            </div>
          </div>
          <div className="field-group">
            <label className="field-label" htmlFor="ml-pres">Pressures (dbar, comma-separated)</label>
            <input
              id="ml-pres"
              className="plain-input"
              value={predPressures}
              onChange={(e) => setPredPressures(e.target.value)}
            />
          </div>
          <button type="submit" className="primary-btn" disabled={predLoading}>
            {predLoading ? <Loader2 size={17} className="spin" /> : <Cpu size={17} />}
            <span>{predLoading ? "Predicting..." : "Predict Vertical Profile"}</span>
          </button>

          {predResult && (
            <div className="table-wrap" style={{ marginTop: "1rem" }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Pressure</th>
                    <th>Pred. Temp</th>
                    <th>Pred. Salinity</th>
                  </tr>
                </thead>
                <tbody>
                  {predResult.predictions.map((pt) => (
                    <tr key={pt.pressure}>
                      <td>{pt.pressure} dbar</td>
                      <td><strong>{pt.predicted_temperature.toFixed(2)} °C</strong></td>
                      <td>{pt.predicted_salinity.toFixed(3)} PSU</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </form>

        <form className="surface-card" onSubmit={handleDetectAnomaly}>
          <h3 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: "0.45rem" }}>
            <ShieldAlert size={18} />
            <span>ML Anomaly Screening</span>
          </h3>
          <div className="form-grid-3">
            <div className="field-group">
              <label className="field-label" htmlFor="an-lat">Lat (°)</label>
              <input id="an-lat" type="number" step="any" className="plain-input" value={anomLat} onChange={(e) => setAnomLat(e.target.value)} />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="an-lon">Lon (°)</label>
              <input id="an-lon" type="number" step="any" className="plain-input" value={anomLon} onChange={(e) => setAnomLon(e.target.value)} />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="an-pres">Pressure</label>
              <input id="an-pres" type="number" step="any" className="plain-input" value={anomPres} onChange={(e) => setAnomPres(e.target.value)} />
            </div>
          </div>
          <div className="form-grid-2">
            <div className="field-group">
              <label className="field-label" htmlFor="an-temp">Observed Temp (°C)</label>
              <input id="an-temp" type="number" step="any" className="plain-input" value={anomTemp} onChange={(e) => setAnomTemp(e.target.value)} />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="an-sal">Observed Salinity (PSU)</label>
              <input id="an-sal" type="number" step="any" className="plain-input" value={anomSal} onChange={(e) => setAnomSal(e.target.value)} />
            </div>
          </div>
          <button type="submit" className="primary-btn" disabled={anomLoading}>
            {anomLoading ? <Loader2 size={17} className="spin" /> : <ShieldAlert size={17} />}
            <span>{anomLoading ? "Scoring..." : "Run Anomaly Detection"}</span>
          </button>

          {anomResult && (
            <div className={anomResult.is_anomaly ? "alert-error" : "alert-success"} style={{ marginTop: "1rem", marginBottom: 0 }}>
              <div>
                <strong>{anomResult.is_anomaly ? "Anomaly Detected" : "Normal Profile"}</strong> (score{" "}
                {anomResult.anomaly_score}) — Expected {anomResult.expected_temperature}°C / {anomResult.expected_salinity} PSU (ΔT{" "}
                {anomResult.delta_temperature > 0 ? "+" : ""}
                {anomResult.delta_temperature}°C, ΔS {anomResult.delta_salinity > 0 ? "+" : ""}
                {anomResult.delta_salinity} PSU)
              </div>
            </div>
          )}
        </form>
      </div>

      {modelInfo && (
        <div className="surface-card">
          <h3 style={{ marginTop: 0 }}>
            Trained Model Performance &amp; Limitations (v{modelInfo.metadata.model_version})
          </h3>
          <div className="kpi-grid" style={{ marginBottom: "1rem" }}>
            <div className="surface-card" style={{ marginBottom: 0, background: "#f8fbff" }}>
              <div className="kpi-label">Train / Test Rows</div>
              <div className="kpi-value" style={{ fontSize: "1.2rem" }}>
                {modelInfo.metrics.train_rows?.toLocaleString()} / {modelInfo.metrics.test_rows?.toLocaleString()}
              </div>
              <div className="kpi-sub">Float-grouped split</div>
            </div>
            <div className="surface-card" style={{ marginBottom: 0, background: "#f8fbff" }}>
              <div className="kpi-label">Temp RMSE / R²</div>
              <div className="kpi-value" style={{ fontSize: "1.2rem" }}>
                {modelInfo.metrics.ctd_regression?.overall?.temperature?.rmse}°C /{" "}
                {modelInfo.metrics.ctd_regression?.overall?.temperature?.r2}
              </div>
              <div className="kpi-sub">Unseen test floats</div>
            </div>
            <div className="surface-card" style={{ marginBottom: 0, background: "#f8fbff" }}>
              <div className="kpi-label">Salinity RMSE / R²</div>
              <div className="kpi-value" style={{ fontSize: "1.2rem" }}>
                {modelInfo.metrics.ctd_regression?.overall?.salinity?.rmse} PSU /{" "}
                {modelInfo.metrics.ctd_regression?.overall?.salinity?.r2}
              </div>
              <div className="kpi-sub">Unseen test floats</div>
            </div>
            <div className="surface-card" style={{ marginBottom: 0, background: "#f8fbff" }}>
              <div className="kpi-label">Anomaly ROC-AUC</div>
              <div className="kpi-value" style={{ fontSize: "1.2rem" }}>
                {modelInfo.metrics.anomaly_detection?.roc_auc_vs_qc_flagged}
              </div>
              <div className="kpi-sub">
                Normal specificity {((modelInfo.metrics.anomaly_detection?.normal_inlier_rate ?? 0) * 100).toFixed(1)}%
              </div>
            </div>
          </div>
          <ul style={{ margin: 0, paddingLeft: "1.2rem", color: "#475569", fontSize: "0.88rem", lineHeight: 1.6 }}>
            {(modelInfo.metadata.limitations || []).map((lim) => (
              <li key={lim}>{lim}</li>
            ))}
          </ul>
        </div>
      )}

      {queryHistory.length > 0 && (
        <div className="surface-card">
          <h3 style={{ marginTop: 0 }}>Query Audit History</h3>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Query</th>
                  <th>Rows</th>
                  <th>Latency</th>
                  <th>Executed At</th>
                </tr>
              </thead>
              <tbody>
                {queryHistory.map((q) => (
                  <tr key={q.id}>
                    <td>{q.user_query}</td>
                    <td>{q.row_count}</td>
                    <td>{q.execution_time_ms} ms</td>
                    <td>{new Date(q.created_at).toLocaleString()}</td>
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
