import axios, { AxiosHeaders } from "axios";
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  clearStoredTokens,
  getStoredTokens,
  httpClient,
  setStoredTokens,
} from "../api/http";

describe("Axios httpClient auth header, refresh, and error normalization", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    clearStoredTokens();
  });

  it("attaches Bearer token from localStorage and retries once on 401 after refresh", async () => {
    setStoredTokens("expired-token", "valid-refresh-token");

    const postSpy = vi.spyOn(axios, "post").mockResolvedValueOnce({
      data: {
        access_token: "fresh-access-token",
        refresh_token: "rotated-refresh-token",
      },
    });

    const adapterSpy = vi.fn(async (config) => {
      const authHeader = config.headers?.Authorization || config.headers?.get?.("Authorization");
      if (authHeader === "Bearer expired-token") {
        const err = Object.assign(new Error("Unauthorized"), {
          isAxiosError: true,
          config,
          response: {
            status: 401,
            headers: new AxiosHeaders(),
            data: { error: { code: "unauthorized", message: "Access token has expired" } },
          },
        });
        throw err;
      }
      return {
        data: { status: "ok", tokenSeen: authHeader },
        status: 200,
        statusText: "OK",
        headers: new AxiosHeaders(),
        config,
      };
    });

    const prevAdapter = httpClient.defaults.adapter;
    httpClient.defaults.adapter = adapterSpy;
    try {
      const resp = await httpClient.get<{ status: string; tokenSeen: string }>("/auth/me");
      expect(resp.data.status).toBe("ok");
      expect(resp.data.tokenSeen).toBe("Bearer fresh-access-token");
      expect(postSpy).toHaveBeenCalledTimes(1);
      expect(getStoredTokens().accessToken).toBe("fresh-access-token");
      expect(getStoredTokens().refreshToken).toBe("rotated-refresh-token");
    } finally {
      httpClient.defaults.adapter = prevAdapter;
    }
  });
});
