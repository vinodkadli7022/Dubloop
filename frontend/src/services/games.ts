import { apiRequest } from "@/services/api-client";
import type {
  CompleteSessionResponse,
  GameCard,
  GameDetail,
  PaginatedResponse,
  StartSessionResponse,
  SubmitAnswerResponse,
} from "@/types/api";

export const gamesService = {
  getFeed(params: { category?: string; limit?: number } = {}): Promise<GameCard[]> {
    const qs = new URLSearchParams();
    if (params.category) qs.set("category", params.category);
    if (params.limit) qs.set("limit", String(params.limit));
    return apiRequest<GameCard[]>(`/feed${qs.toString() ? `?${qs}` : ""}`);
  },
  browse(params: {
    category?: string;
    difficulty?: string;
    game_type?: string;
    search?: string;
    max_duration?: number;
    sort?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<GameCard>> {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== "all") qs.set(k, String(v));
    });
    return apiRequest<PaginatedResponse<GameCard>>(`/games?${qs}`);
  },
  getDetail(gameId: string): Promise<GameDetail> {
    return apiRequest<GameDetail>(`/games/${gameId}`);
  },
  startSession(gameId: string, impressionId?: string | null, isReplay = false): Promise<StartSessionResponse> {
    return apiRequest<StartSessionResponse>(`/games/${gameId}/sessions`, {
      method: "POST",
      body: JSON.stringify({ impression_id: impressionId || null, is_replay: isReplay }),
    });
  },
  submitAnswer(sessionId: string, itemId: string, answer: unknown): Promise<SubmitAnswerResponse> {
    return apiRequest<SubmitAnswerResponse>(`/sessions/${sessionId}/answers`, {
      method: "POST",
      body: JSON.stringify({ item_id: itemId, answer }),
    });
  },
  completeSession(sessionId: string, durationMs?: number): Promise<CompleteSessionResponse> {
    return apiRequest<CompleteSessionResponse>(`/sessions/${sessionId}/complete`, {
      method: "POST",
      body: JSON.stringify({ duration_ms: durationMs ?? null }),
    });
  },
  bookmark(gameId: string, add: boolean): Promise<{ game_id: string; bookmarked: boolean }> {
    return apiRequest(`/games/${gameId}/bookmark`, { method: add ? "POST" : "DELETE" });
  },
  studioListGames(params: { status?: string; search?: string; category?: string; page?: number } = {}) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") qs.set(k, String(v));
    });
    return apiRequest<PaginatedResponse<GameCard>>(`/studio/games?${qs}`);
  },
  studioPreview(gameId: string): Promise<GameDetail> {
    return apiRequest<GameDetail>(`/studio/games/${gameId}/preview`);
  },
};
