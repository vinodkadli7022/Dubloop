"use client";

import { Suspense, useEffect, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { RotateCcw, Search } from "lucide-react";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { GameCard } from "@/components/games/GameCard";
import { ColdStartNotice } from "@/components/ui/ColdStartNotice";
import { Button, EmptyState, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { gamesService } from "@/services/games";

function DiscoverContent() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const [search, setSearch] = useState(searchParams.get("q") || "");
  const [category, setCategory] = useState(searchParams.get("category") || "all");
  const [difficulty, setDifficulty] = useState(searchParams.get("difficulty") || "all");
  const [gameType, setGameType] = useState(searchParams.get("type") || "all");
  const [sort, setSort] = useState(searchParams.get("sort") || "newest");
  const [page, setPage] = useState(Number(searchParams.get("page") || "1") || 1);

  // Sync filters to URL so navigating back from a game preserves state.
  useEffect(() => {
    const qs = new URLSearchParams();
    if (search.trim()) qs.set("q", search.trim());
    if (category !== "all") qs.set("category", category);
    if (difficulty !== "all") qs.set("difficulty", difficulty);
    if (gameType !== "all") qs.set("type", gameType);
    if (sort !== "newest") qs.set("sort", sort);
    if (page > 1) qs.set("page", String(page));
    const query = qs.toString();
    router.replace(`${pathname}${query ? `?${query}` : ""}`, { scroll: false });
  }, [search, category, difficulty, gameType, sort, page, pathname, router]);

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["discover", search, category, difficulty, gameType, sort, page],
    queryFn: () =>
      gamesService.browse({
        search: search || undefined,
        category,
        difficulty,
        game_type: gameType,
        sort,
        page,
        page_size: 9,
      }),
  });

  const hasFilters =
    Boolean(search.trim()) ||
    category !== "all" ||
    difficulty !== "all" ||
    gameType !== "all" ||
    sort !== "newest";

  const clearAll = () => {
    setSearch("");
    setCategory("all");
    setDifficulty("all");
    setGameType("all");
    setSort("newest");
    setPage(1);
  };

  const selectCls =
    "min-h-[42px] w-full rounded-lg border border-[#2C353D] bg-[#121619] px-3 py-2 text-sm text-[#F2F5F7] whitespace-nowrap focus:border-[#C8FF3E] focus:outline-none";

  return (
    <main className="mx-auto max-w-6xl px-4 sm:px-6 py-8 space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div className="space-y-1.5">
          <h1 className="font-display text-3xl font-bold tracking-tight">Discover Games</h1>
          <p className="text-sm text-[#A8B3BD]">
            Browse verified, published games across all categories and formats.
          </p>
        </div>
        {data && !isLoading && (
          <p className="font-mono text-xs text-[#A8B3BD] tabular-nums">
            {data.meta.total} game{data.meta.total === 1 ? "" : "s"} found
          </p>
        )}
      </header>

      <div className="space-y-3">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-12">
          <div className="relative sm:col-span-2 lg:col-span-4">
            <label htmlFor="discover-search" className="sr-only">
              Search games by title or topic
            </label>
            <Search
              className="pointer-events-none h-4 w-4 text-[#8A96A1] absolute left-3.5 top-1/2 -translate-y-1/2"
              aria-hidden="true"
            />
            <input
              id="discover-search"
              type="search"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search titles or topics..."
              className="min-h-[42px] w-full rounded-lg border border-[#2C353D] bg-[#121619] pl-10 pr-3 py-2 text-sm text-[#F2F5F7] placeholder:text-[#8A96A1] focus:border-[#C8FF3E] focus:outline-none"
            />
          </div>
          <div className="lg:col-span-2">
            <label htmlFor="discover-category" className="sr-only">Category</label>
            <select
              id="discover-category"
              value={category}
              onChange={(e) => { setCategory(e.target.value); setPage(1); }}
              className={selectCls}
            >
              <option value="all">All categories</option>
              {["science", "technology", "space", "nature", "history", "sports", "geography", "language"].map((c) => (
                <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1)}</option>
              ))}
            </select>
          </div>
          <div className="lg:col-span-2">
            <label htmlFor="discover-format" className="sr-only">Game format</label>
            <select
              id="discover-format"
              value={gameType}
              onChange={(e) => { setGameType(e.target.value); setPage(1); }}
              className={selectCls}
            >
              <option value="all">All formats</option>
              <option value="multiple_choice">Trivia</option>
              <option value="true_false">True / False</option>
              <option value="word_scramble">Word Sprint</option>
              <option value="matching">Concept Match</option>
            </select>
          </div>
          <div className="lg:col-span-2">
            <label htmlFor="discover-difficulty" className="sr-only">Difficulty</label>
            <select
              id="discover-difficulty"
              value={difficulty}
              onChange={(e) => { setDifficulty(e.target.value); setPage(1); }}
              className={selectCls}
            >
              <option value="all">Any level</option>
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
          </div>
          <div className="lg:col-span-2">
            <label htmlFor="discover-sort" className="sr-only">Sort order</label>
            <select
              id="discover-sort"
              value={sort}
              onChange={(e) => { setSort(e.target.value); setPage(1); }}
              className={selectCls}
            >
              <option value="newest">Newest</option>
              <option value="quality">Highest Quality</option>
              <option value="duration">Shortest</option>
            </select>
          </div>
        </div>

        {hasFilters && (
          <div className="flex justify-end">
            <button
              type="button"
              onClick={clearAll}
              className="inline-flex items-center gap-1.5 text-xs font-medium text-[#A8B3BD] hover:text-[#C8FF3E]"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Clear all filters
            </button>
          </div>
        )}
      </div>

      <ColdStartNotice active={isLoading} />

      {isLoading && (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3, 4, 5, 6].map((i) => <Skeleton key={i} className="h-[340px] rounded-2xl" />)}
        </div>
      )}

      {isError && (
        <ErrorBanner
          message={(error as Error).message || "Could not load games right now."}
          onRetry={() => void refetch()}
        />
      )}

      {!isLoading && !isError && data && data.items.length === 0 && (
        <EmptyState
          title="No matching games found"
          description="Try broadening your search or clearing one or more filters."
          action={
            hasFilters ? (
              <Button size="sm" variant="secondary" onClick={clearAll}>
                Clear all filters
              </Button>
            ) : undefined
          }
        />
      )}

      {!isLoading && !isError && data && data.items.length > 0 && (
        <>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 items-stretch">
            {data.items.map((g) => (
              <GameCard key={g.id} game={g} categoryFilter={category} compact />
            ))}
          </div>
          {data.meta.total_pages > 1 && (
            <div className="flex items-center justify-center gap-4 pt-4">
              <Button size="sm" variant="secondary" className="min-h-[40px]" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                Previous
              </Button>
              <span className="font-mono text-xs text-[#A8B3BD] tabular-nums">
                Page {data.meta.page} / {data.meta.total_pages}
              </span>
              <Button size="sm" variant="secondary" className="min-h-[40px]" disabled={page >= data.meta.total_pages} onClick={() => setPage((p) => p + 1)}>
                Next
              </Button>
            </div>
          )}
        </>
      )}
    </main>
  );
}

export default function DiscoverPage() {
  return (
    <div className="min-h-screen bg-[#0B0D0E] pb-24 md:pb-12">
      <PlayNavbar />
      <Suspense fallback={<main className="mx-auto max-w-6xl px-4 sm:px-6 py-8"><Skeleton className="h-96 rounded-2xl" /></main>}>
        <DiscoverContent />
      </Suspense>
    </div>
  );
}
