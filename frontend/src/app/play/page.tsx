"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronUp, RefreshCw } from "lucide-react";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { GameCard } from "@/components/games/GameCard";
import { Button, EmptyState, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { gamesService } from "@/services/games";
import { cn } from "@/utils/cn";

const CATEGORIES = ["all", "science", "technology", "space", "nature", "history", "sports", "geography", "language"];

export default function PlayFeedPage() {
  const [category, setCategory] = useState("all");
  const [activeIndex, setActiveIndex] = useState(0);

  const { data: games, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["feed", category],
    queryFn: () =>
      gamesService.getFeed({
        category: category === "all" ? undefined : category,
        limit: 20,
      }),
  });

  const list = games || [];

  const go = (delta: number) => {
    setActiveIndex((prev) => Math.max(0, Math.min(list.length - 1, prev + delta)));
  };

  useEffect(() => {
    setActiveIndex(0);
  }, [category]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "ArrowDown" || e.key.toLowerCase() === "j") go(1);
      if (e.key === "ArrowUp" || e.key.toLowerCase() === "k") go(-1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <div className="min-h-screen bg-[#0B0D0E] pb-24 md:pb-12">
      <PlayNavbar />

      <main className="mx-auto max-w-4xl px-4 sm:px-6 py-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-display text-2xl font-bold tracking-tight">Game Feed</h1>
            <p className="text-xs text-[#98A3AD]">
              Ranked by interest, smoothed engagement, quality, trend relevance & freshness. Use ↑/↓ or J/K.
            </p>
          </div>
          <Button size="sm" variant="secondary" onClick={() => void refetch()}>
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </Button>
        </div>

        {/* Category rail */}
        <div className="flex gap-2 overflow-x-auto pb-1">
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              onClick={() => setCategory(cat)}
              className={cn(
                "shrink-0 rounded-full border px-3.5 py-1.5 text-xs font-medium capitalize transition-colors",
                category === cat
                  ? "border-[#C8FF3E] bg-[#C8FF3E] text-[#0B0D0E]"
                  : "border-[#2C353D] bg-[#121619] text-[#98A3AD] hover:text-[#F2F5F7]",
              )}
            >
              {cat}
            </button>
          ))}
        </div>

        {isLoading && (
          <div className="max-w-xl mx-auto space-y-4">
            <Skeleton className="h-96 w-full rounded-2xl" />
          </div>
        )}

        {isError && (
          <ErrorBanner
            message={(error as Error)?.message || "Could not load feed from API."}
            onRetry={() => void refetch()}
          />
        )}

        {!isLoading && !isError && list.length === 0 && (
          <EmptyState
            title="No published games match"
            description="Try selecting another category or generate and publish new verified games inside DubLoop Studio."
          />
        )}

        {!isLoading && !isError && list.length > 0 && (
          <div className="space-y-6">
            {/* Highlighted active card with explicit controls for mobile & desktop */}
            <div className="relative flex flex-col items-center gap-4">
              {list[activeIndex] && (
                <GameCard
                  key={`${list[activeIndex].id}-${list[activeIndex].impression_id}`}
                  game={list[activeIndex]}
                  onSkip={() => go(1)}
                />
              )}

              <div className="flex items-center gap-4">
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={activeIndex === 0}
                  onClick={() => go(-1)}
                >
                  <ChevronUp className="h-4 w-4" />
                  Previous
                </Button>
                <span className="font-mono text-xs text-[#98A3AD] tabular-nums">
                  {activeIndex + 1} / {list.length}
                </span>
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={activeIndex >= list.length - 1}
                  onClick={() => go(1)}
                >
                  Next
                  <ChevronDown className="h-4 w-4" />
                </Button>
              </div>
            </div>

            {/* Upcoming cards queue */}
            {list.length > 1 && (
              <section className="pt-6 border-t border-[#1D2328] space-y-4">
                <h2 className="font-mono text-xs uppercase tracking-[0.16em] text-[#66717B]">
                  Up Next in Feed
                </h2>
                <div className="grid gap-4 sm:grid-cols-2">
                  {list.slice(0, 8).map((g, idx) => (
                    <div
                      key={g.id}
                      onClick={() => setActiveIndex(idx)}
                      className={cn(
                        "cursor-pointer rounded-xl border p-3 transition-colors",
                        idx === activeIndex
                          ? "border-[#C8FF3E]/50 bg-[#C8FF3E]/5"
                          : "border-[#242B31] bg-[#121619] hover:border-[#323C45]",
                      )}
                    >
                      <div className="flex items-center justify-between gap-2 text-xs font-mono text-[#66717B]">
                        <span className="uppercase">{g.category}</span>
                        <span>{g.difficulty}</span>
                      </div>
                      <p className="mt-1 font-display text-sm font-semibold text-[#F2F5F7] truncate">
                        {g.title}
                      </p>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
