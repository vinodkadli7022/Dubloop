"use client";

import { useState } from "react";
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
import { Badge, Card, Skeleton } from "@/components/ui/primitives";
import { studioService } from "@/services/analytics";
import { formatPct } from "@/utils/cn";

export default function StudioAnalyticsPage() {
  const [provenance, setProvenance] = useState<"all" | "real" | "synthetic">("all");

  const funnelQ = useQuery({
    queryKey: ["studio-funnel", provenance],
    queryFn: () => studioService.getFunnel(provenance),
  });
  const catsQ = useQuery({
    queryKey: ["studio-categories", provenance, 30],
    queryFn: () => studioService.getCategories(provenance, 30),
  });
  const gamesQ = useQuery({
    queryKey: ["studio-game-analytics", provenance],
    queryFn: () => studioService.getGameAnalytics(provenance),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">
            Player Analytics
          </h1>
          <p className="text-sm text-[#98A3AD]">
            Metrics computed from append-only events using explicit denominators and minimum sample warnings.
          </p>
        </div>
        <select
          value={provenance}
          onChange={(e) => setProvenance(e.target.value as "all" | "real" | "synthetic")}
          className="rounded-lg border border-[#2C353D] bg-[#121619] px-3 py-2 text-xs font-mono text-[#F2F5F7]"
        >
          <option value="all">All Events (Labeled)</option>
          <option value="real">Real Players Only</option>
          <option value="synthetic">Synthetic Simulation Only</option>
        </select>
      </div>

      {provenance === "synthetic" && (
        <div className="rounded-xl border border-amber-500/35 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-200 font-medium">
          SIMULATION DATA — Synthetic player events validate feedback plumbing only; they do not establish real-world user demand.
        </div>
      )}

      <Card className="p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-display text-base font-semibold">Player Engagement Funnel</h2>
          <span className="font-mono text-[10px] text-[#66717B]">
            Start=starts/impressions · Comp=completed/starts · Skip=early_skips/impressions
          </span>
        </div>
        {funnelQ.isLoading ? (
          <Skeleton className="h-56" />
        ) : (
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={funnelQ.data?.player_funnel || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#242B31" />
                <XAxis dataKey="stage" stroke="#66717B" fontSize={12} />
                <YAxis stroke="#66717B" fontSize={12} />
                <Tooltip cursor={{ fill: "rgba(255,255,255,0.04)" }} contentStyle={{ backgroundColor: "#121619", border: "1px solid #2C353D", borderRadius: 8 }} />
                <Bar dataKey="count" fill="#C8FF3E" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="overflow-x-auto">
          <div className="border-b border-[#242B31] px-4 py-3 font-display text-sm font-semibold">
            Category Performance
          </div>
          <table className="w-full text-left text-xs">
            <thead className="bg-[#161B20] font-mono text-[10px] uppercase text-[#66717B]">
              <tr>
                <th className="px-4 py-2.5">Category</th>
                <th className="px-3 py-2.5 text-right">Imp</th>
                <th className="px-3 py-2.5 text-right">Start %</th>
                <th className="px-3 py-2.5 text-right">Comp %</th>
                <th className="px-3 py-2.5 text-right">Skip %</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1D2328]">
              {(catsQ.data || []).length === 0 ? (
                <tr><td colSpan={5} className="px-4 py-6 text-center text-[#98A3AD]">No events recorded for this provenance filter yet.</td></tr>
              ) : (
                (catsQ.data || []).map((r) => (
                  <tr key={r.category}>
                    <td className="px-4 py-2.5 capitalize font-medium text-[#F2F5F7]">
                      {r.category} {r.low_sample && <Badge tone="amber" className="ml-1">n&lt;10</Badge>}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono">{r.impressions}</td>
                    <td className="px-3 py-2.5 text-right font-mono">{formatPct(r.start_rate)}</td>
                    <td className="px-3 py-2.5 text-right font-mono text-[#C8FF3E]">{formatPct(r.completion_rate)}</td>
                    <td className="px-3 py-2.5 text-right font-mono">{formatPct(r.skip_rate)}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Card>

        <Card className="overflow-x-auto">
          <div className="border-b border-[#242B31] px-4 py-3 font-display text-sm font-semibold">
            Individual Game Metrics
          </div>
          <table className="w-full text-left text-xs">
            <thead className="bg-[#161B20] font-mono text-[10px] uppercase text-[#66717B]">
              <tr>
                <th className="px-4 py-2.5">Game</th>
                <th className="px-3 py-2.5 text-right">Q</th>
                <th className="px-3 py-2.5 text-right">Starts</th>
                <th className="px-3 py-2.5 text-right">Comp %</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1D2328]">
              {(gamesQ.data || []).map((g) => (
                <tr key={g.game_id}>
                  <td className="px-4 py-2.5">
                    <p className="font-medium text-[#F2F5F7] line-clamp-1">{g.title}</p>
                    <p className="font-mono text-[10px] text-[#66717B]">{g.category}</p>
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono">{g.quality_score ?? "—"}</td>
                  <td className="px-3 py-2.5 text-right font-mono">{g.starts}</td>
                  <td className="px-3 py-2.5 text-right font-mono text-[#5EEAD4]">{formatPct(g.completion_rate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </div>
    </div>
  );
}
