"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, ExternalLink, GitCompare, ShieldAlert, XCircle } from "lucide-react";
import { Badge, Card, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { studioService } from "@/services/analytics";
import type { EvaluationDetail } from "@/types/api";

const VERDICT_TONE: Record<string, "emerald" | "rose" | "amber" | "neutral"> = {
  supported: "emerald",
  pass: "emerald",
  contradicted: "rose",
  fail: "rose",
  insufficient_evidence: "amber",
  warn: "amber",
  not_applicable: "neutral",
};

export default function StudioEvaluationsPage() {
  const [decisionFilter, setDecisionFilter] = useState("all");
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const listQ = useQuery({
    queryKey: ["studio-evals", decisionFilter],
    queryFn: () => studioService.listEvaluations(decisionFilter),
  });

  const activeId = selectedId || listQ.data?.[0]?.id || null;

  const detailQ = useQuery({
    queryKey: ["studio-eval-detail", activeId],
    queryFn: () => studioService.getEvaluation(activeId!),
    enabled: !!activeId,
  });

  const detail: EvaluationDetail | undefined = detailQ.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">
            AI Evaluation Dashboard
          </h1>
          <p className="text-sm text-[#98A3AD]">
            Inspect all 6 gates, evidence citations, factual verdicts, retry diffs, and the 5 core questions for every generated game.
          </p>
        </div>
        <select
          value={decisionFilter}
          onChange={(e) => {
            setDecisionFilter(e.target.value);
            setSelectedId(null);
          }}
          className="rounded-lg border border-[#2C353D] bg-[#121619] px-3 py-2 text-xs font-mono text-[#F2F5F7]"
        >
          <option value="all">All decisions</option>
          <option value="PUBLISHED">PUBLISHED</option>
          <option value="REGENERATION_REQUIRED">REGENERATION_REQUIRED</option>
          <option value="NEEDS_REVIEW">NEEDS_REVIEW</option>
          <option value="REJECTED">REJECTED</option>
        </select>
      </div>

      {listQ.isLoading && <Skeleton className="h-72 rounded-2xl" />}
      {listQ.isError && <ErrorBanner message={(listQ.error as Error).message} onRetry={() => void listQ.refetch()} />}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Evaluation list */}
        <Card className="lg:col-span-4 divide-y divide-[#1D2328] max-h-[780px] overflow-y-auto">
          {(listQ.data || []).map((run) => (
            <button
              key={run.id}
              onClick={() => setSelectedId(run.id)}
              className={`w-full text-left p-4 space-y-2 hover:bg-[#161B20] transition-colors ${
                activeId === run.id ? "bg-[#C8FF3E]/8 border-l-2 border-l-[#C8FF3E]" : ""
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <Badge
                  tone={
                    run.decision === "PUBLISHED"
                      ? "emerald"
                      : run.decision === "REJECTED"
                      ? "rose"
                      : "amber"
                  }
                >
                  {run.decision}
                </Badge>
                <span className="font-mono text-xs font-bold tabular-nums text-[#F2F5F7]">
                  {run.quality_score}/100
                </span>
              </div>
              <p className="text-sm font-semibold text-[#F2F5F7] line-clamp-1">
                {run.game_title || "Evaluation Run"}
              </p>
              <p className="font-mono text-[10px] text-[#66717B]">
                Attempt #{run.attempt_number} · {run.rule_version} · gates:{" "}
                {run.hard_gates_passed ? "PASS" : "BLOCKED"}
              </p>
            </button>
          ))}
        </Card>

        {/* Inspector */}
        <div className="lg:col-span-8 space-y-5">
          {detailQ.isLoading && <Skeleton className="h-96 rounded-2xl" />}
          {detail && (
            <>
              <Card className="p-5 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge
                        tone={
                          detail.decision === "PUBLISHED"
                            ? "emerald"
                            : detail.decision === "REJECTED"
                            ? "rose"
                            : "amber"
                        }
                      >
                        {detail.decision}
                      </Badge>
                      <Badge tone="neutral">{detail.evaluator_mode}</Badge>
                      <span className="font-mono text-xs text-[#66717B]">
                        Attempt #{detail.attempt_number}
                      </span>
                    </div>
                    <h2 className="font-display text-xl font-bold text-[#F2F5F7]">
                      {detail.game_title || "Untitled Draft"}
                    </h2>
                    <p className="text-xs text-[#98A3AD]">{detail.summary}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-mono text-[10px] uppercase text-[#66717B]">Quality Score</p>
                    <p className="font-display text-3xl font-bold tabular-nums text-[#C8FF3E]">
                      {detail.quality_score}
                    </p>
                  </div>
                </div>

                {!detail.hard_gates_passed && (
                  <div className="rounded-xl border border-rose-500/35 bg-rose-500/10 p-3.5 space-y-1">
                    <p className="flex items-center gap-1.5 font-mono text-xs font-semibold text-rose-200 uppercase">
                      <ShieldAlert className="h-4 w-4" />
                      Publication Gate Blocked
                    </p>
                    <ul className="list-disc pl-5 text-xs text-rose-100 space-y-0.5">
                      {detail.decision_reasons.map((r, i) => <li key={i}>{r}</li>)}
                    </ul>
                  </div>
                )}

                {/* 6 checks matrix */}
                <div className="grid gap-2.5 sm:grid-cols-2">
                  {detail.checks.map((c) => (
                    <div
                      key={c.id}
                      className="rounded-xl border border-[#242B31] bg-[#161B20] p-3 space-y-1.5"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-xs font-semibold uppercase text-[#F2F5F7] flex items-center gap-1.5">
                          {c.passed ? (
                            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                          ) : (
                            <XCircle className="h-3.5 w-3.5 text-rose-400" />
                          )}
                          {c.check_type}
                        </span>
                        <Badge tone={VERDICT_TONE[c.verdict] || "neutral"}>{c.verdict}</Badge>
                      </div>
                      <p className="text-[11px] text-[#98A3AD] leading-relaxed">{c.explanation}</p>
                      <div className="flex items-center justify-between font-mono text-[10px] text-[#66717B]">
                        <span>{c.is_hard_gate ? "HARD GATE" : "SCORED"}</span>
                        <span>Score: {c.score ?? "N/A"}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>

              {/* The 5 Core Questions */}
              <Card className="p-5 space-y-3">
                <h3 className="font-display text-base font-semibold">Five Core Questions</h3>
                <div className="grid gap-3 sm:grid-cols-2 text-xs">
                  <div className="rounded-lg border border-[#242B31] bg-[#161B20] p-3 space-y-1">
                    <p className="font-mono text-[10px] uppercase text-[#C8FF3E]">1. Why was this generated?</p>
                    <p className="text-[#E2E8ED]">{detail.five_questions.why_generated.reason}</p>
                    <p className="text-[#66717B]">Strategy: {detail.five_questions.why_generated.strategy}</p>
                  </div>
                  <div className="rounded-lg border border-[#242B31] bg-[#161B20] p-3 space-y-1">
                    <p className="font-mono text-[10px] uppercase text-[#C8FF3E]">2. Is its content accurate?</p>
                    <p className="text-[#E2E8ED]">{detail.five_questions.is_accurate.explanation}</p>
                    <p className="text-[#66717B]">Verdict: {detail.five_questions.is_accurate.verdict} ({detail.five_questions.is_accurate.evidence_count} evidence refs)</p>
                  </div>
                  <div className="rounded-lg border border-[#242B31] bg-[#161B20] p-3 space-y-1">
                    <p className="font-mono text-[10px] uppercase text-[#C8FF3E]">3. Is it genuinely playable?</p>
                    <p className="text-[#E2E8ED]">{detail.five_questions.is_playable.explanation}</p>
                  </div>
                  <div className="rounded-lg border border-[#242B31] bg-[#161B20] p-3 space-y-1">
                    <p className="font-mono text-[10px] uppercase text-[#C8FF3E]">4. How did players respond?</p>
                    <p className="text-[#E2E8ED] font-mono">
                      Real: {detail.five_questions.how_players_responded.real.plays} plays / {detail.five_questions.how_players_responded.real.completions} done
                    </p>
                    <p className="text-amber-300 font-mono">
                      Synthetic: {detail.five_questions.how_players_responded.synthetic.plays} plays / {detail.five_questions.how_players_responded.synthetic.completions} done
                    </p>
                  </div>
                </div>
                <div className="rounded-lg border border-[#C8FF3E]/25 bg-[#C8FF3E]/6 p-3 text-xs">
                  <p className="font-mono text-[10px] uppercase text-[#C8FF3E] mb-0.5">5. What should the system do differently next time?</p>
                  <p className="text-[#F2F5F7]">{detail.five_questions.what_to_do_next}</p>
                </div>
              </Card>

              {/* Retry Attempt Comparison Diff */}
              {detail.attempt_comparison && (
                <Card className="p-5 space-y-3 border-[#5EEAD4]/30">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="font-display text-base font-semibold flex items-center gap-2">
                      <GitCompare className="h-4 w-4 text-[#5EEAD4]" />
                      Initial vs Improved Regeneration Comparison
                    </h3>
                    <Badge tone={detail.attempt_comparison.score_delta >= 0 ? "emerald" : "amber"}>
                      Delta {detail.attempt_comparison.score_delta >= 0 ? "+" : ""}
                      {detail.attempt_comparison.score_delta} pts
                    </Badge>
                  </div>
                  <div className="grid gap-3 md:grid-cols-2 text-xs">
                    {[
                      { label: "Initial Attempt", item: detail.attempt_comparison.initial_attempt },
                      { label: "Improved Attempt", item: detail.attempt_comparison.improved_attempt },
                    ].map(({ label, item }) => (
                      <div key={label} className="rounded-xl border border-[#242B31] bg-[#0B0D0E] p-3 space-y-2">
                        <div className="flex items-center justify-between">
                          <span className="font-mono font-semibold text-[#F2F5F7]">{label} (#{item.attempt_number})</span>
                          <Badge tone={item.decision === "PUBLISHED" ? "emerald" : "rose"}>
                            {item.decision} ({item.quality_score})
                          </Badge>
                        </div>
                        <ul className="list-disc pl-4 text-[#98A3AD] space-y-0.5">
                          {item.reasons.map((r, i) => <li key={i}>{r}</li>)}
                        </ul>
                        <pre className="max-h-44 overflow-auto rounded bg-[#121619] p-2 font-mono text-[10px] text-[#98A3AD]">
                          {JSON.stringify(item.content, null, 2)}
                        </pre>
                      </div>
                    ))}
                  </div>
                </Card>
              )}

              {/* Evidence references */}
              {detail.evidence_refs.length > 0 && (
                <Card className="p-5 space-y-3">
                  <h3 className="font-display text-sm font-semibold">Cited Evidence References</h3>
                  <div className="space-y-2">
                    {detail.evidence_refs.map((ev) => (
                      <div key={ev.id} className="rounded-lg border border-[#242B31] bg-[#161B20] p-3 text-xs space-y-1">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-[#F2F5F7]">{ev.title}</span>
                          <a href={ev.source_url} target="_blank" rel="noreferrer" className="text-[#5EEAD4] hover:underline inline-flex items-center gap-1 font-mono">
                            {ev.source_name} <ExternalLink className="h-3 w-3" />
                          </a>
                        </div>
                        <p className="text-[#98A3AD]">{ev.excerpt}</p>
                      </div>
                    ))}
                  </div>
                </Card>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
