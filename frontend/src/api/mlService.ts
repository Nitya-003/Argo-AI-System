import { httpClient } from "./http";
import type {
  AnomalyDetectResponse,
  CTDPredictResponse,
  DashboardAIAnalysisResponse,
  ModelInfoResponse,
} from "./types";

export const mlService = {
  async getModelInfo(): Promise<ModelInfoResponse> {
    const { data } = await httpClient.get<ModelInfoResponse>("/ml/model-info");
    return data;
  },

  async getDashboardAnalysis(params?: {
    platform_number?: string;
    ocean?: string;
    limit?: number;
  }): Promise<DashboardAIAnalysisResponse> {
    const { data } = await httpClient.get<DashboardAIAnalysisResponse>("/ml/dashboard-analysis", {
      params,
    });
    return data;
  },

  async predictProfile(payload: {
    latitude: number;
    longitude: number;
    pressures: number[];
    observed_at?: string;
  }): Promise<CTDPredictResponse> {
    const { data } = await httpClient.post<CTDPredictResponse>("/ml/predict", payload);
    return data;
  },

  async detectAnomaly(payload: {
    latitude: number;
    longitude: number;
    pressure: number;
    temperature: number;
    salinity: number;
    observed_at?: string;
  }): Promise<AnomalyDetectResponse> {
    const { data } = await httpClient.post<AnomalyDetectResponse>("/ml/detect-anomaly", payload);
    return data;
  },
};
