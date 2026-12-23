import React, { useEffect, useState } from "react";
import { AlertCircle, Compass, Loader2, MapPin, Plus, Trash2 } from "lucide-react";
import {
  ApiError,
  argoService,
  ARGOFloatRead,
  ProximitySearchResponse,
  TrajectoryRead,
} from "../api/client";
import { AppShell } from "../components/AppShell";
import { useAuth } from "../context/AuthContext";

export const FloatsPage: React.FC = () => {
  const { user } = useAuth();
  const canDelete = user?.role === "analyst" || user?.role === "admin";

  const [floats, setFloats] = useState<ARGOFloatRead[]>([]);
  const [oceanFilter, setOceanFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Register Float form
  const [platformNumber, setPlatformNumber] = useState("");
  const [ocean, setOcean] = useState("Indian Ocean");
  const [institution, setInstitution] = useState("INCOIS");
  const [dataCenter, setDataCenter] = useState("INCOIS");
  const [latitude, setLatitude] = useState("15.5");
  const [longitude, setLongitude] = useState("72.3");
  const [creating, setCreating] = useState(false);

  // Proximity search
  const [targetLat, setTargetLat] = useState("9.93");
  const [targetLon, setTargetLon] = useState("76.26");
  const [radiusKm, setRadiusKm] = useState("1000");
  const [searchingNearby, setSearchingNearby] = useState(false);
  const [nearbyResult, setNearbyResult] = useState<ProximitySearchResponse | null>(null);

  // Trajectory inspection
  const [selectedPlatform, setSelectedPlatform] = useState("");
  const [trajectories, setTrajectories] = useState<TrajectoryRead[]>([]);
  const [trajCycle, setTrajCycle] = useState("1");
  const [trajLat, setTrajLat] = useState("15.6");
  const [trajLon, setTrajLon] = useState("72.4");
  const [addingTraj, setAddingTraj] = useState(false);

  const loadFloats = async (filterValue = oceanFilter) => {
    setLoading(true);
    setError(null);
    try {
      const resp = await argoService.listFloats({
        ocean: filterValue.trim() || undefined,
        limit: 50,
      });
      setFloats(resp.items);
      if (resp.items.length > 0 && !selectedPlatform) {
        setSelectedPlatform(resp.items[0].platform_number);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load ARGO floats.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadFloats("");
  }, []);

  useEffect(() => {
    if (!selectedPlatform) return;
    void argoService
      .listTrajectories(selectedPlatform)
      .then(setTrajectories)
      .catch(() => setTrajectories([]));
  }, [selectedPlatform]);

  const handleCreateFloat = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    const latNum = Number(latitude);
    const lonNum = Number(longitude);
    if (platformNumber.trim().length < 3) {
      setError("Platform number must be at least 3 characters.");
      return;
    }
    if (Number.isNaN(latNum) || latNum < -90 || latNum > 90) {
      setError("Latitude must be between -90 and 90.");
      return;
    }
    if (Number.isNaN(lonNum) || lonNum < -180 || lonNum > 180) {
      setError("Longitude must be between -180 and 180.");
      return;
    }

    setCreating(true);
    try {
      const created = await argoService.createFloat({
        platform_number: platformNumber.trim(),
        ocean: ocean.trim() || "Indian Ocean",
        institution: institution.trim() || undefined,
        data_center: dataCenter.trim() || undefined,
        latitude: latNum,
        longitude: lonNum,
      });
      setSuccess(`Registered ARGO float ${created.platform_number}.`);
      setPlatformNumber("");
      setSelectedPlatform(created.platform_number);
      await loadFloats();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not register float.");
    } finally {
      setCreating(false);
    }
  };

  const handleStatusChange = async (platform: string, nextStatus: string) => {
    setError(null);
    setSuccess(null);
    try {
      const updated = await argoService.updateFloatStatus(platform, nextStatus);
      setFloats((prev) => prev.map((f) => (f.platform_number === platform ? updated : f)));
      setSuccess(`Updated ${platform} status to ${updated.status}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update float status.");
    }
  };

  const handleDeleteFloat = async (platform: string) => {
    setError(null);
    setSuccess(null);
    try {
      await argoService.deleteFloat(platform);
      setFloats((prev) => prev.filter((f) => f.platform_number !== platform));
      setSuccess(`Deleted float ${platform}.`);
      if (selectedPlatform === platform) {
        setSelectedPlatform("");
        setTrajectories([]);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Delete failed.");
    }
  };

  const handleProximitySearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const lat = Number(targetLat);
    const lon = Number(targetLon);
    const rad = Number(radiusKm);
    if (Number.isNaN(lat) || lat < -90 || lat > 90 || Number.isNaN(lon) || lon < -180 || lon > 180) {
      setError("Enter valid target latitude (-90..90) and longitude (-180..180).");
      return;
    }
    if (Number.isNaN(rad) || rad <= 0) {
      setError("Search radius must be greater than 0 km.");
      return;
    }

    setSearchingNearby(true);
    try {
      const res = await argoService.findNearbyFloats({
        latitude: lat,
        longitude: lon,
        radius_km: rad,
      });
      setNearbyResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Proximity search failed.");
    } finally {
      setSearchingNearby(false);
    }
  };

  const handleAddTrajectory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPlatform) return;
    setError(null);
    setSuccess(null);

    const cycle = Number(trajCycle);
    const lat = Number(trajLat);
    const lon = Number(trajLon);
    if (!Number.isInteger(cycle) || cycle < 0 || Number.isNaN(lat) || Number.isNaN(lon)) {
      setError("Provide a valid non-negative integer cycle and coordinates.");
      return;
    }

    setAddingTraj(true);
    try {
      const added = await argoService.addTrajectory(selectedPlatform, {
        cycle_number: cycle,
        latitude: lat,
        longitude: lon,
        juld: new Date().toISOString(),
      });
      setTrajectories((prev) => [...prev, added]);
      setSuccess(`Recorded trajectory cycle #${cycle} for float ${selectedPlatform}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to add trajectory point.");
    } finally {
      setAddingTraj(false);
    }
  };

  return (
    <AppShell
      title="ARGO Floats, Proximity & Trajectories"
      subtitle="Create, filter, update, and locate persisted ARGO autonomous floats using real geodesic calculations."
    >
      {error && (
        <div className="alert-error" role="alert">
          <AlertCircle size={17} />
          <span>{error}</span>
        </div>
      )}
      {success && <div className="alert-success">{success}</div>}

      <div className="two-col-grid">
        <form className="surface-card" onSubmit={handleCreateFloat}>
          <h3 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: "0.45rem" }}>
            <Plus size={18} />
            <span>Register New ARGO Float</span>
          </h3>
          <div className="form-grid-2">
            <div className="field-group">
              <label className="field-label" htmlFor="float-platform">Platform Number</label>
              <input
                id="float-platform"
                className="plain-input"
                placeholder="e.g. 2902119"
                value={platformNumber}
                onChange={(e) => setPlatformNumber(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="float-ocean">Ocean Basin</label>
              <input
                id="float-ocean"
                className="plain-input"
                value={ocean}
                onChange={(e) => setOcean(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="float-inst">Institution</label>
              <input
                id="float-inst"
                className="plain-input"
                value={institution}
                onChange={(e) => setInstitution(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="float-dc">Data Center</label>
              <input
                id="float-dc"
                className="plain-input"
                value={dataCenter}
                onChange={(e) => setDataCenter(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="float-lat">Latitude (°)</label>
              <input
                id="float-lat"
                type="number"
                step="any"
                className="plain-input"
                value={latitude}
                onChange={(e) => setLatitude(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="float-lon">Longitude (°)</label>
              <input
                id="float-lon"
                type="number"
                step="any"
                className="plain-input"
                value={longitude}
                onChange={(e) => setLongitude(e.target.value)}
              />
            </div>
          </div>
          <button type="submit" className="primary-btn" disabled={creating}>
            {creating ? <Loader2 size={17} className="spin" /> : <Plus size={17} />}
            <span>{creating ? "Saving..." : "Save Float to SQLite"}</span>
          </button>
        </form>

        <form className="surface-card" onSubmit={handleProximitySearch}>
          <h3 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: "0.45rem" }}>
            <MapPin size={18} />
            <span>Haversine Proximity Search</span>
          </h3>
          <div className="form-grid-3">
            <div className="field-group">
              <label className="field-label" htmlFor="prox-lat">Target Lat (°)</label>
              <input
                id="prox-lat"
                type="number"
                step="any"
                className="plain-input"
                value={targetLat}
                onChange={(e) => setTargetLat(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="prox-lon">Target Lon (°)</label>
              <input
                id="prox-lon"
                type="number"
                step="any"
                className="plain-input"
                value={targetLon}
                onChange={(e) => setTargetLon(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="prox-rad">Radius (km)</label>
              <input
                id="prox-rad"
                type="number"
                step="any"
                className="plain-input"
                value={radiusKm}
                onChange={(e) => setRadiusKm(e.target.value)}
              />
            </div>
          </div>
          <button type="submit" className="primary-btn" disabled={searchingNearby}>
            {searchingNearby ? <Loader2 size={17} className="spin" /> : <Compass size={17} />}
            <span>{searchingNearby ? "Calculating Distances..." : "Find Nearby Floats"}</span>
          </button>

          {nearbyResult && (
            <div style={{ marginTop: "1rem" }}>
              <div style={{ fontSize: "0.84rem", fontWeight: 600, color: "#0369a1", marginBottom: "0.5rem" }}>
                Found {nearbyResult.count} float(s) within {nearbyResult.radius_km} km
              </div>
              {nearbyResult.floats.length > 0 && (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Platform</th>
                        <th>Distance</th>
                        <th>Drift ETA</th>
                      </tr>
                    </thead>
                    <tbody>
                      {nearbyResult.floats.map((item) => (
                        <tr key={item.platform_number}>
                          <td><strong>{item.platform_number}</strong></td>
                          <td>{item.distance_km} km</td>
                          <td>{item.estimated_eta_hours} hrs</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </form>
      </div>

      <div className="surface-card">
        <div className="card-top-row">
          <h3 style={{ margin: 0 }}>Registered Floats Directory ({floats.length})</h3>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <input
              className="plain-input"
              aria-label="Filter floats by ocean basin"
              style={{ width: 210, height: 36 }}
              placeholder="Filter by ocean..."
              value={oceanFilter}
              onChange={(e) => setOceanFilter(e.target.value)}
            />
            <button type="button" className="secondary-btn" onClick={() => void loadFloats(oceanFilter)}>
              Filter
            </button>
          </div>
        </div>

        {loading ? (
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", color: "#0369a1" }}>
            <Loader2 size={17} className="spin" />
            <span>Loading floats from database...</span>
          </div>
        ) : floats.length === 0 ? (
          <p style={{ color: "#64748b", margin: 0 }}>No floats matched your filter.</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Platform</th>
                  <th>Ocean</th>
                  <th>Institution</th>
                  <th>Coordinates</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {floats.map((f) => (
                  <tr key={f.id}>
                    <td>
                      <button
                        type="button"
                        className="link-btn"
                        onClick={() => setSelectedPlatform(f.platform_number)}
                      >
                        {f.platform_number}
                      </button>
                    </td>
                    <td>{f.ocean}</td>
                    <td>{f.institution || "—"}</td>
                    <td>
                      {f.latitude != null && f.longitude != null
                        ? `${f.latitude.toFixed(2)}°, ${f.longitude.toFixed(2)}°`
                        : "—"}
                    </td>
                    <td>
                      <select
                        value={f.status}
                        className="compact-select"
                        onChange={(e) => void handleStatusChange(f.platform_number, e.target.value)}
                      >
                        <option value="Active">Active</option>
                        <option value="Maintenance">Maintenance</option>
                        <option value="Inactive">Inactive</option>
                        <option value="Retired">Retired</option>
                      </select>
                    </td>
                    <td>
                      {canDelete ? (
                        <button
                          type="button"
                          className="secondary-btn"
                          onClick={() => void handleDeleteFloat(f.platform_number)}
                        >
                          <Trash2 size={14} />
                          <span>Delete</span>
                        </button>
                      ) : (
                        <span style={{ fontSize: "0.78rem", color: "#64748b" }}>Analyst/Admin only</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {selectedPlatform && (
        <div className="surface-card">
          <h3 style={{ marginTop: 0 }}>Trajectory Track — Float {selectedPlatform}</h3>
          <form className="inline-form" onSubmit={handleAddTrajectory}>
            <input
              type="number"
              className="plain-input"
              placeholder="Cycle"
              value={trajCycle}
              onChange={(e) => setTrajCycle(e.target.value)}
            />
            <input
              type="number"
              step="any"
              className="plain-input"
              placeholder="Latitude"
              value={trajLat}
              onChange={(e) => setTrajLat(e.target.value)}
            />
            <input
              type="number"
              step="any"
              className="plain-input"
              placeholder="Longitude"
              value={trajLon}
              onChange={(e) => setTrajLon(e.target.value)}
            />
            <button type="submit" className="secondary-btn" disabled={addingTraj}>
              {addingTraj ? <Loader2 size={15} className="spin" /> : <Plus size={15} />}
              <span>Add Point</span>
            </button>
          </form>

          {trajectories.length === 0 ? (
            <p style={{ color: "#64748b", margin: "0.75rem 0 0 0" }}>No trajectory points recorded yet.</p>
          ) : (
            <div className="table-wrap" style={{ marginTop: "0.85rem" }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Cycle</th>
                    <th>Latitude</th>
                    <th>Longitude</th>
                    <th>Timestamp</th>
                  </tr>
                </thead>
                <tbody>
                  {trajectories.map((t) => (
                    <tr key={t.id}>
                      <td>#{t.cycle_number}</td>
                      <td>{t.latitude.toFixed(3)}°</td>
                      <td>{t.longitude.toFixed(3)}°</td>
                      <td>{new Date(t.juld).toLocaleString()}</td>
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
