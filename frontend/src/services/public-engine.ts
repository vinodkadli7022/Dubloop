import { apiRequest } from "@/services/api-client";
import type { EvaluationDetail, EvaluationRun } from "@/types/api";

export interface PublicEngineOverview {
  read_only: boolean;
  provider: {
    active: string;
    model: string;
    is_live: boolean;
  };
  pipeline_counts: {
    trend_observations: number;
    topics_clustered: number;
    generation_jobs: number;
    games_total: number;
    games_published: number;
    ai_generated_published: number;
    curated_published: number;
    games_rejected: number;
    games_needs_review: number;
    evaluation_runs: number;
    real_events: number;
    synthetic_events: number;
    learning_cycles: number;
  };
  avg_quality_score: number | null;
  latest_learning_cycle: {
    id: string;
    cycle_number: number;
    provenance: string;
    algorithm: string;
    events_processed: number;
    rationale: string;
    completed_at: string | null;
  } | null;
}

export interface PublicTrendTopic {
  id: string;
  title: string;
  summary: string;
  category: string;
  keywords: string[];
  trend_score: number;
  score_components: Record<string, number>;
  confidence: number;
  sources: string[];
  source_labels: string[];
  independent_source_count: number;
  observation_count: number;
  generated_games_count: number;
  is_fixture: boolean;
  first_seen_at: string;
  last_seen_at: string;
}

export interface PublicGameCandidate {
  id: string;
  title: string;
  description: string;
  topic_title: string | null;
  game_type: string;
  category: string;
  difficulty: string;
  provider: string;
  model_id: string | null;
  is_fixture: boolean;
  status: string;
  quality_score: number | null;
  version_number: number;
  estimated_duration_seconds: number;
  created_at: string;
  published_at: string | null;
  evidence_summary: {
    id: string;
    title: string;
    source_name: string;
    publisher: string;
    source_url: string;
    excerpt: string;
    is_fixture: boolean;
  }[];
  latest_evaluation: {
    id: string;
    decision: string;
    hard_gates_passed: boolean;
    quality_score: number;
    reasons: string[];
  } | null;
}

export interface PublicEngineEvalSummary extends EvaluationRun {
  evidence_count: number;
  has_retry_comparison: boolean;
}

export interface PublicStrategyStat {
  id: string;
  code: string;
  name: string;
  description: string;
  game_type: string;
  difficulty: string;
  current_weight: number;
  previous_weight: number;
  stats: {
    provenance: string;
    exposures: number;
    observations: number;
    mean_reward: number;
    posterior_mean: number;
    alpha: number;
    beta: number;
    selection_probability: number;
    avg_quality_score: number | null;
    last_updated_at: string | null;
  };
}

export interface PublicLearningPayload {
  provenance: string;
  provenance_breakdown: { real_events: number; synthetic_events: number };
  engagement_metrics: {
    impressions: number;
    starts: number;
    completions: number;
    skips: number;
    abandons: number;
    replays: number;
    likes: number;
    dislikes: number;
    start_rate: number;
    completion_rate: number;
    skip_rate: number;
    replay_rate: number;
    avg_session_duration_ms: number;
    avg_accuracy_pct: number | null;
    low_sample_warning: boolean;
  };
  content_metrics: {
    games_generated: number;
    published_games: number;
    rejected_games: number;
    needs_review_games: number;
    factual_verification_pass_rate: number;
    avg_quality_score: number;
  };
  categories: {
    category: string;
    impressions: number;
    starts: number;
    completions: number;
    skips: number;
    likes: number;
    completion_rate: number;
  }[];
  by_format: {
    game_type: string;
    plays: number;
    completions: number;
    completion_rate: number;
    avg_accuracy_pct: number | null;
  }[];
  by_difficulty: {
    difficulty: string;
    plays: number;
    completions: number;
    completion_rate: number;
    avg_accuracy_pct: number | null;
  }[];
  strategies: {
    real: PublicStrategyStat[];
    synthetic: PublicStrategyStat[];
  };
  cycles: {
    id: string;
    cycle_number: number;
    provenance: string;
    algorithm: string;
    exploration_rate: number;
    events_processed: number;
    before_weights: Record<string, number>;
    after_weights: Record<string, number>;
    rationale: string;
    guardrails_triggered: string[];
    completed_at: string | null;
  }[];
}

export const publicEngineService = {
  overview: () => apiRequest<PublicEngineOverview>("/public/engine/overview"),
  trends: (params: { category?: string; source?: string } = {}) => {
    const qs = new URLSearchParams();
    if (params.category && params.category !== "all") qs.set("category", params.category);
    if (params.source && params.source !== "all") qs.set("source", params.source);
    return apiRequest<PublicTrendTopic[]>(`/public/engine/trends${qs.toString() ? `?${qs}` : ""}`);
  },
  games: (params: { status?: string; game_type?: string; category?: string; provenance?: string } = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v && v !== "all") qs.set(k, v);
    });
    qs.set("page_size", "40");
    return apiRequest<{
      items: PublicGameCandidate[];
      meta: { total: number; page: number; page_size: number; total_pages: number };
    }>(`/public/engine/games?${qs}`);
  },
  evaluations: (decision = "all") => {
    const qs = decision && decision !== "all" ? `?decision=${encodeURIComponent(decision)}` : "";
    return apiRequest<PublicEngineEvalSummary[]>(`/public/engine/evaluations${qs}`);
  },
  evaluationDetail: (evalId: string) =>
    apiRequest<EvaluationDetail>(`/public/engine/evaluations/${encodeURIComponent(evalId)}`),
  learning: (provenance: "all" | "real" | "synthetic" = "all") =>
    apiRequest<PublicLearningPayload>(`/public/engine/learning?provenance=${provenance}`),
};
