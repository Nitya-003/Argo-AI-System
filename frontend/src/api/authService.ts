import { httpClient } from "./http";
import type {
  TokenResponse,
  UserRead,
  UserRole,
  UserSessionRead,
} from "./types";

export const authService = {
  async register(payload: {
    email: string;
    username: string;
    password: string;
    full_name?: string;
  }): Promise<UserRead> {
    const { data } = await httpClient.post<UserRead>("/auth/register", payload);
    return data;
  },

  async login(payload: { username_or_email: string; password: string }): Promise<TokenResponse> {
    const { data } = await httpClient.post<TokenResponse>("/auth/login", payload);
    return data;
  },

  async logout(): Promise<{ message: string }> {
    const { data } = await httpClient.post<{ message: string }>("/auth/logout");
    return data;
  },

  async logoutAll(): Promise<{ message: string }> {
    const { data } = await httpClient.post<{ message: string }>("/auth/logout-all");
    return data;
  },

  async me(): Promise<UserRead> {
    const { data } = await httpClient.get<UserRead>("/auth/me");
    return data;
  },

  async sessions(): Promise<UserSessionRead[]> {
    const { data } = await httpClient.get<UserSessionRead[]>("/auth/sessions");
    return data;
  },

  async listUsers(): Promise<UserRead[]> {
    const { data } = await httpClient.get<UserRead[]>("/auth/users");
    return data;
  },

  async updateUserRole(userId: number, role: UserRole): Promise<UserRead> {
    const { data } = await httpClient.patch<UserRead>(`/auth/users/${userId}/role`, { role });
    return data;
  },
};
