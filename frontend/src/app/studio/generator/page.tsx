"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Clock, Loader2, RefreshCw, Sparkles, XCircle } from "lucide-react";
import { Badge, Button, Card, ErrorBanner } from "@/components/ui/primitives";
import { studioService } from "@/services/analytics";
import { trendsService } from "@/services/trends";
import type { GenerationJob } from "@/types/api";
import { formatMs } from "@/utils/cn";

function StudioGeneratorInner() {
  const sp = useSearchParams();
  const qc = useQueryClient();
  const [topicId, setTopicId] = useState(sp.get("topicId") || "");
  const [topicTitle, setTopicTitle] = useState("");
  const [gameType, setGameType] = useState("multiple_choice");
  const [difficulty, setDifficulty] = useState("medium");
  const [questionCount, setQuestionCount] = useState(4);
  const [maxAttempts, setMaxAttempts] = useState(2);
  const [audience, setAudience] = useState("curious general players");
  const [simulateRetry, setSimulateRetry] = useState(true);
  const [activeJobId, setActiveJobId] = useState<string | null>(null);

  const topicsQ = useQuery({ queryKey: ["studio-trends"], queryFn: () => trendsService.list() });
  const jobsQ = useQuery({ queryKey: ["studio-jobs"], queryFn: () => studioService.listGenerationJobs() });

  const jobDetailQ = useQuery({
    queryKey: ["studio-job-detail", activeJobId],
    queryFn: () => studioService.getGenerationJob(activeJobId!),
    enabled: !!activeJobId,
    refetchInterval: (query) => {
      const st = query.state.data?.status;
      return st === "QUEUED" || st === "RUNNING" || st === "RETRYING" ? 800 : false;
    },
  });

  useEffect(() => {
    const paramTopic = sp.get("topicId");
    if (paramTopic) setTopicId(paramTopic);
  }, [sp]);

  const createMut = useMutation({
    mutationFn: () =>
      studioService.createGenerationJob({
        topic_id: topicId || null,
        topic_title: topicId ? null : topicTitle || "James Webb Space Telescope",
        game_type: gameType,
        difficulty,
        question_count: questionCount,
        max_attempts: maxAttempts,
        target_audience: audience,
        simulate_retry_demo: simulateRetry,
      }),
    onSuccess: (job) => {
      setActiveJobId(job.id);
      void qc.invalidateQueries({ queryKey: ["studio-jobs"] });
    },
  });

  const retryMut = useMutation({
    mutationFn: (id: string) => studioService.retryGenerationJob(id),
    onSuccess: (job) => {
      setActiveJobId(job.id);
      void qc.invalidateQueries({ queryKey: ["studio-jobs"] });
    },
  });

  const activeJob: GenerationJob | undefined = jobDetailQ.data;
  const inputCls =
    "w-full rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3 py-2 text-sm text-[#F2F5F7] focus:border-[#C8FF3E] focus:outline-none";

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">
          Content Generator
        </h1>
        <p className="text-sm text-[#98A3AD]">
          Enqueue an asynchronous generation & evaluation job with bounded retries and live stage polling.
        </p>
      </div>

      {createMut.isError && <ErrorBanner message={(createMut.error as Error).message} />}

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5 p-5 space-y-4">
          <h2 className="font-display text-base font-semibold">Job Configuration</h2>

          <div className="space-y-1.5">
            <label className="text-xs text-[#98A3AD]">Select trending topic (or enter custom)</label>
            <select value={topicId} onChange={(e) => setTopicId(e.target.value)} className={inputCls}>
              <option value="">Custom topic below...</option>
              {(topicsQ.data || []).map((t) => (
                <option key={t.id} value={t.id}>
                  [{t.category}] {t.title.slice(0, 56)}
                </option>
              ))}
            </select>
          </div>

          {!topicId && (
            <div className="space-y-1.5">
              <label className="text-xs text-[#98A3AD]">Custom Topic</label>
              <input
                value={topicTitle}
                onChange={(e) => setTopicTitle(e.target.value)}
                placeholder="e.g. James Webb Space Telescope"
                className={inputCls}
              />
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-xs text-[#98A3AD]">Game Type</label>
              <select value={gameType} onChange={(e) => setGameType(e.target.value)} className={inputCls}>
                <option value="multiple_choice">Trivia</option>
                <option value="true_false">True / False</option>
                <option value="word_scramble">Word Sprint</option>
                <option value="matching">Concept Match</option>
              </select>
            </div>
            <div className="space-y-1.5">
              <label className="text-xs text-[#98A3AD]">Difficulty</label>
              <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className={inputCls}>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-xs text-[#98A3AD]">Items count</label>
              <input
                type="number"
                min={2}
                max={6}
                value={questionCount}
                onChange={(e) => setQuestionCount(Number(e.target.value))}
                className={inputCls}
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs text-[#98A3AD]">Max attempts (1–3)</label>
              <input
                type="number"
                min={1}
                max={3}
                value={maxAttempts}
                onChange={(e) => setMaxAttempts(Number(e.target.value))}
                className={inputCls}
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs text-[#98A3AD]">Target Audience</label>
            <input value={audience} onChange={(e) => setAudience(e.target.value)} className={inputCls} />
          </div>

          <label className="flex items-start gap-2.5 rounded-lg border border-[#242B31] bg-[#161B20] p-3 text-xs text-[#D6DFE6] cursor-pointer">
            <input
              type="checkbox"
              checked={simulateRetry}
              onChange={(e) => setSimulateRetry(e.target.checked)}
              className="mt-0.5 accent-[#C8FF3E]"
            />
            <span>
              <strong>Demonstrate retry gate:</strong> in fixture mode, inject a duplicate option on Attempt 1 so the real playability validator triggers Attempt 2 regeneration.
            </span>
          </label>

          <Button className="w-full" size="lg" disabled={createMut.isPending} onClick={() => createMut.mutate()}>
            {createMut.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            Launch Generation Job
          </Button>
        </Card>

        <Card className="lg:col-span-7 p-5 space-y-5">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-semibold">Live Job Timeline</h2>
            {activeJob && (
              <div className="flex items-center gap-2">
                <Badge tone={activeJob.final_decision === "PUBLISHED" ? "emerald" : activeJob.status === "FAILED" ? "rose" : "lime"}>
                  {activeJob.final_decision || activeJob.status}
                </Badge>
                <Button size="sm" variant="secondary" onClick={() => retryMut.mutate(activeJob.id)}>
                  <RefreshCw className="h-3.5 w-3.5" />
                  Retry
                </Button>
              </div>
            )}
          </div>

          {!activeJob ? (
            <p className="text-sm text-[#98A3AD]">
              Launch a job or select a previous run below to inspect its stage-by-stage timeline, attempts, and provider metadata.
            </p>
          ) : (
            <div className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs font-mono">
                <div className="rounded-lg bg-[#161B20] p-2.5">
                  <p className="text-[10px] text-[#66717B]">PROVIDER</p>
                  <p className="text-[#F2F5F7]">{activeJob.provider || "pending"} {activeJob.is_fixture ? "(fixture)" : ""}</p>
                </div>
                <div className="rounded-lg bg-[#161B20] p-2.5">
                  <p className="text-[10px] text-[#66717B]">ATTEMPTS</p>
                  <p className="text-[#F2F5F7]">{activeJob.attempt_count} / {activeJob.max_attempts}</p>
                </div>
                <div className="rounded-lg bg-[#161B20] p-2.5">
                  <p className="text-[10px] text-[#66717B]">LATENCY</p>
                  <p className="text-[#F2F5F7]">{formatMs(activeJob.duration_ms)}</p>
                </div>
                <div className="rounded-lg bg-[#161B20] p-2.5">
                  <p className="text-[10px] text-[#66717B]">EST. COST</p>
                  <p className="text-[#F2F5F7]">
                    {activeJob.estimated_cost_usd === null ? "N/A" : `$${activeJob.estimated_cost_usd.toFixed(4)}`}
                  </p>
                </div>
              </div>

              <ol className="space-y-2 border-l border-[#2C353D] pl-4 ml-2">
                {activeJob.timeline.map((step, idx) => (
                  <li key={`${step.stage}-${idx}`} className="relative text-xs">
                    <span className="absolute -left-[23px] top-0.5 flex h-3.5 w-3.5 items-center justify-center rounded-full bg-[#0B0D0E]">
                      {step.status === "completed" ? (
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                      ) : step.status === "failed" ? (
                        <XCircle className="h-3.5 w-3.5 text-rose-400" />
                      ) : (
                        <Clock className="h-3.5 w-3.5 text-amber-300" />
                      )}
                    </span>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-[#F2F5F7]">{step.stage}</span>
                      <span className="font-mono text-[10px] uppercase text-[#66717B]">{step.status}</span>
                    </div>
                    {step.note && <p className="text-[#98A3AD] mt-0.5">{step.note}</p>}
                  </li>
                ))}
              </ol>

              <div className="flex flex-wrap gap-3 pt-2">
                {activeJob.game_id && activeJob.final_decision === "PUBLISHED" && (
                  <Link href={`/play/${activeJob.game_id}`}>
                    <Button size="sm">Play Generated Game</Button>
                  </Link>
                )}
                <Link href="/studio/evaluations">
                  <Button size="sm" variant="secondary">Inspect Evaluation & Retry Diff</Button>
                </Link>
              </div>
            </div>
          )}
        </Card>
      </div>

      <Card className="overflow-x-auto">
        <div className="border-b border-[#242B31] px-4 py-3 font-display text-sm font-semibold">
          Recent Jobs
        </div>
        <table className="w-full text-left text-xs">
          <thead className="bg-[#161B20] font-mono text-[10px] uppercase text-[#66717B]">
            <tr>
              <th className="px-4 py-2.5">Job ID</th>
              <th className="px-3 py-2.5">Stage</th>
              <th className="px-3 py-2.5">Provider</th>
              <th className="px-3 py-2.5 text-right">Attempts</th>
              <th className="px-3 py-2.5 text-right">Latency</th>
              <th className="px-3 py-2.5">Decision</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1D2328]">
            {(jobsQ.data || []).map((j) => (
              <tr
                key={j.id}
                onClick={() => setActiveJobId(j.id)}
                className={`cursor-pointer hover:bg-[#161B20]/80 ${activeJobId === j.id ? "bg-[#C8FF3E]/8" : ""}`}
              >
                <td className="px-4 py-2.5 font-mono text-[#F2F5F7]">{j.id.slice(0, 8)}</td>
                <td className="px-3 py-2.5 text-[#98A3AD]">{j.stage}</td>
                <td className="px-3 py-2.5 font-mono text-[#98A3AD]">{j.provider || "—"} {j.is_fixture ? "(fix)" : ""}</td>
                <td className="px-3 py-2.5 text-right font-mono">{j.attempt_count}</td>
                <td className="px-3 py-2.5 text-right font-mono">{formatMs(j.duration_ms)}</td>
                <td className="px-3 py-2.5">
                  <Badge tone={j.final_decision === "PUBLISHED" ? "emerald" : j.status === "FAILED" ? "rose" : "amber"}>
                    {j.final_decision || j.status}
                  </Badge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}

export default function StudioGeneratorPage() {
  return (
    <Suspense fallback={<div className="text-sm text-[#98A3AD]">Loading generator...</div>}>
      <StudioGeneratorInner />
    </Suspense>
  );
}
