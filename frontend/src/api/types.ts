export type UserRole = "researcher" | "analyst" | "admin";

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  database: string;
}

export interface UserRead {
  id: number;
  email: string;
  username: string;
  full_name: string | null;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in_minutes: number;
  session_id: number;
  user: UserRead;
}

export interface UserSessionRead {
  id: number;
  ip_address: string | null;
  user_agent: string | null;
  created_at: string;
  last_seen_at: string;
  expires_at: string;
  is_current: boolean;
}

export interface ARGOFloatRead {
  id: number;
  platform_number: string;
  wmo_platform_type: string | null;
  data_center: string | null;
  pi_name: string | null;
  institution: string | null;
  profiler_type: string | null;
  ocean: string;
  latitude: number | null;
  longitude: number | null;
  juld: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface ARGOFloatCreate {
  platform_number: string;
  ocean: string;
  institution?: string;
  data_center?: string;
  latitude?: number;
  longitude?: number;
  status?: "Active" | "Inactive" | "Maintenance" | "Retired";
}

export interface FloatListResponse {
  total: number;
  limit: number;
  offset: number;
  items: ARGOFloatRead[];
}

export interface ProximityFloatRead {
  platform_number: string;
  ocean: string;
  institution: string | null;
  latitude: number;
  longitude: number;
  distance_km: number;
  estimated_eta_hours: number;
  status: string;
}

export interface ProximitySearchResponse {
  target_latitude: number;
  target_longitude: number;
  radius_km: number;
  count: number;
  floats: ProximityFloatRead[];
}

export interface TrajectoryRead {
  id: number;
  platform_number: string;
  cycle_number: number;
  latitude: number;
  longitude: number;
  juld: string;
  position_qc: string | null;
  created_at: string;
}

export interface ARGOProfileCreate {
  platform_number: string;
  cycle_number: number;
  direction?: "A" | "D";
  level?: number;
  pressure?: number;
  temperature?: number;
  salinity?: number;
  doxy?: number;
  chla?: number;
  nitrate?: number;
  ph_in_situ_total?: number;
}

export interface ARGOProfileRead extends ARGOProfileCreate {
  id: number;
  measured_at: string;
  created_at: string;
}

export interface ProfileListResponse {
  total: number;
  limit: number;
  offset: number;
  items: ARGOProfileRead[];
}

export interface ParameterSummary {
  count: number;
  mean: number | null;
  min: number | null;
  max: number | null;
  std: number | null;
}

export interface ProfileStatsRead {
  total_profiles: number;
  unique_platforms: number;
  temperature: ParameterSummary;
  salinity: ParameterSummary;
  pressure: ParameterSummary;
  doxy: ParameterSummary;
  chla: ParameterSummary;
}

export interface BGCComparisonResponse {
  platforms: string[];
  parameters: string[];
  total_samples: number;
  summary_by_parameter: Record<string, ParameterSummary>;
  correlations: Record<string, Record<string, number | null>>;
}

export interface NLQueryResponse {
  query: string;
  generated_sql: string;
  filters_applied: Record<string, unknown>;
  row_count: number;
  execution_time_ms: number;
  insights: string;
  llm_provider: string;
  records: Array<Record<string, unknown>>;
}

export interface QueryLogRead {
  id: number;
  user_id: number | null;
  user_query: string;
  generated_sql: string | null;
  row_count: number;
  execution_time_ms: number;
  success: boolean;
  created_at: string;
}

export interface NetCDFIngestionResponse {
  ingestion_job_id: number | null;
  file_name: string;
  file_sha256: string;
  platform_number: string;
  cycles_processed: number;
  profiles_inserted: number;
  trajectories_inserted: number;
  warnings: string[];
}

export interface IngestionJobRead {
  id: number;
  file_name: string;
  file_sha256: string;
  platform_number: string | null;
  cycles_processed: number;
  profiles_inserted: number;
  trajectories_inserted: number;
  status: string;
  error_message: string | null;
  created_at: string;
}

export interface CTDPredictionPoint {
  pressure: number;
  predicted_temperature: number;
  predicted_salinity: number;
}

export interface CTDPredictResponse {
  latitude: number;
  longitude: number;
  observed_at: string;
  model_version: string;
  predictions: CTDPredictionPoint[];
}

export interface AnomalyDetectResponse {
  is_anomaly: boolean;
  anomaly_score: number;
  expected_temperature: number;
  expected_salinity: number;
  delta_temperature: number;
  delta_salinity: number;
  model_version: string;
}

export interface ModelInfoResponse {
  metadata: {
    model_version?: string;
    trained_at_utc?: string;
    data_source?: string;
    ctd_model?: { algorithm: string; features: string[]; targets: string[] };
    anomaly_model?: { algorithm: string; features: string[]; contamination: number };
    limitations?: string[];
  };
  metrics: {
    total_raw_rows?: number;
    clean_qc_rows?: number;
    train_rows?: number;
    test_rows?: number;
    train_platforms?: number;
    test_platforms?: number;
    ctd_regression?: {
      overall?: {
        temperature?: { rmse: number; mae: number; r2: number };
        salinity?: { rmse: number; mae: number; r2: number };
      };
      by_depth_zone?: Record<
        string,
        {
          sample_count: number;
          temperature: { rmse: number; mae: number; r2: number };
          salinity: { rmse: number; mae: number; r2: number };
        }
      >;
    };
    anomaly_detection?: {
      normal_inlier_rate?: number;
      normal_false_positive_rate?: number;
      qc_flagged_samples?: number;
      qc_flagged_detection_rate?: number;
      roc_auc_vs_qc_flagged?: number;
    };
  };
}

export interface ProfileMLAnalysisPoint {
  profile_id: number;
  platform_number: string;
  ocean: string;
  cycle_number: number;
  latitude: number;
  longitude: number;
  pressure: number;
  observed_temperature: number;
  predicted_temperature: number;
  delta_temperature: number;
  observed_salinity: number;
  predicted_salinity: number;
  delta_salinity: number;
  anomaly_score: number;
  is_anomaly: boolean;
  measured_at: string;
}

export interface LiveEvaluationSummary {
  total_evaluated: number;
  anomaly_count: number;
  anomaly_rate: number | null;
  temperature_rmse: number | null;
  temperature_mae: number | null;
  salinity_rmse: number | null;
  salinity_mae: number | null;
  mean_anomaly_score: number | null;
}

export interface DepthZoneLiveComparison {
  zone: string;
  sample_count: number;
  mean_observed_temperature: number;
  mean_predicted_temperature: number;
  mean_observed_salinity: number;
  mean_predicted_salinity: number;
  anomaly_count: number;
}

export interface DashboardAIAnalysisResponse {
  model_version: string;
  platform_filter: string | null;
  ocean_filter: string | null;
  available_platforms: string[];
  summary: LiveEvaluationSummary;
  depth_zones: DepthZoneLiveComparison[];
  observations: ProfileMLAnalysisPoint[];
}
