import { httpClient } from "./http";
import type {
  ARGOFloatCreate,
  ARGOFloatRead,
  ARGOProfileCreate,
  ARGOProfileRead,
  BGCComparisonResponse,
  FloatListResponse,
  HealthResponse,
  IngestionJobRead,
  NetCDFIngestionResponse,
  ProfileListResponse,
  ProfileStatsRead,
  ProximitySearchResponse,
  TrajectoryRead,
} from "./types";

export const argoService = {
  async checkReadiness(): Promise<HealthResponse> {
    const { data } = await httpClient.get<HealthResponse>("/health/ready");
    return data;
  },

  async listFloats(params?: {
    ocean?: string;
    status?: string;
    limit?: number;
    offset?: number;
  }): Promise<FloatListResponse> {
    const { data } = await httpClient.get<FloatListResponse>("/floats", { params });
    return data;
  },

  async createFloat(payload: ARGOFloatCreate): Promise<ARGOFloatRead> {
    const { data } = await httpClient.post<ARGOFloatRead>("/floats", payload);
    return data;
  },

  async updateFloatStatus(platformNumber: string, status: string): Promise<ARGOFloatRead> {
    const { data } = await httpClient.patch<ARGOFloatRead>(`/floats/${encodeURIComponent(platformNumber)}`, {
      status,
    });
    return data;
  },

  async deleteFloat(platformNumber: string): Promise<void> {
    await httpClient.delete(`/floats/${encodeURIComponent(platformNumber)}`);
  },

  async findNearbyFloats(params: {
    latitude: number;
    longitude: number;
    radius_km?: number;
    drift_speed_knots?: number;
  }): Promise<ProximitySearchResponse> {
    const { data } = await httpClient.get<ProximitySearchResponse>("/floats/nearby", { params });
    return data;
  },

  async listTrajectories(platformNumber: string): Promise<TrajectoryRead[]> {
    const { data } = await httpClient.get<TrajectoryRead[]>(
      `/floats/${encodeURIComponent(platformNumber)}/trajectories`,
    );
    return data;
  },

  async addTrajectory(
    platformNumber: string,
    payload: { cycle_number: number; latitude: number; longitude: number; juld: string },
  ): Promise<TrajectoryRead> {
    const { data } = await httpClient.post<TrajectoryRead>(
      `/floats/${encodeURIComponent(platformNumber)}/trajectories`,
      { ...payload, platform_number: platformNumber },
    );
    return data;
  },

  async listProfiles(params?: {
    platform_number?: string;
    ocean?: string;
    min_pressure?: number;
    max_pressure?: number;
    limit?: number;
  }): Promise<ProfileListResponse> {
    const { data } = await httpClient.get<ProfileListResponse>("/profiles", { params });
    return data;
  },

  async createProfile(payload: ARGOProfileCreate): Promise<ARGOProfileRead> {
    const { data } = await httpClient.post<ARGOProfileRead>("/profiles", payload);
    return data;
  },

  async getProfileStats(params?: { platform_number?: string; ocean?: string }): Promise<ProfileStatsRead> {
    const { data } = await httpClient.get<ProfileStatsRead>("/profiles/stats", { params });
    return data;
  },

  async compareBGC(platforms: string[], parameters: string[]): Promise<BGCComparisonResponse> {
    const search = new URLSearchParams();
    platforms.forEach((p) => search.append("platforms", p));
    parameters.forEach((param) => search.append("parameters", param));
    const { data } = await httpClient.get<BGCComparisonResponse>(`/profiles/bgc-comparison?${search.toString()}`);
    return data;
  },

  async exportProfilesCsv(params?: { platform_number?: string; ocean?: string }): Promise<Blob> {
    const { data } = await httpClient.get<Blob>("/profiles/export", {
      params,
      responseType: "blob",
    });
    return data;
  },

  async ingestNetcdf(file: File): Promise<NetCDFIngestionResponse> {
    const form = new FormData();
    form.append("file", file);
    const { data } = await httpClient.post<NetCDFIngestionResponse>("/ingestion/netcdf", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },

  async listIngestionJobs(limit = 15): Promise<IngestionJobRead[]> {
    const { data } = await httpClient.get<IngestionJobRead[]>("/ingestion/jobs", { params: { limit } });
    return data;
  },
};
