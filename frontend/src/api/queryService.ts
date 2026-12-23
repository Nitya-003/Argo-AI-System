import { httpClient } from "./http";
import type { NLQueryResponse, QueryLogRead } from "./types";

export const queryService = {
  async analyzeQuery(query: string, limit = 50): Promise<NLQueryResponse> {
    const { data } = await httpClient.post<NLQueryResponse>("/queries/analyze", { query, limit });
    return data;
  },

  async getHistory(limit = 20): Promise<QueryLogRead[]> {
    const { data } = await httpClient.get<QueryLogRead[]>("/queries/history", { params: { limit } });
    return data;
  },
};
