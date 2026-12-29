export interface UserPreferences {
  preferred_categories: string[];
  preferred_difficulty: "easy" | "medium" | "hard" | "mixed";
  preferred_game_types: string[];
  sound_enabled: boolean;
  reduced_motion: boolean;
}

export interface UserDTO {
  id: string;
  email: string;
  display_name: string;
  role: "player" | "operator" | string;
  is_active: boolean;
  created_at: string;
  preferences?: UserPreferences | null;
}

export interface AuthResponse {
  user: UserDTO;
  access_token: string;
  csrf_token: string;
  token_type: string;
  expires_at: string;
}

export interface PageMeta {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  meta: PageMeta;
}

export interface GameCard {
  id: string;
  slug: string;
  title: string;
  description: string;
  game_type: "multiple_choice" | "true_false" | "word_scramble" | "matching" | string;
  category: string;
  difficulty: "easy" | "medium" | "hard" | string;
  estimated_duration_seconds: number;
  status: string;
  quality_score: number | null;
  is_fixture: boolean;
  provider?: string;
  model_id?: string | null;
  version_id: string | null;
  version_number: number | null;
  published_at: string | null;
  created_at: string;
  is_bookmarked: boolean;
  plays_count: number;
  completion_rate: number;
  impression_id?: string | null;
  recommendation_score?: number | null;
  recommendation_reasons: string[];
  score_breakdown: Record<string, number>;
  topic_title?: string | null;
}

// Discriminated union player-safe game content (answers mathematically absent until submission)
export interface PlayerMCContent {
  schema_version: string;
  game_type: "multiple_choice";
  title: string;
  description: string;
  category: string;
  difficulty: string;
  estimated_duration_seconds: number;
  time_limit_seconds: number;
  questions: { id: string; question: string; options: string[] }[];
}

export interface PlayerTFContent {
  schema_version: string;
  game_type: "true_false";
  title: string;
  description: string;
  category: string;
  difficulty: string;
  estimated_duration_seconds: number;
  time_limit_seconds: number;
  statements: { id: string; statement: string }[];
}

export interface PlayerScrambleContent {
  schema_version: string;
  game_type: "word_scramble";
  title: string;
  description: string;
  category: string;
  difficulty: string;
  estimated_duration_seconds: number;
  time_limit_seconds: number;
  puzzles: { id: string; scrambled: string; hint: string; letter_count: number }[];
}

export interface PlayerMatchingContent {
  schema_version: string;
  game_type: "matching";
  title: string;
  description: string;
  category: string;
  difficulty: string;
  estimated_duration_seconds: number;
  time_limit_seconds: number;
  left_items: { id: string; text: string }[];
  right_items: { token: string; text: string }[];
  total_pairs: number;
}

export type PlayerGameContent =
  | PlayerMCContent
  | PlayerTFContent
  | PlayerScrambleContent
  | PlayerMatchingContent;

export interface GameDetail extends GameCard {
  generation_reason: string;
  content: PlayerGameContent | Record<string, unknown>;
  evidence_summary: {
    id: string;
    title: string;
    source_name: string;
    source_url: string;
    excerpt: string;
    is_fixture: boolean;
  }[];
}

export interface StartSessionResponse {
  session_id: string;
  game_id: string;
  game_version_id: string;
  total_questions: number;
  content: PlayerGameContent;
  started_at: string;
}

export interface SubmitAnswerResponse {
  item_id: string;
  is_correct: boolean;
  correct_answer: number | boolean | string | Record<string, unknown>;
  explanation: string;
  current_score: number;
  answered_count: number;
  total_questions: number;
}

export interface CompleteSessionResponse {
  session_id: string;
  status: string;
  score: number;
  total_questions: number;
  accuracy_pct: number;
  duration_ms: number;
  review_items: {
    item_id: string;
    prompt: string;
    correct_label: string;
    is_correct: boolean;
    explanation: string;
  }[];
  completed_at: string;
}

export interface TrendTopic {
  id: string;
  slug: string;
  title: string;
  summary: string;
  category: string;
  keywords: string[];
  trend_score: number;
  score_components: Record<string, number>;
  confidence: number;
  independent_source_count: number;
  observation_count: number;
  growth_indicator: number | null;
  is_fixture: boolean;
  generated_games_count: number;
  first_seen_at: string;
  last_seen_at: string;
}

