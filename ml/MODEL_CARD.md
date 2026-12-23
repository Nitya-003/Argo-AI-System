# ARGO AI System — ML Model Card & Technical Documentation

## 1. Problem Analysis & Architecture Selection

ARGO autonomous floats continuously profile the upper 2,000 meters of the Indian Ocean, measuring pressure (`pres`), temperature (`temp`), and practical salinity (`psal`) across space and time. To provide real, deterministic, data-driven intelligence for the ARGO AI System without synthetic heuristics or random predictions, two complementary `scikit-learn` models are trained on real Indian Ocean observations:

1. **Subsurface Ocean State Estimator (`ctd_regressor.joblib`)**
   - **Architecture**: `MultiOutputRegressor(HistGradientBoostingRegressor)` (`max_iter=300`, `learning_rate=0.06`, `max_leaf_nodes=63`, `min_samples_leaf=30`, `l2_regularization=0.1`).
   - **Rationale**: Ocean temperature and salinity exhibit strong non-linear depth gradients (surface mixed layer, sharp thermocline/halocline, stable deep water) combined with regional spatial regimes (e.g., higher-salinity Arabian Sea vs. river-freshened Bay of Bengal) and seasonal monsoon cycles. Histogram-based gradient boosting captures these non-linear interactions cleanly and runs sub-millisecond deterministic inference.
   - **Inputs**: `latitude`, `longitude`, `pressure`, `log1p_pressure`, `day_of_year_sin`, `day_of_year_cos`.
   - **Targets**: `temperature` (°C), `salinity` (PSU).

2. **Oceanographic Profile Anomaly Detector (`anomaly_detector.joblib`)**
   - **Architecture**: `Pipeline([StandardScaler(), IsolationForest(n_estimators=200, contamination=0.02)])` trained on physical coordinates + **5-fold float-grouped out-of-fold CTD residuals** (`residual_temperature`, `residual_salinity`) against the CTD estimator.
   - **Rationale**: Eliminates depth-sampling density bias (since ~65% of ARGO levels are >500 dbar) and detects unusual thermohaline combinations or sensor drift relative to expected regional vertical profiles.
   - **Inputs**: `pressure`, `temperature`, `salinity`, `residual_temperature`, `residual_salinity`.

---

## 2. Dataset Provenance & Split Strategy

- **Source**: Official IFREMER ARGO ERDDAP (`https://erddap.ifremer.fr/erddap/tabledap/ArgoFloats.csv`)
- **Spatial & Temporal Scope**: Indian Ocean (`25°S–25°N`, `45°E–105°E`, `0–2,000 dbar`) across 4 seasonal 2024 windows (`Jan`, `Apr`, `Jul`, `Oct`).
- **Dataset Size**:
  - Total raw observations downloaded: `497,128` rows across `276` platforms (`data/raw/indian_ocean_argo_real.csv`).
  - Clean QC (`1` Good / `2` Probably Good) rows after physical bounds check: `421,578` rows.
  - Real QC-flagged (`3` Probably Bad / `4` Bad) rows held aside for anomaly evaluation: `58,573` rows.
- **Leakage-Free Validation Split**:
  - `GroupShuffleSplit(test_size=0.2, group_by=platform_number)`:
    - **Train**: `334,129` rows (`187` floats)
    - **Unseen Test**: `87,449` rows (`47` completely unseen floats)

---

## 3. Observed Evaluation Performance

### A. CTD Subsurface Estimator (Unseen Float Test Set, `n = 87,449`)

| Scope | Samples | Temp RMSE (°C) | Temp MAE (°C) | Temp $R^2$ | Salinity RMSE (PSU) | Salinity MAE (PSU) | Salinity $R^2$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Overall (0–2,000 dbar)** | 87,449 | **0.7749** | **0.4596** | **0.9870** | **0.1539** | **0.0744** | **0.9139** |
| Surface (`0–100 dbar`) | 7,207 | 1.4581 | 1.0318 | 0.7463 | 0.2781 | 0.1800 | 0.9167 |
| Thermocline (`100–500 dbar`) | 23,633 | 1.1513 | 0.8235 | 0.9079 | 0.1828 | 0.1082 | 0.8935 |
| Deep Ocean (`500+ dbar`) | 56,609 | 0.3220 | 0.2348 | 0.9841 | 0.1131 | 0.0469 | 0.8633 |

### B. Anomaly Detector (Unseen Normal vs. Real QC-Flagged Profiles)

- **Unseen Normal (`QC 1/2`, `n = 87,449`)**:
  - Inlier rate (specificity): `97.88%`
  - False positive rate: `2.12%` (aligned with `contamination=0.02`)
  - Mean decision score: `0.1665` (`p05 = 0.0333`)
- **Real QC-Flagged (`QC 3/4`, `n = 58,573`)**:
  - ROC-AUC against real QC-flagged rows: `0.7488`
  - Detection rate at 2% contamination: `40.82%` (up from `3.21%` prior to out-of-fold residual features)

---

## 4. Documented Limitations & Operational Guidance

1. **Geographic & Depth Boundaries**: Trained exclusively on 2024 Indian Ocean profiles (`25°S–25°N`, `45°E–105°E`, `0–2,000 dbar`). Predictions outside this domain rely on tree-leaf extrapolation and should not be treated as valid oceanographic estimates.
2. **Surface Mixing & Mesoscale Variability**: Error is highest in the upper `0–100 dbar` (`Temp RMSE 1.46 °C`, `Salinity RMSE 0.28 PSU`) because air-sea heat flux, tropical cyclones, eddies, and monsoon freshwater plumes vary strongly at short time scales not captured by day-of-year and coordinates alone.
3. **No Inter-Annual Climate State**: Features encode cyclical day-of-year seasonality rather than El Niño–Southern Oscillation (ENSO) or Indian Ocean Dipole (IOD) indices; inter-annual anomalies are not modeled.
4. **Point-Wise Anomaly Detector vs. Delayed-Mode QC**: An `ROC-AUC` of `0.7488` (`40.82%` recall at `2.12%` false positive rate) against real ARGO `QC 3/4` flags reflects that some real sensor drifts or flags involve subtle offsets (`0.05–0.15 PSU`) or vertical-gradient spikes not visible to a single-depth point check. `POST /api/v1/ml/detect-anomaly` is an assistive screening signal alongside physical residuals (`delta_temperature`, `delta_salinity`), not a replacement for delayed-mode ARGO QC procedures.
5. **BGC Parameters Not Modeled**: Biogeochemical variables (`DOXY`, `CHLA`, `NITRATE`, `pH`) are much sparser across core ARGO floats and are excluded from supervised targets in `v1.1.0`.

---

## 5. FastAPI Integration

- `GET /api/v1/ml/model-info`: Returns `model_metadata.json` and `metrics_report.json`.
- `POST /api/v1/ml/predict`: Authenticated deterministic subsurface temperature & salinity prediction across requested pressures.
- `POST /api/v1/ml/detect-anomaly`: Authenticated multivariate anomaly scoring and residual comparison.
