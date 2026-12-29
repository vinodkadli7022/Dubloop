"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowRight,
  Brain,
  CheckCircle2,
  ExternalLink,
  Eye,
  Filter,
  GitCompare,
  Layers,
  Play,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  XCircle,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { ColdStartNotice } from "@/components/ui/ColdStartNotice";
import { Badge, Button, Card, EmptyState, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { GAME_TYPE_LABELS } from "@/config/env";
import { publicEngineService } from "@/services/public-engine";
import { cn } from "@/utils/cn";
import {
  formatQualityLabel,
  formatSourcePublisher,
  getProvenanceDisplay,
  isValidExternalUrl,
  QUALITY_SCORE_TOOLTIP,
} from "@/utils/labels";

type EngineTab = "topics" | "games" | "evaluations" | "learning";

export default function PublicEnginePage() {
  const [tab, setTab] = useState<EngineTab>("evaluations");
  const [selectedStage, setSelectedStage] = useState<number>(3);
  const [topicCategory, setTopicCategory] = useState("all");
  const [topicSource, setTopicSource] = useState("all");
  const [gameStatus, setGameStatus] = useState("all");
  const [gameType, setGameType] = useState("all");
  const [gameProv, setGameProv] = useState("all");
  const [evalDecision, setEvalDecision] = useState("all");
  const [selectedEvalId, setSelectedEvalId] = useState<string | null>(null);
  const [learningProv, setLearningProv] = useState<"all" | "real" | "synthetic">("all");

  const overviewQ = useQuery({
    queryKey: ["public-engine", "overview"],
    queryFn: publicEngineService.overview,
  });

  const topicsQ = useQuery({
    queryKey: ["public-engine", "trends", topicCategory, topicSource],
    queryFn: () => publicEngineService.trends({ category: topicCategory, source: topicSource }),
    enabled: tab === "topics",
  });

  const gamesQ = useQuery({
    queryKey: ["public-engine", "games", gameStatus, gameType, gameProv],
    queryFn: () =>
      publicEngineService.games({
        status: gameStatus,
        game_type: gameType,
        provenance: gameProv,
      }),
    enabled: tab === "games",
  });

  const evalsQ = useQuery({
    queryKey: ["public-engine", "evaluations", evalDecision],
    queryFn: () => publicEngineService.evaluations(evalDecision),
    enabled: tab === "evaluations",
  });

  const activeEvalId =
    selectedEvalId ||
    evalsQ.data?.find((e) => e.has_retry_comparison)?.id ||
    evalsQ.data?.find((e) => e.decision === "REJECTED")?.id ||
    evalsQ.data?.[0]?.id ||
    null;

  const evalDetailQ = useQuery({
    queryKey: ["public-engine", "eval-detail", activeEvalId],
    queryFn: () => publicEngineService.evaluationDetail(activeEvalId!),
    enabled: tab === "evaluations" && Boolean(activeEvalId),
  });

  const learningQ = useQuery({
    queryKey: ["public-engine", "learning", learningProv],
    queryFn: () => publicEngineService.learning(learningProv),
    enabled: tab === "learning",
  });

  const counts = overviewQ.data?.pipeline_counts;

  const stages: {
    id: number;
    label: string;
    metric: string;
    sub: string;
    targetTab: EngineTab;
  }[] = [
    {
      id: 0,
      label: "1. Discover signals",
      metric: counts ? String(counts.trend_observations) : "—",
      sub: "observations",
      targetTab: "topics",
    },
    {
      id: 1,
      label: "2. Cluster & rank",
      metric: counts ? String(counts.topics_clustered) : "—",
      sub: "topics",
      targetTab: "topics",
    },
    {
      id: 2,
      label: "3. Generate candidates",
      metric: counts ? String(counts.games_total) : "—",
      sub: "games created",
      targetTab: "games",
    },
    {
      id: 3,
      label: "4. Evaluate quality",
      metric: counts ? String(counts.evaluation_runs) : "—",
      sub: counts ? `${counts.games_rejected} rejected` : "eval runs",
      targetTab: "evaluations",
    },
    {
      id: 4,
      label: "5. Publish approved",
      metric: counts ? String(counts.games_published) : "—",
      sub: counts ? `${counts.ai_generated_published} AI · ${counts.curated_published} curated` : "live",
      targetTab: "games",
    },
    {
      id: 5,
      label: "6. Collect feedback",
      metric: counts ? String(counts.real_events + counts.synthetic_events) : "—",
      sub: counts ? `${counts.real_events} real · ${counts.synthetic_events} sim` : "events",
      targetTab: "learning",
    },
    {
      id: 6,
      label: "7. Update strategies",
      metric: counts ? String(counts.learning_cycles) : "—",
      sub: "learning cycles",
      targetTab: "learning",
    },
    {
      id: 7,
      label: "8. Repeat cycle",
      metric: overviewQ.data?.avg_quality_score != null ? `${overviewQ.data.avg_quality_score}` : "—",
      sub: "avg quality / 100",
      targetTab: "evaluations",
    },
  ];

  const strategyChartData =
    learningQ.data?.strategies[learningProv === "real" ? "real" : "synthetic"].map((s) => ({
      name: s.name.replace(/^Strategy [A-Z]:\s*/, ""),
      currentPct: Math.round(s.current_weight * 1000) / 10,
      previousPct: Math.round(s.previous_weight * 1000) / 10,
      observations: s.stats.observations,
    })) || [];

  const selectCls =
    "min-h-[40px] rounded-lg border border-[#2C353D] bg-[#121619] px-3 py-1.5 text-sm text-[#F2F5F7] focus:border-[#C8FF3E] focus:outline-none";

  return (
    <div className="min-h-screen bg-[#0B0D0E] pb-24 md:pb-14">
      <PlayNavbar />

      <main className="mx-auto max-w-6xl px-4 sm:px-6 py-8 space-y-8">
        {/* Header */}
        <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="cyan">
                <Eye className="h-3 w-3" />
                Public Read-Only View
              </Badge>
              {overviewQ.data?.provider && (
                <Badge tone={overviewQ.data.provider.is_live ? "lime" : "amber"}>
                  {overviewQ.data.provider.is_live
                    ? `Live Provider: ${overviewQ.data.provider.active} (${overviewQ.data.provider.model})`
                    : "Demo Mode: Deterministic Fixture"}
                </Badge>
              )}
            </div>
            <h1 className="font-display text-3xl sm:text-4xl font-bold tracking-tight">
              AI Content Engine
            </h1>
            <p className="max-w-2xl text-sm sm:text-base text-[#A8B3BD]">
              Inspect real persisted pipeline data: how DubLoop discovers topics, evaluates
              generated games, blocks defective drafts, compares retries, and adapts strategies
              from feedback. No credentials or write actions are exposed here.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <Button
              size="sm"
              variant="secondary"
              onClick={() => {
                void overviewQ.refetch();
                void topicsQ.refetch();
                void gamesQ.refetch();
                void evalsQ.refetch();
                void learningQ.refetch();
              }}
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </Button>
            <Link href="/play">
              <Button size="sm">
                <Play className="h-3.5 w-3.5 fill-current" />
                Play Games
              </Button>
            </Link>
          </div>
        </header>

        <ColdStartNotice active={overviewQ.isLoading} />

        {overviewQ.isError && (
          <ErrorBanner
            message={(overviewQ.error as Error)?.message || "Could not load engine overview."}
            onRetry={() => void overviewQ.refetch()}
          />
        )}

        {/* Interactive 8-Stage Pipeline */}
        <section className="space-y-3" aria-label="Content lifecycle pipeline">
          <div className="flex items-center justify-between">
            <h2 className="font-mono text-xs uppercase tracking-[0.16em] text-[#A8B3BD]">
              Interactive Pipeline (Click any stage)
            </h2>
            <span className="font-mono text-[11px] text-[#8A96A1]">Live database counts</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2.5">
            {stages.map((st) => {
              const active = selectedStage === st.id;
              return (
                <button
                  key={st.id}
                  type="button"
                  onClick={() => {
                    setSelectedStage(st.id);
                    setTab(st.targetTab);
                  }}
                  className={cn(
                    "flex flex-col items-start justify-between rounded-xl border p-3 text-left transition-all min-h-[96px] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3E]",
                    active
                      ? "border-[#C8FF3E] bg-[#C8FF3E]/10"
                      : "border-[#242B31] bg-[#121619] hover:border-[#323C45]",
                  )}
                >
                  <span
                    className={cn(
                      "text-[11px] font-medium leading-tight",
                      active ? "text-[#C8FF3E]" : "text-[#A8B3BD]",
                    )}
                  >
                    {st.label}
                  </span>
                  <div className="pt-2">
                    <div className="font-display text-xl font-bold tabular-nums text-[#F2F5F7]">
                      {st.metric}
                    </div>
                    <div className="text-[10px] text-[#8A96A1] leading-tight">{st.sub}</div>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        {/* Section Tabs */}
        <div
          role="tablist"
          aria-label="Engine inspector sections"
          className="flex gap-2 overflow-x-auto border-b border-[#242B31] pb-2"
        >
          {(
            [
              { id: "evaluations", label: "Evaluations & Retries", icon: ShieldCheck },
              { id: "games", label: "Game Candidates", icon: Layers },
              { id: "topics", label: "Trending Topics", icon: TrendingUp },
              { id: "learning", label: "Learning & Analytics", icon: Brain },
            ] as const
          ).map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={tab === id}
              onClick={() => setTab(id)}
              className={cn(
                "inline-flex shrink-0 items-center gap-2 rounded-lg px-4 py-2.5 text-sm font-semibold transition-colors min-h-[44px]",
                tab === id
                  ? "bg-[#C8FF3E] text-[#0B0D0E]"
                  : "bg-[#121619] text-[#A8B3BD] border border-[#242B31] hover:text-[#F2F5F7]",
              )}
            >
              <Icon className="h-4 w-4" />
              {label}
            </button>
          ))}
        </div>

        {/* TAB 1: EVALUATIONS & RETRIES */}
        {tab === "evaluations" && (
          <section className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="font-display text-xl font-bold">Evaluation Gates & Regeneration</h2>
                <p className="text-sm text-[#A8B3BD]">
                  Inspect real six-stage evaluation runs, blocked defective drafts, and before-and-after
                  retry comparisons.
                </p>
              </div>
              <select
                aria-label="Filter evaluations by decision"
                value={evalDecision}
                onChange={(e) => {
                  setEvalDecision(e.target.value);
                  setSelectedEvalId(null);
                }}
                className={selectCls}
              >
                <option value="all">All decisions</option>
                <option value="PUBLISHED">Published</option>
                <option value="REJECTED">Rejected</option>
                <option value="NEEDS_REVIEW">Needs review</option>
                <option value="REGENERATION_REQUIRED">Regeneration required</option>
              </select>
            </div>

            {evalsQ.isLoading && <Skeleton className="h-72 w-full rounded-2xl" />}
            {evalsQ.isError && (
              <ErrorBanner
                message={(evalsQ.error as Error).message}
                onRetry={() => void evalsQ.refetch()}
              />
            )}

            {!evalsQ.isLoading && evalsQ.data && (
              <div className="grid gap-5 lg:grid-cols-12">
                {/* List */}
                <div className="lg:col-span-5 space-y-2.5 max-h-[680px] overflow-y-auto pr-1">
                  {evalsQ.data.length === 0 ? (
                    <EmptyState
                      title="No evaluation runs match"
                      description="Select another decision filter to inspect persisted evaluations."
                    />
                  ) : (
                    evalsQ.data.map((ev) => {
                      const active = ev.id === activeEvalId;
                      return (
                        <button
                          key={ev.id}
                          type="button"
                          onClick={() => setSelectedEvalId(ev.id)}
                          className={cn(
                            "w-full rounded-xl border p-4 text-left transition-colors space-y-2",
                            active
                              ? "border-[#C8FF3E] bg-[#C8FF3E]/8"
                              : "border-[#242B31] bg-[#121619] hover:border-[#323C45]",
                          )}
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <Badge
                              tone={
                                ev.decision === "PUBLISHED"
                                  ? "emerald"
                                  : ev.decision === "REJECTED"
                                    ? "rose"
                                    : "amber"
                              }
                            >
                              {ev.decision.replace(/_/g, " ")}
                            </Badge>
                            <span className="font-mono text-xs tabular-nums text-[#F2F5F7]">
                              {ev.quality_score}/100
                            </span>
                          </div>
                          <p className="font-display text-sm font-semibold text-[#F2F5F7] line-clamp-1">
                            {ev.game_title || "Untitled draft"}
                          </p>
                          <div className="flex flex-wrap items-center gap-2 text-[11px] text-[#8A96A1] font-mono">
                            <span>Attempt #{ev.attempt_number}</span>
                            <span>·</span>
                            <span>{ev.evidence_count} source{ev.evidence_count === 1 ? "" : "s"}</span>
                            {ev.has_retry_comparison && (
                              <Badge tone="cyan" className="text-[10px]">
                                <GitCompare className="h-3 w-3" />
                                Retry Diff
                              </Badge>
                            )}
                          </div>
                        </button>
                      );
                    })
                  )}
                </div>

                {/* Detail */}
                <div className="lg:col-span-7 space-y-4">
                  {evalDetailQ.isLoading && <Skeleton className="h-96 w-full rounded-2xl" />}
                  {evalDetailQ.data && (
                    <>
                      <Card className="p-5 space-y-4">
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div className="space-y-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <Badge
                                tone={
                                  evalDetailQ.data.decision === "PUBLISHED"
                                    ? "emerald"
                                    : evalDetailQ.data.decision === "REJECTED"
                                      ? "rose"
                                      : "amber"
                                }
                              >
                                {evalDetailQ.data.decision.replace(/_/g, " ")}
                              </Badge>
                              <Badge tone={evalDetailQ.data.hard_gates_passed ? "emerald" : "rose"}>
                                {evalDetailQ.data.hard_gates_passed
                                  ? "All hard gates passed"
                                  : "Blocked by hard gate"}
                              </Badge>
                            </div>
                            <h3 className="font-display text-xl font-bold text-[#F2F5F7]">
                              {evalDetailQ.data.game_title || "Evaluation Run"}
                            </h3>
                            <p className="text-xs text-[#A8B3BD]">{evalDetailQ.data.summary}</p>
                          </div>
                          <div
                            title={QUALITY_SCORE_TOOLTIP}
                            className="rounded-xl border border-[#2C353D] bg-[#161B20] px-3.5 py-2 text-right"
                          >
                            <div className="font-mono text-[10px] uppercase text-[#8A96A1]">
                              Quality Score
                            </div>
                            <div className="font-display text-2xl font-bold tabular-nums text-[#C8FF3E]">
                              {evalDetailQ.data.quality_score}
                              <span className="text-xs font-normal text-[#8A96A1]">/100</span>
                            </div>
                          </div>
                        </div>

                        {evalDetailQ.data.decision_reasons?.length > 0 && (
                          <div className="rounded-xl border border-amber-500/30 bg-amber-500/8 p-3.5 space-y-1.5">
                            <p className="flex items-center gap-1.5 font-mono text-[11px] uppercase text-amber-300">
                              <AlertTriangle className="h-3.5 w-3.5" />
                              Gate Findings
                            </p>
                            <ul className="list-disc pl-5 text-xs text-amber-100 space-y-1">
                              {evalDetailQ.data.decision_reasons.map((r, i) => (
                                <li key={i}>{r}</li>
                              ))}
                            </ul>
                          </div>
                        )}

                        <div className="grid gap-2.5 sm:grid-cols-2">
                          {evalDetailQ.data.checks.map((chk) => (
                            <div
                              key={chk.id}
                              className={cn(
                                "rounded-xl border p-3.5 space-y-1.5",
                                chk.passed
                                  ? "border-emerald-500/25 bg-emerald-500/5"
                                  : "border-rose-500/30 bg-rose-500/8",
                              )}
                            >
                              <div className="flex items-center justify-between gap-2">
                                <span className="inline-flex items-center gap-1.5 text-xs font-semibold capitalize text-[#F2F5F7]">
                                  {chk.passed ? (
                                    <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                                  ) : (
                                    <XCircle className="h-4 w-4 text-rose-400" />
                                  )}
                                  {chk.check_type}
                                </span>
                                <span className="font-mono text-[10px] uppercase text-[#A8B3BD]">
                                  {chk.verdict.replace(/_/g, " ")}
                                  {chk.score !== null ? ` · ${chk.score}` : ""}
                                </span>
                              </div>
                              <p className="text-xs text-[#A8B3BD] leading-relaxed">
                                {chk.explanation}
                              </p>
                            </div>
                          ))}
                        </div>

                        {evalDetailQ.data.evidence_refs?.length > 0 && (
                          <div className="border-t border-[#1D2328] pt-3 space-y-2">
                            <p className="font-mono text-[11px] uppercase tracking-wider text-[#8A96A1]">
                              Supporting Evidence
                            </p>
                            <div className="space-y-2">
                              {evalDetailQ.data.evidence_refs.map((ev, i) => (
                                <div
                                  key={`${ev.id}-${i}`}
                                  className="rounded-lg border border-[#242B31] bg-[#0E1216] p-3 space-y-1"
                                >
                                  <div className="flex flex-wrap items-center justify-between gap-2">
                                    <span className="text-xs font-semibold text-[#F2F5F7]">
                                      {formatSourcePublisher(ev.source_name)} — {ev.title}
                                    </span>
                                    {isValidExternalUrl(ev.source_url) && (
                                      <a
                                        href={ev.source_url}
                                        target="_blank"
                                        rel="noreferrer"
                                        className="inline-flex items-center gap-1 font-mono text-[11px] text-[#5EEAD4] hover:underline"
                                      >
                                        Source
                                        <ExternalLink className="h-3 w-3" />
                                      </a>
                                    )}
                                  </div>
                                  {ev.excerpt && (
                                    <p className="text-xs text-[#A8B3BD] leading-relaxed">
                                      {ev.excerpt}
                                    </p>
                                  )}
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </Card>

                      {/* Before-and-After Regeneration Comparison */}
                      {evalDetailQ.data.attempt_comparison && (
                        <Card className="p-5 space-y-4 border-teal-400/30">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="flex items-center gap-2">
                              <GitCompare className="h-4 w-4 text-[#5EEAD4]" />
                              <h4 className="font-display text-base font-bold">
                                Before & After Regeneration Comparison
                              </h4>
                            </div>
                            <Badge tone="lime">
                              Score Delta:{" "}
                              {evalDetailQ.data.attempt_comparison.score_delta >= 0 ? "+" : ""}
                              {evalDetailQ.data.attempt_comparison.score_delta}
                            </Badge>
                          </div>
                          <div className="grid gap-3 sm:grid-cols-2">
                            <div className="rounded-xl border border-rose-500/30 bg-rose-500/5 p-3.5 space-y-2">
                              <div className="flex items-center justify-between">
                                <span className="font-mono text-xs font-semibold text-rose-300">
                                  Attempt #{evalDetailQ.data.attempt_comparison.initial_attempt.attempt_number} (Initial)
                                </span>
                                <span className="font-mono text-xs tabular-nums text-[#F2F5F7]">
                                  {evalDetailQ.data.attempt_comparison.initial_attempt.quality_score}/100
                                </span>
                              </div>
                              <Badge tone="rose">
                                {evalDetailQ.data.attempt_comparison.initial_attempt.decision.replace(/_/g, " ")}
                              </Badge>
                              <ul className="list-disc pl-4 text-xs text-rose-100 space-y-1">
                                {(evalDetailQ.data.attempt_comparison.initial_attempt.reasons || []).map((r, i) => (
                                  <li key={i}>{r}</li>
                                ))}
                              </ul>
                            </div>
                            <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-3.5 space-y-2">
                              <div className="flex items-center justify-between">
                                <span className="font-mono text-xs font-semibold text-emerald-300">
                                  Attempt #{evalDetailQ.data.attempt_comparison.improved_attempt.attempt_number} (Revised)
                                </span>
                                <span className="font-mono text-xs tabular-nums text-[#F2F5F7]">
                                  {evalDetailQ.data.attempt_comparison.improved_attempt.quality_score}/100
                                </span>
                              </div>
                              <Badge tone={evalDetailQ.data.attempt_comparison.improved_attempt.hard_gates_passed ? "emerald" : "amber"}>
                                {evalDetailQ.data.attempt_comparison.improved_attempt.decision.replace(/_/g, " ")}
                              </Badge>
                              <p className="text-xs text-[#A8B3BD]">
                                {evalDetailQ.data.attempt_comparison.improved_attempt.hard_gates_passed
                                  ? "Passed all mandatory hard gates after feedback-guided regeneration."
                                  : (evalDetailQ.data.attempt_comparison.improved_attempt.reasons || []).join(" · ")}
                              </p>
                            </div>
                          </div>
                        </Card>
                      )}
                    </>
                  )}
                </div>
              </div>
            )}
          </section>
        )}

        {/* TAB 2: GAME CANDIDATES */}
        {tab === "games" && (
          <section className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="font-display text-xl font-bold">Generated & Curated Candidates</h2>
                <p className="text-sm text-[#A8B3BD]">
                  Every candidate stored in the repository — including rejected and held drafts.
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <select aria-label="Filter by status" value={gameStatus} onChange={(e) => setGameStatus(e.target.value)} className={selectCls}>
                  <option value="all">All statuses</option>
                  <option value="published">Published</option>
                  <option value="rejected">Rejected</option>
                  <option value="needs_review">Needs review</option>
                </select>
                <select aria-label="Filter by format" value={gameType} onChange={(e) => setGameType(e.target.value)} className={selectCls}>
                  <option value="all">All formats</option>
                  <option value="multiple_choice">Trivia</option>
                  <option value="true_false">True / False</option>
                  <option value="word_scramble">Word Sprint</option>
                  <option value="matching">Concept Match</option>
                </select>
                <select aria-label="Filter by source" value={gameProv} onChange={(e) => setGameProv(e.target.value)} className={selectCls}>
                  <option value="all">All sources</option>
                  <option value="ai">AI Generated</option>
                  <option value="curated">Curated Demo</option>
                </select>
              </div>
            </div>

            {gamesQ.isLoading && <Skeleton className="h-72 w-full rounded-2xl" />}
            {gamesQ.isError && <ErrorBanner message={(gamesQ.error as Error).message} onRetry={() => void gamesQ.refetch()} />}

            {!gamesQ.isLoading && gamesQ.data && (
              <div className="grid gap-4 md:grid-cols-2">
                {gamesQ.data.items.map((g) => {
                  const prov = getProvenanceDisplay(g);
                  return (
                    <Card key={g.id} className="p-5 flex flex-col justify-between gap-4">
                      <div className="space-y-2.5">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge tone={g.status === "published" ? "emerald" : g.status === "rejected" ? "rose" : "amber"}>
                            {g.status.replace(/_/g, " ")}
                          </Badge>
                          <Badge tone={prov.tone}>{prov.label}</Badge>
                          <Badge tone="neutral">{GAME_TYPE_LABELS[g.game_type] || g.game_type}</Badge>
                          {g.quality_score != null && (
                            <span title={QUALITY_SCORE_TOOLTIP} className="ml-auto inline-flex items-center gap-1 font-mono text-[11px] text-emerald-300 tabular-nums">
                              <Sparkles className="h-3 w-3" />
                              {formatQualityLabel(g.quality_score)}
                            </span>
                          )}
                        </div>
                        <h3 className="font-display text-lg font-bold text-[#F2F5F7]">{g.title}</h3>
                        <p className="text-xs text-[#A8B3BD]">
                          Topic: <span className="text-[#F2F5F7]">{g.topic_title || g.category}</span> · Model:{" "}
                          <span className="font-mono">{g.model_id || g.provider}</span> · v{g.version_number}
                        </p>
                        {g.evidence_summary?.length > 0 && (
                          <p className="text-xs text-[#8A96A1]">
                            Evidence: {g.evidence_summary.map((e) => e.publisher).join(", ")}
                          </p>
                        )}
                      </div>
                      <div className="flex items-center justify-between pt-3 border-t border-[#1D2328]">
                        <span className="font-mono text-[11px] text-[#8A96A1] capitalize">
                          {g.category} · {g.difficulty}
                        </span>
                        {g.status === "published" && (
                          <Link href={`/play/${g.id}`} className="inline-flex items-center gap-1 text-xs font-semibold text-[#C8FF3E] hover:underline">
                            Play
                            <ArrowRight className="h-3.5 w-3.5" />
                          </Link>
                        )}
                      </div>
                    </Card>
                  );
                })}
              </div>
            )}
          </section>
        )}

        {/* TAB 3: TRENDING TOPICS */}
        {tab === "topics" && (
          <section className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="font-display text-xl font-bold">Trending Topic Intelligence</h2>
                <p className="text-sm text-[#A8B3BD]">
                  Normalized topic clusters scored on recency, source diversity, and confidence.
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Filter className="h-4 w-4 text-[#8A96A1]" />
                <select aria-label="Filter topics by category" value={topicCategory} onChange={(e) => setTopicCategory(e.target.value)} className={selectCls}>
                  <option value="all">All categories</option>
                  {["science", "technology", "space", "nature", "history", "sports", "geography", "language", "culture"].map((c) => (
                    <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1)}</option>
                  ))}
                </select>
                <select aria-label="Filter topics by source" value={topicSource} onChange={(e) => setTopicSource(e.target.value)} className={selectCls}>
                  <option value="all">All sources</option>
                  <option value="hacker_news">Hacker News</option>
                  <option value="wikimedia">Wikimedia</option>
                  <option value="dubloop_curated_fixture">Curated Reference</option>
                  <option value="manual">Editorial</option>
                </select>
              </div>
            </div>

            {topicsQ.isLoading && <Skeleton className="h-72 w-full rounded-2xl" />}
            {topicsQ.isError && <ErrorBanner message={(topicsQ.error as Error).message} onRetry={() => void topicsQ.refetch()} />}

            {!topicsQ.isLoading && topicsQ.data && (
              <div className="grid gap-4 md:grid-cols-2">
                {topicsQ.data.map((t) => (
                  <Card key={t.id} className="p-5 space-y-3">
                    <div className="flex items-start justify-between gap-3">
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge tone={t.is_fixture ? "amber" : "cyan"}>
                            {t.is_fixture ? "Curated Demo" : "Live Signal"}
                          </Badge>
                          <Badge tone="neutral">{t.category}</Badge>
                        </div>
                        <h3 className="font-display text-base font-bold text-[#F2F5F7]">{t.title}</h3>
                      </div>
                      <div className="text-right shrink-0">
                        <div className="font-display text-xl font-bold tabular-nums text-[#C8FF3E]">
                          {Math.round(t.trend_score * 100)}
                        </div>
                        <div className="font-mono text-[10px] text-[#8A96A1]">relevance</div>
                      </div>
                    </div>
                    <p className="text-xs text-[#A8B3BD] leading-relaxed line-clamp-2">{t.summary}</p>
                    <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[#1D2328] text-[11px] font-mono text-[#8A96A1]">
                      <span>Sources: {t.source_labels.join(", ") || "Reference"}</span>
                      <span>{t.generated_games_count} game{t.generated_games_count === 1 ? "" : "s"}</span>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </section>
        )}

        {/* TAB 4: LEARNING & ANALYTICS */}
        {tab === "learning" && (
          <section className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="font-display text-xl font-bold">Feedback & Strategy Optimization</h2>
                <p className="text-sm text-[#A8B3BD]">
                  DubLoop adapts which strategy weights to favor next using bounded rewards and
                  Thompson Sampling — it does not fine-tune Groq model weights.
                </p>
              </div>
              <div className="flex items-center gap-2">
                {(["all", "real", "synthetic"] as const).map((p) => (
                  <button
                    key={p}
                    type="button"
                    onClick={() => setLearningProv(p)}
                    className={cn(
                      "rounded-lg border px-3 py-1.5 text-xs font-medium capitalize min-h-[36px]",
                      learningProv === p
                        ? "border-[#C8FF3E] bg-[#C8FF3E]/12 text-[#C8FF3E]"
                        : "border-[#2C353D] bg-[#121619] text-[#A8B3BD]",
                    )}
                  >
                    {p === "all" ? "All" : p === "real" ? "Real Players" : "Simulated"}
                  </button>
                ))}
              </div>
            </div>

            {learningQ.isLoading && <Skeleton className="h-80 w-full rounded-2xl" />}
            {learningQ.isError && <ErrorBanner message={(learningQ.error as Error).message} onRetry={() => void learningQ.refetch()} />}

            {!learningQ.isLoading && learningQ.data && (
              <>
                <div className="rounded-xl border border-[#2C353D] bg-[#121619] px-4 py-3 text-xs text-[#A8B3BD]">
                  Provenance split:{" "}
                  <strong className="text-[#F2F5F7]">
                    {learningQ.data.provenance_breakdown.real_events} real player events
                  </strong>{" "}
                  ·{" "}
                  <strong className="text-amber-300">
                    {learningQ.data.provenance_breakdown.synthetic_events} simulated events
                  </strong>
                  . Simulated data tests learning mechanics and never represents real user adoption.
                </div>

                <div className="grid gap-3 grid-cols-2 lg:grid-cols-5">
                  {[
                    { label: "Starts", value: learningQ.data.engagement_metrics.starts },
                    {
                      label: "Completion rate",
                      value: `${Math.round(learningQ.data.engagement_metrics.completion_rate * 100)}%`,
                    },
                    {
                      label: "Skip rate",
                      value: `${Math.round(learningQ.data.engagement_metrics.skip_rate * 100)}%`,
                    },
                    {
                      label: "Avg accuracy",
                      value:
                        learningQ.data.engagement_metrics.avg_accuracy_pct != null
                          ? `${learningQ.data.engagement_metrics.avg_accuracy_pct}%`
                          : "—",
                    },
                    {
                      label: "Likes / Dislikes",
                      value: `${learningQ.data.engagement_metrics.likes} / ${learningQ.data.engagement_metrics.dislikes}`,
                    },
                  ].map((m) => (
                    <Card key={m.label} className="p-4">
                      <p className="font-mono text-[10px] uppercase text-[#8A96A1]">{m.label}</p>
                      <p className="mt-1 font-display text-2xl font-bold tabular-nums text-[#F2F5F7]">
                        {m.value}
                      </p>
                    </Card>
                  ))}
                </div>

                <Card className="p-5 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h3 className="font-display text-base font-bold">
                        Thompson Sampling Strategy Allocation ({learningProv === "real" ? "Real" : "Simulated / Baseline"})
                      </h3>
                      <p className="text-xs text-[#A8B3BD]">
                        Minimum 10% exploration floor prevents premature lock-in while exploiting higher-reward formats.
                      </p>
                    </div>
                  </div>
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={strategyChartData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1F262C" />
                        <XAxis dataKey="name" stroke="#8A96A1" fontSize={12} />
                        <YAxis stroke="#8A96A1" fontSize={12} unit="%" />
                        <Tooltip
                          cursor={{ fill: "rgba(200,255,62,0.06)" }}
                          contentStyle={{
                            backgroundColor: "#121619",
                            borderColor: "#2C353D",
                            borderRadius: 12,
                            color: "#F2F5F7",
                          }}
                        />
                        <Bar dataKey="previousPct" name="Previous %" fill="#3B4752" radius={[6, 6, 0, 0]} />
                        <Bar dataKey="currentPct" name="Current %" fill="#C8FF3E" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </Card>

                {learningQ.data.cycles.length > 0 && (
                  <Card className="p-5 space-y-3">
                    <h3 className="font-display text-base font-bold">Recent Learning Updates</h3>
                    <div className="space-y-2.5">
                      {learningQ.data.cycles.map((c) => (
                        <div
                          key={c.id}
                          className="rounded-xl border border-[#242B31] bg-[#0E1216] p-3.5 space-y-1.5"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-mono text-xs font-semibold text-[#F2F5F7]">
                              Cycle #{c.cycle_number} · {c.algorithm}
                            </span>
                            <Badge tone={c.provenance === "real" ? "cyan" : "amber"}>
                              {c.provenance === "real" ? "Real" : "Simulated"} · {c.events_processed} events
                            </Badge>
                          </div>
                          <p className="text-xs text-[#A8B3BD]">{c.rationale}</p>
                        </div>
                      ))}
                    </div>
                  </Card>
                )}
              </>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
