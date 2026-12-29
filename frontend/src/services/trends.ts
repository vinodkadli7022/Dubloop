import { apiRequest } from "@/services/api-client";
import type { TrendDetail, TrendTopic } from "@/types/api";

export const trendsService = {
  list(category?: string): Promise<TrendTopic[]> {
    const qs = category && category !== "all" ? `?category=${encodeURIComponent(category)}` : "";
    return apiRequest<TrendTopic[]>(`/trends${qs}`);
  },
  getDetail(topicId: string): Promise<TrendDetail> {
    return apiRequest<TrendDetail>(`/trends/${topicId}`);
  },
  ingest(includeLive = false) {
    return apiRequest<{
      sources_queried: string[];
      observations_inserted: number;
      observations_skipped_duplicate: number;
      topics_processed: number;
    }>(`/studio/trends/ingest?include_live=${includeLive}`, { method: "POST" });
  },
  createManual(payload: {
    title: string;
    description: string;
    category: string;
    source_url?: string;
    keywords?: string[];
  }): Promise<TrendDetail> {
    return apiRequest<TrendDetail>("/studio/trends/manual", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};
