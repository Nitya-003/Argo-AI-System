import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import type { TokenResponse } from "./types";

export const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) || "/api/v1";

const ACCESS_KEY = "argo_access_token";
const REFRESH_KEY = "argo_refresh_token";

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = "api_error") {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

export function getStoredTokens() {
  return {
    accessToken: localStorage.getItem(ACCESS_KEY),
    refreshToken: localStorage.getItem(REFRESH_KEY),
  };
}

export function setStoredTokens(accessToken: string, refreshToken: string) {
  localStorage.setItem(ACCESS_KEY, accessToken);
  localStorage.setItem(REFRESH_KEY, refreshToken);
}

export function clearStoredTokens() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

interface RetryableConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

export const httpClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: 25000,
});

function extractApiError(err: AxiosError): ApiError {
  const status = err.response?.status ?? 0;
  const data = err.response?.data as
    | { error?: { code?: string; message?: string; details?: Array<{ msg?: string }> }; detail?: string }
    | undefined;

  if (data?.error?.message) {
    if (Array.isArray(data.error.details) && data.error.details.length > 0 && data.error.details[0]?.msg) {
      return new ApiError(
        `${data.error.message}: ${data.error.details[0].msg}`,
        status,
        data.error.code || "api_error",
      );
    }
    return new ApiError(data.error.message, status, data.error.code || "api_error");
  }
  if (typeof data?.detail === "string") {
    return new ApiError(data.detail, status);
  }
  if (err.code === "ECONNABORTED") {
    return new ApiError("Request timed out while contacting the FastAPI server.", 408, "timeout");
  }
  if (!err.response) {
    return new ApiError("Unable to reach FastAPI backend. Ensure the server is running.", 0, "network_error");
  }
  return new ApiError(`Request failed (${status})`, status);
}

let refreshPromise: Promise<TokenResponse | null> | null = null;

export async function refreshAccessToken(): Promise<TokenResponse | null> {
  if (refreshPromise) {
    return refreshPromise;
  }

  refreshPromise = (async () => {
    const { refreshToken } = getStoredTokens();
    try {
      const { data } = await axios.post<TokenResponse>(
        `${API_BASE_URL}/auth/refresh`,
        refreshToken ? { refresh_token: refreshToken } : {},
        { withCredentials: true, timeout: 15000 },
      );
      setStoredTokens(data.access_token, data.refresh_token);
      return data;
    } catch {
      clearStoredTokens();
      return null;
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

httpClient.interceptors.request.use((config) => {
  const { accessToken } = getStoredTokens();
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
});

httpClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as RetryableConfig | undefined;
    const isAuthEndpoint =
      original?.url?.includes("/auth/login") ||
      original?.url?.includes("/auth/register") ||
      original?.url?.includes("/auth/refresh") ||
      original?.url?.includes("/auth/logout");

    if (error.response?.status === 401 && original && !original._retry && !isAuthEndpoint) {
      original._retry = true;
      const refreshed = await refreshAccessToken();
      if (refreshed) {
        original.headers.Authorization = `Bearer ${refreshed.access_token}`;
        return httpClient(original);
      }
    }
    return Promise.reject(extractApiError(error));
  },
);
