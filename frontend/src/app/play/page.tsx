"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronUp, RefreshCw } from "lucide-react";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { GameCard } from "@/components/games/GameCard";
import { ColdStartNotice } from "@/components/ui/ColdStartNotice";
import { Button, EmptyState, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { gamesService } from "@/services/games";
import { cn } from "@/utils/cn";

const CATEGORIES = ["all", "science", "technology", "space", "nature", "history", "sports", "geography", "language"];

export default function PlayFeedPage() {
  const [category, setCategory] = useState("all");
  const [activeIndex, setActiveIndex] = useState(0);
  const touchStartRef = useRef<{ x: number; y: number } | null>(null);

  const { data: games, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["feed", category],
    queryFn: () =>
      gamesService.getFeed({
        category: category === "all" ? undefined : category,
        limit: 20,
      }),
  });

  const list = games || [];

  const go = useCallback(
    (delta: number) => {
      setActiveIndex((prev) => Math.max(0, Math.min(list.length - 1, prev + delta)));
    },
    [list.length],
  );

  useEffect(() => {
    setActiveIndex(0);
  }, [category]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
      if (e.key === "ArrowDown" || e.key.toLowerCase() === "j") go(1);
      if (e.key === "ArrowUp" || e.key.toLowerCase() === "k") go(-1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [go]);

  // Deliberate horizontal swipe only so normal vertical page scrolling never conflicts.
  const handleTouchStart = (e: React.TouchEvent) => {
    const t = e.touches[0];
    if (t) touchStartRef.current = { x: t.clientX, y: t.clientY };
  };

  const handleTouchEnd = (e: React.TouchEvent) => {
    const start = touchStartRef.current;
    const t = e.changedTouches[0];
    touchStartRef.current = null;
    if (!start || !t) return;
    const dx = t.clientX - start.x;
    const dy = t.clientY - start.y;
    if (Math.abs(dx) > 64 && Math.abs(dx) > Math.abs(dy) * 1.5) {
      go(dx < 0 ? 1 : -1);
    }
  };

  return (
    <div className="min-h-screen bg-[#0B0D0E] pb-24 md:pb-12">
      <PlayNavbar />

      <main className="mx-auto max-w-4xl px-4 sm:px-6 py-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">Game Feed</h1>
            <p className="text-sm text-[#A8B3BD]">
              Quick games based on topics you care about. Swipe horizontally or use ↑/↓ keys.
            </p>
          </div>
          <Button size="sm" variant="secondary" className="min-h-[40px]" onClick={() => void refetch()}>
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </Button>
        </div>

        {/* Category rail */}
        <div className="flex gap-2 overflow-x-auto pb-1" role="group" aria-label="Filter feed by category">
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              type="button"
              aria-pressed={category === cat}
              onClick={() => setCategory(cat)}
              className={cn(
                "shrink-0 min-h-[38px] rounded-full border px-4 py-1.5 text-xs font-medium capitalize transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3E]",
                category === cat
                  ? "border-[#C8FF3E] bg-[#C8FF3E] text-[#0B0D0E]"
                  : "border-[#2C353D] bg-[#121619] text-[#A8B3BD] hover:text-[#F2F5F7]",
              )}
            >
              {cat}
            </button>
          ))}
        </div>

        <ColdStartNotice active={isLoading} />

        {isLoading && (
          <div className="max-w-xl mx-auto space-y-4">
            <Skeleton className="h-[420px] w-full rounded-2xl" />
          </div>
        )}

        {isError && (
          <ErrorBanner
            message={(error as Error)?.message || "Could not load your games right now."}
            onRetry={() => void refetch()}
          />
        )}

        {!isLoading && !isError && list.length === 0 && (
          <EmptyState
            title="No games in this category yet"
            description="Try switching back to All categories or explore Discover for more games."
            action={
              category !== "all" ? (
                <Button size="sm" variant="secondary" onClick={() => setCategory("all")}>
                  Show all categories
                </Button>
              ) : undefined
            }
          />
        )}

        {!isLoading && !isError && list.length > 0 && (
          <div className="space-y-6">
            <div
              className="relative flex flex-col items-center gap-4"
              onTouchStart={handleTouchStart}
              onTouchEnd={handleTouchEnd}
            >
              {list[activeIndex] && (
                <GameCard
                  key={`${list[activeIndex].id}-${list[activeIndex].impression_id}`}
                  game={list[activeIndex]}
                  categoryFilter={category}
                  onSkip={() => go(1)}
                />
              )}

              <div className="flex items-center gap-4">
                <Button
                  size="sm"
                  variant="secondary"
                  className="min-h-[44px] sm:min-h-[36px]"
                  disabled={activeIndex === 0}
                  onClick={() => go(-1)}
                >
                  <ChevronUp className="h-4 w-4" />
                  Previous
                </Button>
                <span className="font-mono text-xs text-[#A8B3BD] tabular-nums">
                  {activeIndex + 1} / {list.length}
                </span>
                <Button
                  size="sm"
                  variant="secondary"
                  className="min-h-[44px] sm:min-h-[36px]"
                  disabled={activeIndex >= list.length - 1}
                  onClick={() => go(1)}
                >
                  Next
                  <ChevronDown className="h-4 w-4" />
                </Button>
              </div>
            </div>

            {list.length > 1 && (
              <section className="pt-6 border-t border-[#1D2328] space-y-4">
                <h2 className="font-mono text-xs uppercase tracking-[0.16em] text-[#8A96A1]">
                  Up Next
                </h2>
                <div className="grid gap-3 sm:grid-cols-2">
                  {list.slice(0, 8).map((g, idx) => (
                    <button
                      type="button"
                      key={g.id}
                      onClick={() => setActiveIndex(idx)}
                      className={cn(
                        "w-full text-left rounded-xl border p-3.5 transition-colors min-h-[64px]",
                        idx === activeIndex
                          ? "border-[#C8FF3E]/50 bg-[#C8FF3E]/8"
                          : "border-[#242B31] bg-[#121619] hover:border-[#323C45]",
                      )}
                    >
                      <div className="flex items-center justify-between gap-2 text-[11px] font-mono text-[#8A96A1]">
                        <span className="uppercase">{g.category}</span>
                        <span>{g.difficulty}</span>
                      </div>
                      <p className="mt-1 font-display text-sm font-semibold text-[#F2F5F7] truncate">
                        {g.title}
                      </p>
                    </button>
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
