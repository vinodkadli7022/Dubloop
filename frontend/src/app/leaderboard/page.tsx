"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Trophy } from "lucide-react";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { Badge, Card, EmptyState, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { authService } from "@/services/auth";

export default function LeaderboardPage() {
  const [provenance, setProvenance] = useState("real");
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["leaderboard", provenance],
    queryFn: () => authService.getLeaderboard(provenance),
  });

  return (
    <div className="min-h-screen bg-[#0B0D0E] pb-24 md:pb-12">
      <PlayNavbar />
      <main className="mx-auto max-w-4xl px-4 sm:px-6 py-8 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <h1 className="font-display text-3xl font-bold tracking-tight flex items-center gap-2.5">
              <Trophy className="h-7 w-7 text-[#C8FF3E]" />
              Leaderboard
            </h1>
            <p className="text-sm text-[#98A3AD]">
              Real authenticated player scores computed strictly server-side.
            </p>
          </div>
          <select
            value={provenance}
            onChange={(e) => setProvenance(e.target.value)}
            className="rounded-lg border border-[#2C353D] bg-[#121619] px-3 py-2 text-xs font-mono text-[#F2F5F7]"
          >
            <option value="real">Real Players Only</option>
            <option value="synthetic">Synthetic Simulation</option>
            <option value="all">All (Mixed)</option>
          </select>
        </div>

        {isLoading && <Skeleton className="h-64 rounded-2xl" />}
        {isError && <ErrorBanner message={(error as Error).message} onRetry={() => void refetch()} />}

        {!isLoading && !isError && data && data.entries.length === 0 && (
          <EmptyState
            title="No completed ranked runs yet"
            description="Sign in and complete games in DubLoop Play to appear on the real leaderboard."
          />
        )}

        {!isLoading && !isError && data && data.entries.length > 0 && (
          <Card className="overflow-hidden">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[#242B31] bg-[#161B20] font-mono text-[11px] uppercase text-[#66717B]">
                <tr>
                  <th className="px-4 py-3">Rank</th>
                  <th className="px-4 py-3">Player</th>
                  <th className="px-4 py-3 text-right">Completed</th>
                  <th className="px-4 py-3 text-right">Score</th>
                  <th className="px-4 py-3 text-right">Accuracy</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1D2328]">
                {data.entries.map((entry) => (
                  <tr key={entry.rank} className="hover:bg-[#161B20]/60">
                    <td className="px-4 py-3 font-mono font-semibold text-[#C8FF3E]">#{entry.rank}</td>
                    <td className="px-4 py-3 font-medium text-[#F2F5F7]">{entry.display_name}</td>
                    <td className="px-4 py-3 text-right font-mono tabular-nums text-[#98A3AD]">{entry.games_completed}</td>
                    <td className="px-4 py-3 text-right font-mono font-semibold tabular-nums text-[#F2F5F7]">{entry.total_score}</td>
                    <td className="px-4 py-3 text-right">
                      <Badge tone={entry.accuracy_pct >= 80 ? "emerald" : "neutral"}>{entry.accuracy_pct}%</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        )}
      </main>
    </div>
  );
}
