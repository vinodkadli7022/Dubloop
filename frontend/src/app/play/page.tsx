"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, Clock, Play, RefreshCw } from "lucide-react";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { GameCard } from "@/components/games/GameCard";
import { CategoryArt } from "@/components/ui/CategoryArt";
import { ColdStartNotice } from "@/components/ui/ColdStartNotice";
import { Button, EmptyState, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { GAME_FORMAT_THEMES, getFormatTheme } from "@/config/env";
import { gamesService } from "@/services/games";
import { getDisplayTitle } from "@/utils/artwork";
import { cn, formatDuration } from "@/utils/cn";

const CATEGORIES = ["all", "science", "technology", "space", "nature", "history", "sports", "geography", "language", "culture"];

export default function PlayFeedPage() {
  const [category, setCategory] = useState("all");
  const [featuredIndex, setFeaturedIndex] = useState(0);
  const touchStartRef = useRef<{ x: number; y: number } | null>(null);

  const { data: games, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["feed", category],
    queryFn: () =>
      gamesService.getFeed({
        category: category === "all" ? undefined : category,
        limit: 24,
      }),
  });

  const list = games || [];
  const featured = list[featuredIndex] ?? list[0] ?? null;

  const go = useCallback(
    (delta: number) => {
      if (list.length === 0) return;
      setFeaturedIndex((prev) => (prev + delta + list.length) % list.length);
    },
    [list.length],
  );

  useEffect(() => {
    setFeaturedIndex(0);
  }, [category]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) return;
      if (e.key === "ArrowRight" || e.key.toLowerCase() === "j") go(1);
      if (e.key === "ArrowLeft" || e.key.toLowerCase() === "k") go(-1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [go]);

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
    <div className="min-h-screen bg-[#0B0D12] pb-24 md:pb-14">
      <PlayNavbar />

      <main className="mx-auto max-w-7xl px-4 sm:px-6 py-6 space-y-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight text-[#F8FAFC]">
              Play
            </h1>
            <p className="text-sm text-[#AAB2C5]">Quick games based on topics you care about.</p>
          </div>
          <Button size="sm" variant="secondary" onClick={() => void refetch()}>
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </Button>
        </div>

        {/* Category rail */}
        <div
          className="no-scrollbar flex gap-2 overflow-x-auto pb-1"
          role="group"
          aria-label="Filter feed by category"
        >
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              type="button"
              aria-pressed={category === cat}
              onClick={() => setCategory(cat)}
              className={cn(
                "shrink-0 min-h-[40px] rounded-full border px-4 py-1.5 text-xs font-semibold capitalize transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3D]",
                category === cat
                  ? "border-[#C8FF3D] bg-[#C8FF3D] text-[#0B0D12]"
                  : "border-[#2A3040] bg-[#151923] text-[#AAB2C5] hover:border-[#374056] hover:text-[#F8FAFC]",
              )}
            >
              {cat}
            </button>
          ))}
        </div>

        <ColdStartNotice active={isLoading} />

        {isLoading && (
          <div className="space-y-6">
            <Skeleton className="h-72 sm:h-80 w-full rounded-2xl" />
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-72 rounded-2xl" />
              ))}
            </div>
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
            description="Try another topic or explore Discover for the full catalogue."
            action={
              category !== "all" ? (
                <Button size="sm" variant="secondary" onClick={() => setCategory("all")}>
                  Show all categories
                </Button>
              ) : undefined
            }
          />
        )}

        {!isLoading && !isError && featured && (
          <>
            {/* Featured Hero Spotlight */}
            <section
              onTouchStart={handleTouchStart}
              onTouchEnd={handleTouchEnd}
              className="relative overflow-hidden rounded-3xl border border-[#2A3040] bg-[#151923]"
            >
              <div className="grid lg:grid-cols-12">
                <div className="relative lg:col-span-7">
                  <CategoryArt
                    category={featured.category}
                    title={featured.title}
                    priority
                    className="aspect-[16/9] lg:aspect-auto lg:h-full lg:min-h-[320px] rounded-none"
                  />
                  <span
                    className="absolute top-4 left-4 rounded-lg border px-3 py-1 text-xs font-semibold backdrop-blur-sm"
                    style={{
                      backgroundColor: "rgba(11, 13, 18, 0.78)",
                      borderColor: getFormatTheme(featured.game_type).border,
                      color: getFormatTheme(featured.game_type).accent,
                    }}
                  >
                    Featured · {getFormatTheme(featured.game_type).label}
                  </span>
                </div>

                <div className="flex flex-col justify-between gap-5 p-6 sm:p-8 lg:col-span-5">
                  <div className="space-y-3">
                    <div className="flex items-center gap-2 text-xs font-medium capitalize text-[#AAB2C5]">
                      <span>{featured.category}</span>
                      <span>·</span>
                      <span>{featured.difficulty}</span>
                      <span>·</span>
                      <span className="inline-flex items-center gap-1">
                        <Clock className="h-3.5 w-3.5" />
                        {formatDuration(featured.estimated_duration_seconds)}
                      </span>
                    </div>
                    <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-tight text-[#F8FAFC] leading-tight">
                      {getDisplayTitle(featured.title)}
                    </h2>
                    <p className="text-sm sm:text-base text-[#AAB2C5] leading-relaxed">
                      {featured.description}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                    <Link
                      href={`/play/${featured.id}?${new URLSearchParams({
                        ...(featured.impression_id ? { imp: featured.impression_id } : {}),
                        ...(category !== "all" ? { cat: category } : {}),
                      }).toString()}`}
                    >
                      <Button size="lg" className="min-h-[48px] px-7">
                        <Play className="h-4 w-4 fill-current" />
                        Play Now
                      </Button>
                    </Link>

                    {list.length > 1 && (
                      <div className="flex items-center gap-2">
                        <Button
                          size="icon"
                          variant="secondary"
                          aria-label="Previous featured game"
                          onClick={() => go(-1)}
                        >
                          <ChevronLeft className="h-4 w-4" />
                        </Button>
                        <span className="text-xs font-medium text-[#AAB2C5] tabular-nums min-w-[38px] text-center">
                          {featuredIndex + 1} / {list.length}
                        </span>
                        <Button
                          size="icon"
                          variant="secondary"
                          aria-label="Next featured game"
                          onClick={() => go(1)}
                        >
                          <ChevronRight className="h-4 w-4" />
                        </Button>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </section>

            {/* Full Catalogue Grid */}
            <section className="space-y-4">
              <div className="flex items-end justify-between gap-4">
                <h2 className="font-display text-xl sm:text-2xl font-bold text-[#F8FAFC]">
                  Picked for you
                </h2>
                <Link href="/discover" className="text-xs font-semibold text-[#C8FF3D] hover:underline">
                  Filter catalogue
                </Link>
              </div>
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 items-stretch">
                {list.map((g) => (
                  <GameCard
                    key={`${g.id}-${g.impression_id}`}
                    game={g}
                    categoryFilter={category}
                    compact
                  />
                ))}
              </div>
            </section>

            {/* Format Collections Strip */}
            <section className="pt-4 border-t border-[#2A3040]/60 space-y-4">
              <h2 className="font-display text-xl font-bold text-[#F8FAFC]">
                Explore by format
              </h2>
              <div className="grid gap-3 grid-cols-2 lg:grid-cols-4">
                {Object.values(GAME_FORMAT_THEMES).map((fmt) => (
                  <Link
                    key={fmt.id}
                    href={`/discover?type=${fmt.id}`}
                    className="rounded-xl border border-[#2A3040] bg-[#151923] p-4 transition-colors hover:border-[#374056]"
                  >
                    <p className="font-display font-bold text-base" style={{ color: fmt.accent }}>
                      {fmt.label}
                    </p>
                    <p className="mt-1 text-xs text-[#AAB2C5]">{fmt.tagline}</p>
                  </Link>
                ))}
              </div>
            </section>
          </>
        )}
      </main>
    </div>
  );
}
