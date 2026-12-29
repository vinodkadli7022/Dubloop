"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertCircle, ArrowRight } from "lucide-react";
import { Badge, Card, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { studioService } from "@/services/analytics";
import { formatMs, formatPct } from "@/utils/cn";

export default function StudioOverviewPage() {
  const [provenance, setProvenance] = useState<"all" | "real" | "synthetic">("all");
  const [days, setDays] = useState(30);

  const overviewQ = useQuery({
    queryKey: ["studio-overview", provenance, days],
    queryFn: () => studioService.getOverview(provenance, days),
  });
  const funnelQ = useQuery({
    queryKey: ["studio-funnel", provenance],
    queryFn: () => studioService.getFunnel(provenance),
  });
  const catsQ = useQuery({
    queryKey: ["studio-categories", provenance, days],
    queryFn: () => studioService.getCategories(provenance, days),
  });

  const ov = overviewQ.data as Record<string, any> | undefined;
  const cm = ov?.content_metrics;
  const em = ov?.engagement_metrics;
  const pb = ov?.provenance_breakdown;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">
            Studio Overview
          </h1>
          <p className="text-sm text-[#98A3AD]">
            Live database metrics separating real player activity from synthetic simulations.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={provenance}
            onChange={(e) => setProvenance(e.target.value as "all" | "real" | "synthetic")}
            className="rounded-lg border border-[#2C353D] bg-[#121619] px-3 py-2 text-xs font-mono text-[#F2F5F7]"
          >
            <option value="all">Provenance: All (Labeled)</option>
            <option value="real">Real Events Only</option>
            <option value="synthetic">Synthetic Simulation Only</option>
          </select>
          <select
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="rounded-lg border border-[#2C353D] bg-[#121619] px-3 py-2 text-xs font-mono text-[#F2F5F7]"
          >
            <option value={7}>Last 7d</option>
            <option value={30}>Last 30d</option>
            <option value={0}>All time</option>
          </select>
        </div>
      </div>

      {pb && (
        <div className="flex flex-wrap items-center gap-2 text-xs font-mono">
          <Badge tone="emerald">Real Events: {pb.real_events}</Badge>
          <Badge tone="amber">Synthetic Events: {pb.synthetic_events}</Badge>
          {provenance === "synthetic" && (
            <span className="text-amber-300">Viewing SIMULATION data — not real player demand.</span>
          )}
        </div>
      )}

      {overviewQ.isLoading && <Skeleton className="h-40 rounded-2xl" />}
      {overviewQ.isError && (
        <ErrorBanner
          message={(overviewQ.error as Error).message}
          onRetry={() => void overviewQ.refetch()}
        />
      )}

      {cm && em && (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {[
              { label: "Games Generated", val: cm.games_generated, sub: `${cm.published_games} published · ${cm.rejected_games} rejected` },
              { label: "Factuality Pass", val: formatPct(cm.factual_verification_pass_rate), sub: `${cm.factual_checks_total} factual checks` },
              { label: "Avg Quality Score", val: `${cm.avg_quality_score}/100`, sub: "Hard gates enforced" },
              { label: "Completion Rate", val: formatPct(em.completion_rate), sub: `${em.completions}/${em.starts} sessions` },
              { label: "Skip Rate", val: formatPct(em.skip_rate), sub: `Avg gen ${formatMs(cm.avg_generation_latency_ms)}` },
            ].map((k) => (
              <Card key={k.label} className="p-4 space-y-1">
                <p className="font-mono text-[10px] uppercase tracking-wider text-[#66717B]">{k.label}</p>
                <p className="font-display text-2xl font-bold tabular-nums text-[#F2F5F7]">{k.val}</p>
                <p className="text-[11px] text-[#98A3AD]">{k.sub}</p>
              </Card>
            ))}
          </div>

          <div className="flex flex-wrap gap-3 text-xs font-mono text-[#66717B]">
            <span>
              Est. LLM Cost:{" "}
              <strong className="text-[#98A3AD]">
                {cm.estimated_llm_cost_usd === null ? "N/A (fixture / unpriced)" : `$${cm.estimated_llm_cost_usd.toFixed(4)}`}
              </strong>
            </span>
            <span>·</span>
            <span>Low sample warning: {em.low_sample_warning ? "Yes (<10 starts)" : "No"}</span>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="p-5 space-y-4">
              <h2 className="font-display text-base font-semibold">Content Generation Funnel</h2>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={funnelQ.data?.content_funnel || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#242B31" />
                    <XAxis dataKey="stage" stroke="#66717B" fontSize={12} />
                    <YAxis stroke="#66717B" fontSize={12} />
                    <Tooltip
                      cursor={{ fill: "rgba(255,255,255,0.04)" }}
                      contentStyle={{ backgroundColor: "#121619", border: "1px solid #2C353D", borderRadius: 8 }}
                    />
                    <Bar dataKey="count" fill="#C8FF3E" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="p-5 space-y-4">
              <h2 className="font-display text-base font-semibold">Top Categories by Completion</h2>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={(catsQ.data || []).slice(0, 6)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#242B31" />
                    <XAxis dataKey="category" stroke="#66717B" fontSize={11} />
                    <YAxis stroke="#66717B" fontSize={11} tickFormatter={(v) => `${Math.round(v * 100)}%`} />
                    <Tooltip
                      cursor={{ fill: "rgba(255,255,255,0.04)" }}
                      formatter={(val: number) => `${(val * 100).toFixed(1)}%`}
                      contentStyle={{ backgroundColor: "#121619", border: "1px solid #2C353D", borderRadius: 8 }}
                    />
                    <Bar dataKey="completion_rate" fill="#5EEAD4" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="font-display text-base font-semibold">Recent Generation Jobs</h2>
                <Link href="/studio/generator" className="text-xs text-[#C8FF3E] hover:underline inline-flex items-center gap-1">
                  Open Generator <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
              <div className="space-y-2">
                {(ov.recent_jobs || []).map((j: any) => (
                  <div key={j.id} className="flex items-center justify-between gap-3 rounded-lg border border-[#242B31] bg-[#161B20] px-3 py-2 text-xs">
                    <div className="min-w-0">
                      <p className="font-mono text-[#F2F5F7] truncate">{j.id.slice(0, 8)} · {j.stage}</p>
                      <p className="text-[#66717B]">{j.provider || "pending"} {j.is_fixture ? "(fixture)" : ""}</p>
                    </div>
                    <Badge tone={j.final_decision === "PUBLISHED" ? "emerald" : j.status === "FAILED" ? "rose" : "amber"}>
                      {j.final_decision || j.status}
                    </Badge>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="font-display text-base font-semibold">Latest Learning Cycle & Alerts</h2>
                <Link href="/studio/learning" className="text-xs text-[#C8FF3E] hover:underline inline-flex items-center gap-1">
                  Learning Engine <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
              {ov.latest_learning_cycle ? (
                <div className="rounded-lg border border-[#242B31] bg-[#161B20] p-3 space-y-1.5 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-semibold text-[#C8FF3E]">
                      Cycle #{ov.latest_learning_cycle.cycle_number}
                    </span>
                    <Badge tone={ov.latest_learning_cycle.provenance === "synthetic" ? "amber" : "emerald"}>
                      {ov.latest_learning_cycle.provenance}
                    </Badge>
                  </div>
                  <p className="text-[#98A3AD]">{ov.latest_learning_cycle.events_processed} events processed</p>
                  <p className="text-[#D6DFE6] line-clamp-3">{ov.latest_learning_cycle.rationale}</p>
                </div>
              ) : (
                <p className="text-xs text-[#98A3AD]">No learning cycle has run yet. Trigger one in Learning Engine.</p>
              )}

              {(ov.failed_job_alerts || []).length > 0 && (
                <div className="space-y-1.5 pt-2">
                  {ov.failed_job_alerts.map((f: any) => (
                    <div key={f.id} className="flex items-center gap-2 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
                      <AlertCircle className="h-4 w-4 shrink-0" />
                      <span className="truncate">{f.error_category}: {f.error_message}</span>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
