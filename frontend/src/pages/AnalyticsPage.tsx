import React, { useEffect, useState } from "react";
import { AlertCircle, Download, FileUp, Loader2, Plus } from "lucide-react";
import {
  ApiError,
  argoService,
  ARGOProfileRead,
  BGCComparisonResponse,
  IngestionJobRead,
  NetCDFIngestionResponse,
} from "../api/client";
import { AppShell } from "../components/AppShell";

export const AnalyticsPage: React.FC = () => {
  const [profiles, setProfiles] = useState<ARGOProfileRead[]>([]);
  const [totalProfiles, setTotalProfiles] = useState(0);
  const [platformFilter, setPlatformFilter] = useState("");
  const [maxPressure, setMaxPressure] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Add measurement form
  const [pPlatform, setPPlatform] = useState("");
  const [pCycle, setPCycle] = useState("1");
  const [pLevel, setPLevel] = useState("0");
  const [pPressure, setPPressure] = useState("10.0");
  const [pTemp, setPTemp] = useState("28.5");
  const [pSal, setPSal] = useState("35.2");
  const [pDoxy, setPDoxy] = useState("205.0");
  const [pChla, setPChla] = useState("0.45");
  const [savingProfile, setSavingProfile] = useState(false);

  // BGC comparison
  const [bgcResult, setBgcResult] = useState<BGCComparisonResponse | null>(null);
  const [comparingBgc, setComparingBgc] = useState(false);

  // NetCDF upload
  const [ncFile, setNcFile] = useState<File | null>(null);
  const [uploadingNc, setUploadingNc] = useState(false);
  const [lastIngest, setLastIngest] = useState<NetCDFIngestionResponse | null>(null);
  const [jobs, setJobs] = useState<IngestionJobRead[]>([]);

  const loadProfilesAndJobs = async () => {
    setLoading(true);
    setError(null);
    try {
      const [profResp, jobList] = await Promise.all([
        argoService.listProfiles({
          platform_number: platformFilter.trim() || undefined,
          max_pressure: maxPressure ? Number(maxPressure) : undefined,
          limit: 50,
        }),
        argoService.listIngestionJobs(10),
      ]);
      setProfiles(profResp.items);
      setTotalProfiles(profResp.total);
      setJobs(jobList);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load profile records.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadProfilesAndJobs();
  }, []);

  const handleAddProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    if (pPlatform.trim().length < 3) {
      setError("Enter a registered parent float platform number.");
      return;
    }

    setSavingProfile(true);
    try {
      const created = await argoService.createProfile({
        platform_number: pPlatform.trim(),
        cycle_number: Number(pCycle),
        level: Number(pLevel),
        pressure: Number(pPressure),
        temperature: Number(pTemp),
        salinity: Number(pSal),
        doxy: pDoxy ? Number(pDoxy) : undefined,
        chla: pChla ? Number(pChla) : undefined,
      });
      setSuccess(`Inserted profile measurement #${created.id} for float ${created.platform_number}.`);
      await loadProfilesAndJobs();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create profile.");
    } finally {
      setSavingProfile(false);
    }
  };

  const handleCompareBGC = async () => {
    setError(null);
    setComparingBgc(true);
    try {
      const platforms = platformFilter.trim() ? [platformFilter.trim()] : [];
      const res = await argoService.compareBGC(platforms, ["temperature", "salinity", "doxy", "chla"]);
      setBgcResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to compute BGC comparison.");
    } finally {
      setComparingBgc(false);
    }
  };

  const handleExportCsv = async () => {
    setError(null);
    try {
      const blob = await argoService.exportProfilesCsv({
        platform_number: platformFilter.trim() || undefined,
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "argo_profiles.csv";
      a.click();
      URL.revokeObjectURL(url);
      setSuccess("Exported ARGO profiles CSV from backend.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "CSV export failed.");
    }
  };

  const handleIngestNetcdf = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    if (!ncFile) {
      setError("Please select a .nc NetCDF file to upload.");
      return;
    }
    if (!ncFile.name.toLowerCase().endsWith(".nc")) {
      setError("Only NetCDF (.nc) files are accepted.");
      return;
    }

    setUploadingNc(true);
    try {
      const res = await argoService.ingestNetcdf(ncFile);
      setLastIngest(res);
      setSuccess(
        `Ingested ${res.file_name}: ${res.profiles_inserted} profiles for float ${res.platform_number}.`,
      );
      setNcFile(null);
      await loadProfilesAndJobs();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "NetCDF ingestion failed.");
    } finally {
      setUploadingNc(false);
    }
  };

  return (
    <AppShell
      title="Profiles, BGC Analytics & NetCDF Ingestion"
      subtitle="Query normalized depth profiles, run Pearson BGC correlations, export CSVs, and ingest real .nc files."
    >
      {error && (
        <div className="alert-error" role="alert">
          <AlertCircle size={17} />
          <span>{error}</span>
        </div>
      )}
      {success && <div className="alert-success">{success}</div>}

      <div className="two-col-grid">
        <form className="surface-card" onSubmit={handleAddProfile}>
          <h3 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: "0.45rem" }}>
            <Plus size={18} />
            <span>Insert Profile Measurement</span>
          </h3>
          <div className="form-grid-2">
            <div className="field-group">
              <label className="field-label" htmlFor="prof-platform">Parent Platform</label>
              <input
                id="prof-platform"
                className="plain-input"
                placeholder="e.g. 2902119"
                value={pPlatform}
                onChange={(e) => setPPlatform(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="prof-cycle">Cycle / Level</label>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.5rem" }}>
                <input
                  id="prof-cycle"
                  type="number"
                  className="plain-input"
                  value={pCycle}
                  onChange={(e) => setPCycle(e.target.value)}
                />
                <input
                  type="number"
                  aria-label="Measurement Level"
                  className="plain-input"
                  value={pLevel}
                  onChange={(e) => setPLevel(e.target.value)}
                />
              </div>
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="prof-pres">Pressure (dbar)</label>
              <input
                id="prof-pres"
                type="number"
                step="any"
                className="plain-input"
                value={pPressure}
                onChange={(e) => setPPressure(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="prof-temp">Temperature (°C)</label>
              <input
                id="prof-temp"
                type="number"
                step="any"
                className="plain-input"
                value={pTemp}
                onChange={(e) => setPTemp(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="prof-sal">Salinity (PSU)</label>
              <input
                id="prof-sal"
                type="number"
                step="any"
                className="plain-input"
                value={pSal}
                onChange={(e) => setPSal(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="prof-doxy">O₂ (μmol/kg) / Chl-a</label>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.5rem" }}>
                <input
                  id="prof-doxy"
                  type="number"
                  step="any"
                  className="plain-input"
                  value={pDoxy}
                  onChange={(e) => setPDoxy(e.target.value)}
                />
                <input
                  type="number"
                  step="any"
                  aria-label="Chlorophyll-a"
                  className="plain-input"
                  value={pChla}
                  onChange={(e) => setPChla(e.target.value)}
                />
              </div>
            </div>
          </div>
          <button type="submit" className="primary-btn" disabled={savingProfile}>
            {savingProfile ? <Loader2 size={17} className="spin" /> : <Plus size={17} />}
            <span>{savingProfile ? "Saving..." : "Save Profile Measurement"}</span>
          </button>
        </form>

        <form className="surface-card" onSubmit={handleIngestNetcdf}>
          <h3 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: "0.45rem" }}>
            <FileUp size={18} />
            <span>NetCDF (.nc) Ingestion Pipeline</span>
          </h3>
          <p style={{ color: "#475569", fontSize: "0.9rem", marginTop: 0 }}>
            Upload an official ARGO NetCDF profile file to parse CTD/BGC levels and persist them atomically to SQLite.
          </p>
          <div className="field-group">
            <label className="field-label" htmlFor="nc-upload">Select NetCDF File (.nc)</label>
            <input
              id="nc-upload"
              type="file"
              accept=".nc"
              className="plain-input"
              style={{ paddingTop: "0.45rem" }}
              onChange={(e) => setNcFile(e.target.files?.[0] || null)}
            />
          </div>
          <button type="submit" className="primary-btn" disabled={uploadingNc}>
            {uploadingNc ? <Loader2 size={17} className="spin" /> : <FileUp size={17} />}
            <span>{uploadingNc ? "Ingesting NetCDF..." : "Upload & Ingest .nc File"}</span>
          </button>

          {lastIngest && (
            <div className="alert-success" style={{ marginTop: "0.9rem", marginBottom: 0 }}>
              Job #{lastIngest.ingestion_job_id}: Platform <strong>{lastIngest.platform_number}</strong> •{" "}
              {lastIngest.profiles_inserted} profiles, {lastIngest.trajectories_inserted} trajectories
            </div>
          )}

          {jobs.length > 0 && (
            <div className="table-wrap" style={{ marginTop: "1rem" }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>File</th>
                    <th>Platform</th>
                    <th>Profiles</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {jobs.map((j) => (
                    <tr key={j.id}>
                      <td>{j.file_name}</td>
                      <td>{j.platform_number || "—"}</td>
                      <td>{j.profiles_inserted}</td>
                      <td><span className="role-pill">{j.status}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </form>
      </div>

      <div className="surface-card">
        <div className="card-top-row">
          <h3 style={{ margin: 0 }}>Persisted Profile Measurements ({totalProfiles})</h3>
          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
            <input
              className="plain-input"
              aria-label="Filter profiles by platform"
              style={{ width: 150, height: 36 }}
              placeholder="Platform..."
              value={platformFilter}
              onChange={(e) => setPlatformFilter(e.target.value)}
            />
            <input
              type="number"
              aria-label="Maximum pressure filter in dbar"
              className="plain-input"
              style={{ width: 150, height: 36 }}
              placeholder="Max dbar..."
              value={maxPressure}
              onChange={(e) => setMaxPressure(e.target.value)}
            />
            <button type="button" className="secondary-btn" onClick={() => void loadProfilesAndJobs()}>
              Apply Filters
            </button>
            <button
              type="button"
              className="secondary-btn"
              disabled={comparingBgc}
              onClick={() => void handleCompareBGC()}
            >
              {comparingBgc ? <Loader2 size={14} className="spin" /> : null}
              <span>Run BGC Correlations</span>
            </button>
            <button type="button" className="secondary-btn" onClick={() => void handleExportCsv()}>
              <Download size={14} />
              <span>Export CSV</span>
            </button>
          </div>
        </div>

        {loading ? (
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", color: "#0369a1" }}>
            <Loader2 size={17} className="spin" />
            <span>Loading depth profiles...</span>
          </div>
        ) : profiles.length === 0 ? (
          <p style={{ color: "#64748b", margin: 0 }}>No profile records found for the current filters.</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Platform</th>
                  <th>Cycle</th>
                  <th>Pressure</th>
                  <th>Temp (°C)</th>
                  <th>Salinity (PSU)</th>
                  <th>O₂</th>
                  <th>Chl-a</th>
                </tr>
              </thead>
              <tbody>
                {profiles.map((p) => (
                  <tr key={p.id}>
                    <td><strong>{p.platform_number}</strong></td>
                    <td>#{p.cycle_number}</td>
                    <td>{p.pressure ?? "—"} dbar</td>
                    <td>{p.temperature ?? "—"}</td>
                    <td>{p.salinity ?? "—"}</td>
                    <td>{p.doxy ?? "—"}</td>
                    <td>{p.chla ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {bgcResult && (
        <div className="surface-card">
          <h3 style={{ marginTop: 0 }}>
            BGC Parameter Correlations ({bgcResult.total_samples} samples across {bgcResult.platforms.length} platform(s))
          </h3>
          {bgcResult.total_samples === 0 ? (
            <p style={{ color: "#64748b", margin: 0 }}>No samples available for BGC correlation.</p>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Parameter</th>
                    {bgcResult.parameters.map((col) => (
                      <th key={col}>{col}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {bgcResult.parameters.map((rowParam) => (
                    <tr key={rowParam}>
                      <td><strong>{rowParam}</strong></td>
                      {bgcResult.parameters.map((colParam) => {
                        const val = bgcResult.correlations?.[rowParam]?.[colParam];
                        return <td key={colParam}>{val != null ? val.toFixed(3) : "—"}</td>;
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
};
