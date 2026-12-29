import { apiRequest, setAuthToken, setGuestToken } from "@/services/api-client";
import type { AuthResponse, UserDTO, UserPreferences, UserProfileSummary } from "@/types/api";

export const authService = {
  async login(email: string, password: string): Promise<AuthResponse> {
    const data = await apiRequest<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setAuthToken(data.access_token);
    return data;
  },
  async register(email: string, displayName: string, password: string): Promise<AuthResponse> {
    const data = await apiRequest<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, display_name: displayName, password }),
    });
    setAuthToken(data.access_token);
    return data;
  },
  async logout(): Promise<void> {
    try {
      await apiRequest("/auth/logout", { method: "POST" });
    } finally {
      setAuthToken(null);
    }
  },
  async me(): Promise<UserDTO> {
    return apiRequest<UserDTO>("/auth/me");
  },
  async ensureGuest(preferredCategories: string[] = []): Promise<string> {
    const data = await apiRequest<{ guest_session_id: string; session_token: string }>(
      "/auth/guest",
      {
        method: "POST",
        body: JSON.stringify({ preferred_categories: preferredCategories }),
      },
    );
    setGuestToken(data.session_token);
    return data.session_token;
  },
  async getProfile(): Promise<UserProfileSummary> {
    return apiRequest<UserProfileSummary>("/users/me/history");
  },
  async updatePreferences(prefs: UserPreferences): Promise<UserPreferences> {
    return apiRequest<UserPreferences>("/users/me/preferences", {
      method: "PUT",
      body: JSON.stringify(prefs),
    });
  },
  async deleteAccount(): Promise<void> {
    await apiRequest("/users/me", { method: "DELETE" });
    setAuthToken(null);
  },
  async getLeaderboard(provenance: string = "all") {
    return apiRequest<{
      provenance: string;
      entries: {
        rank: number;
        display_name: string;
        games_completed: number;
        total_score: number;
        accuracy_pct: number;
      }[];
    }>(`/leaderboard?provenance=${encodeURIComponent(provenance)}`);
  },
};
