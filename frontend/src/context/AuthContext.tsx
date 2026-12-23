import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  authService,
  clearStoredTokens,
  getStoredTokens,
  refreshAccessToken,
  setStoredTokens,
  UserRead,
} from "../api/client";

interface AuthContextValue {
  user: UserRead | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (usernameOrEmail: string, password: string) => Promise<UserRead>;
  register: (payload: {
    email: string;
    username: string;
    password: string;
    full_name?: string;
  }) => Promise<UserRead>;
  logout: () => Promise<void>;
  logoutAll: () => Promise<void>;
  reloadUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserRead | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const restoreSession = useCallback(async () => {
    setIsLoading(true);
    try {
      const { accessToken, refreshToken } = getStoredTokens();
      if (accessToken) {
        const me = await authService.me();
        setUser(me);
        return;
      }
      if (refreshToken) {
        const refreshed = await refreshAccessToken();
        if (refreshed) {
          setUser(refreshed.user);
          return;
        }
      }
      setUser(null);
    } catch {
      clearStoredTokens();
      setUser(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void restoreSession();
  }, [restoreSession]);

  const login = async (usernameOrEmail: string, password: string): Promise<UserRead> => {
    const res = await authService.login({ username_or_email: usernameOrEmail, password });
    setStoredTokens(res.access_token, res.refresh_token);
    setUser(res.user);
    return res.user;
  };

  const register = async (payload: {
    email: string;
    username: string;
    password: string;
    full_name?: string;
  }): Promise<UserRead> => {
    const created = await authService.register(payload);
    await login(payload.username, payload.password);
    return created;
  };

  const logout = async (): Promise<void> => {
    try {
      await authService.logout();
    } finally {
      clearStoredTokens();
      setUser(null);
    }
  };

  const logoutAll = async (): Promise<void> => {
    try {
      await authService.logoutAll();
    } finally {
      clearStoredTokens();
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        isLoading,
        login,
        register,
        logout,
        logoutAll,
        reloadUser: restoreSession,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return ctx;
}
