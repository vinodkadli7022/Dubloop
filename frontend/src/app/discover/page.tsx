"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { GameCard } from "@/components/games/GameCard";
import { Button, EmptyState, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { gamesService } from "@/services/games";

export default function DiscoverPage() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");
  const [difficulty, setDifficulty] = useState("all");
  const [gameType, setGameType] = useState("all");
  const [sort, setSort] = useState("newest");
  const [page, setPage] = useState(1);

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

  const selectCls =
    "rounded-lg border border-[#2C353D] bg-[#121619] px-3 py-2 text-sm text-[#F2F5F7] focus:border-[#C8FF3E] focus:outline-none";

  return (
    <div className="min-h-screen bg-[#0B0D0E] pb-24 md:pb-12">
      <PlayNavbar />
      <main className="mx-auto max-w-6xl px-4 sm:px-6 py-8 space-y-6">
        <header className="space-y-1.5">
          <h1 className="font-display text-3xl font-bold tracking-tight">Discover Games</h1>
          <p className="text-sm text-[#98A3AD]">
            Browse verified, published experiences across all categories and formats.
          </p>
        </header>

        <div className="grid gap-3 md:grid-cols-5">
          <div className="relative md:col-span-2">
            <Search className="h-4 w-4 text-[#66717B] absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search titles or topics..."
              className="w-full rounded-lg border border-[#2C353D] bg-[#121619] pl-9 pr-3 py-2 text-sm text-[#F2F5F7] placeholder:text-[#5E6872] focus:border-[#C8FF3E] focus:outline-none"
            />
          </div>
          <select value={category} onChange={(e) => { setCategory(e.target.value); setPage(1); }} className={selectCls} aria-label="Category filter">
            <option value="all">All categories</option>
            {["science", "technology", "space", "nature", "history", "sports", "geography", "language"].map((c) => (
              <option key={c} value={c}>{c.charAt(0).toUpperCase() + c.slice(1)}</option>
            ))}
          </select>
          <select value={gameType} onChange={(e) => { setGameType(e.target.value); setPage(1); }} className={selectCls} aria-label="Game type filter">
            <option value="all">All formats</option>
            <option value="multiple_choice">Trivia</option>
            <option value="true_false">True / False</option>
            <option value="word_scramble">Word Sprint</option>
            <option value="matching">Concept Match</option>
          </select>
          <div className="flex gap-2">
            <select value={difficulty} onChange={(e) => { setDifficulty(e.target.value); setPage(1); }} className={`${selectCls} flex-1`} aria-label="Difficulty filter">
              <option value="all">Any level</option>
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
            <select value={sort} onChange={(e) => setSort(e.target.value)} className={`${selectCls} flex-1`} aria-label="Sort order">
              <option value="newest">Newest</option>
              <option value="quality">Highest Quality</option>
              <option value="duration">Shortest</option>
            </select>
          </div>
        </div>

        {isLoading && (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3, 4, 5, 6].map((i) => <Skeleton key={i} className="h-80 rounded-2xl" />)}
          </div>
        )}

        {isError && (
          <ErrorBanner message={(error as Error).message} onRetry={() => void refetch()} />
        )}

        {!isLoading && !isError && data && data.items.length === 0 && (
          <EmptyState title="No games found" description="Try widening your filters or clearing the search query." />
        )}

        {!isLoading && !isError && data && data.items.length > 0 && (
          <>
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {data.items.map((g) => (
                <GameCard key={g.id} game={g} compact />
              ))}
            </div>
            <div className="flex items-center justify-center gap-4 pt-4">
              <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                Previous
              </Button>
              <span className="font-mono text-xs text-[#98A3AD]">
                Page {data.meta.page} / {data.meta.total_pages} ({data.meta.total} games)
              </span>
              <Button size="sm" variant="secondary" disabled={page >= data.meta.total_pages} onClick={() => setPage((p) => p + 1)}>
                Next
              </Button>
            </div>
          </>
        )}
      </main>
    </div>
  );
}