export interface TrendDetail extends TrendTopic {
  observations: {
    id: string;
    source: string;
    title: string;
    description: string;
    source_url: string | null;
    observed_at: string;
    is_fixture: boolean;
  }[];
  evidence_sources: {
    id: string;
    source_name: string;
    source_url: string;
    title: string;
    excerpt: string;
    content_hash: string;
    is_fixture: boolean;
    retrieved_at: string;
  }[];
}

export interface GenerationJob {
  id: string;
  topic_id: string | null;
  strategy_id: string | null;
  game_id: string | null;
  game_version_id: string | null;
  status: string;
  stage: string;
  timeline: { stage: string; status: string; timestamp: string; note?: string }[];
  params: Record<string, unknown>;
  provider: string | null;
  model_id: string | null;
  is_fixture: boolean;
  attempt_count: number;
  max_attempts: number;
  total_input_tokens: number | null;
  total_output_tokens: number | null;
  estimated_cost_usd: number | null;
  duration_ms: number | null;
  final_decision: string | null;
  error_category: string | null;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
  attempts: Record<string, unknown>[];
}

export interface EvaluationCheck {
  id: string;
  check_type: string;
  passed: boolean;
  is_hard_gate: boolean;
  score: number | null;
  verdict: string;
  explanation: string;
  details: Record<string, unknown>;
}

export interface EvaluationRun {
  id: string;
  game_id: string | null;
  game_title: string | null;
  game_version_id: string | null;
  generation_job_id: string | null;
  attempt_number: number;
  rule_version: string;
  quality_score: number;
  dimension_scores: Record<string, number>;
  applied_weights: Record<string, number>;
  hard_gates_passed: boolean;
  decision: string;
  decision_reasons: string[];
  summary: string;
  evaluator_mode: string;
  created_at: string;
  checks: EvaluationCheck[];
}

export interface EvaluationDetail extends EvaluationRun {
  evaluated_content: Record<string, unknown>;
  evidence_refs: {
    id: string;
    title: string;
    source_name: string;
    source_url: string;
    excerpt: string;
    is_fixture?: boolean;
  }[];
  five_questions: {
    why_generated: { topic: string; trend_score: number | null; strategy: string; reason: string };
    is_accurate: { verdict: string; explanation: string; evidence_count: number };
    is_playable: { passed: boolean; verdict: string; explanation: string };
    how_players_responded: {
      real: { plays: number; completions: number; skips: number; completion_rate: number };
      synthetic: { plays: number; completions: number; skips: number; completion_rate: number };
    };
    what_to_do_next: string;
  };
  attempt_comparison: {
    initial_attempt: { attempt_number: number; quality_score: number; decision: string; hard_gates_passed: boolean; reasons: string[]; content: Record<string, unknown> };
    improved_attempt: { attempt_number: number; quality_score: number; decision: string; hard_gates_passed: boolean; reasons: string[]; content: Record<string, unknown> };
    score_delta: number;
  } | null;
}

export interface StrategyDTO {
  id: string;
  code: string;
  name: string;
  description: string;
  prompt_version: string;
  game_type: string;
  difficulty: string;
  target_question_count: number;
  topic_selection_mode: string;
  current_weight: number;
  previous_weight: number;
  is_active: boolean;
  human_override_weight: number | null;
  version: number;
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

export interface ExperimentDTO {
  id: string;
  name: string;
  hypothesis: string;
  experiment_type: "offline" | "online" | string;
  status: string;
  primary_metric: string;
  secondary_metrics: string[];
  guardrail_metrics: string[];
  control_config: Record<string, unknown>;
  treatment_config: Record<string, unknown>;
  traffic_split: number;
  min_sample_size: number;
  results: Record<string, unknown>;
  provenance: string;
  started_at: string | null;
  ended_at: string | null;
  created_at: string;
}

export interface UserProfileSummary {
  user: UserDTO | null;
  is_guest: boolean;
  games_played: number;
  games_completed: number;
  average_score_pct: number;
  preferred_categories: string[];
  bookmarked_game_ids: string[];
  recent_history: {
    session_id: string;
    game_id: string;
    game_title: string;
    game_type: string;
    category: string;
    difficulty: string;
    score: number;
    total_questions: number;
    status: string;
    duration_ms: number | null;
    started_at: string;
    completed_at: string | null;
  }[];
  achievements: {
    code: string;
    title: string;
    description: string;
    earned: boolean;
    progress: string;
  }[];
}
