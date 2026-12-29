import { apiRequest } from "@/services/api-client";
import type {
  EvaluationDetail,
  EvaluationRun,
  ExperimentDTO,
  GenerationJob,
  StrategyDTO,
} from "@/types/api";

export const studioService = {
  getOverview(provenance = "all", days = 30) {
    return apiRequest<Record<string, unknown>>(
      `/studio/analytics/overview?provenance=${provenance}&days=${days}`,
    );
  },
  getCategories(provenance = "all", days = 30) {
    return apiRequest<
      {
        category: string;
        impressions: number;
        starts: number;
        completions: number;
        skips: number;
        likes: number;
        start_rate: number;
        completion_rate: number;
        skip_rate: number;
        low_sample: boolean;
      }[]
    >(`/studio/analytics/categories?provenance=${provenance}&days=${days}`);
  },
  getGameAnalytics(provenance = "all") {
    return apiRequest<
      {
        game_id: string;
        title: string;
        category: string;
        game_type: string;
        difficulty: string;
        status: string;
        quality_score: number | null;
        impressions: number;
        starts: number;
        completions: number;
        skips: number;
        likes: number;
        completion_rate: number;
        skip_rate: number;
        low_sample: boolean;
      }[]
    >(`/studio/analytics/games?provenance=${provenance}`);
  },
  getFunnel(provenance = "all") {
    return apiRequest<{
      provenance: string;
      content_funnel: { stage: string; count: number }[];
      player_funnel: { stage: string; count: number }[];
    }>(`/studio/analytics/funnel?provenance=${provenance}`);
  },
  getGenerationAnalytics() {
    return apiRequest<{
      quality_trend: { date: string; quality_score: number; decision: string; hard_gates_passed: boolean }[];
      decision_breakdown: Record<string, number>;
      total_evaluations: number;
    }>("/studio/analytics/generation");
  },
  createGenerationJob(payload: Record<string, unknown>): Promise<GenerationJob> {
    return apiRequest<GenerationJob>("/studio/generation/jobs", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  listGenerationJobs(): Promise<GenerationJob[]> {
    return apiRequest<GenerationJob[]>("/studio/generation/jobs");
  },
  getGenerationJob(jobId: string): Promise<GenerationJob> {
    return apiRequest<GenerationJob>(`/studio/generation/jobs/${jobId}`);
  },
  retryGenerationJob(jobId: string): Promise<GenerationJob> {
    return apiRequest<GenerationJob>(`/studio/generation/jobs/${jobId}/retry`, { method: "POST" });
  },
  listEvaluations(decision?: string): Promise<EvaluationRun[]> {
    const qs = decision && decision !== "all" ? `?decision=${encodeURIComponent(decision)}` : "";
    return apiRequest<EvaluationRun[]>(`/studio/evaluations${qs}`);
  },
  getEvaluation(id: string): Promise<EvaluationDetail> {
    return apiRequest<EvaluationDetail>(`/studio/evaluations/${id}`);
  },
  evaluateGame(gameId: string): Promise<EvaluationDetail> {
    return apiRequest<EvaluationDetail>(`/studio/games/${gameId}/evaluate`, { method: "POST" });
  },
  publishGame(gameId: string) {
    return apiRequest<{ game_id: string; status: string }>(`/studio/games/${gameId}/publish`, {
      method: "POST",
    });
  },
  archiveGame(gameId: string) {
    return apiRequest<{ game_id: string; status: string }>(`/studio/games/${gameId}/archive`, {
      method: "POST",
    });
  },
  listExperiments(): Promise<ExperimentDTO[]> {
    return apiRequest<ExperimentDTO[]>("/studio/experiments");
  },
  createExperiment(payload: Record<string, unknown>): Promise<ExperimentDTO> {
    return apiRequest<ExperimentDTO>("/studio/experiments", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  startExperiment(id: string): Promise<ExperimentDTO> {
    return apiRequest<ExperimentDTO>(`/studio/experiments/${id}/start`, { method: "POST" });
  },
  pauseExperiment(id: string): Promise<ExperimentDTO> {
    return apiRequest<ExperimentDTO>(`/studio/experiments/${id}/pause`, { method: "POST" });
  },
  getStrategies(provenance: "real" | "synthetic" = "synthetic"): Promise<StrategyDTO[]> {
    return apiRequest<StrategyDTO[]>(`/studio/learning/strategies?provenance=${provenance}`);
  },
  getLearningCycles(provenance?: "real" | "synthetic") {
    const qs = provenance ? `?provenance=${provenance}` : "";
    return apiRequest<{
      guardrails: Record<string, number>;
      cycles: {
        id: string;
        cycle_number: number;
        provenance: string;
        status: string;
        algorithm: string;
        exploration_rate: number;
        events_processed: number;
        before_weights: Record<string, number>;
        after_weights: Record<string, number>;
        rationale: string;
        category_trends: {
          gaining?: { category: string; completed: number; skipped: number }[];
          losing?: { category: string; completed: number; skipped: number }[];
        };
        guardrails_triggered: string[];
        started_at: string;
        completed_at: string | null;
      }[];
    }>(`/studio/learning/cycles${qs}`);
  },
  runLearningCycle(provenance: "real" | "synthetic", force = false) {
    return apiRequest("/studio/learning/run", {
      method: "POST",
      body: JSON.stringify({ provenance, force }),
    });
  },
  rollbackLearning(provenance: "real" | "synthetic", cycleId?: string) {
    return apiRequest("/studio/learning/rollback", {
      method: "POST",
      body: JSON.stringify({ provenance, cycle_id: cycleId || null }),
    });
  },
  getSystemHealth() {
    return apiRequest<Record<string, unknown>>("/studio/system/health");
  },
  getLiveStatus() {
    return apiRequest<{
      status: string;
      version: string;
      environment: string;
      demo_mode: boolean;
      llm_provider: string;
    }>("/health/live");
  },
};
