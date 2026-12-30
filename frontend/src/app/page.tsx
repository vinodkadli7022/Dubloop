"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  CheckCircle2,
  Clock,
  Compass,
  FlaskConical,
  Link2,
  Play,
  Shuffle,
  Sparkles,
  ToggleLeft,
  XCircle,
} from "lucide-react";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { CategoryArt } from "@/components/ui/CategoryArt";
import { ColdStartNotice } from "@/components/ui/ColdStartNotice";
import { Button, Skeleton } from "@/components/ui/primitives";
import { CATEGORY_META, GAME_FORMAT_THEMES, getFormatTheme } from "@/config/env";
import { gamesService } from "@/services/games";
import { getDisplayTitle } from "@/utils/artwork";
import { cn, formatDuration } from "@/utils/cn";

const PREVIEW_OPTIONS = ["Ultraviolet", "Infrared", "Gamma rays", "Acoustic waves"];
const FORMAT_ICONS = {
  multiple_choice: Sparkles,
  true_false: ToggleLeft,
  word_scramble: Shuffle,
  matching: Link2,
};

export default function LandingPage() {
  const [picked, setPicked] = useState<number | null>(null);
  const correctIdx = 1;

  const feedQ = useQuery({
    queryKey: ["landing-games"],
    queryFn: () => gamesService.getFeed({ limit: 6 }),
  });

  const games = feedQ.data || [];

  return (
    <div className="min-h-screen flex flex-col bg-[#0B0D12] pb-24 md:pb-0">
      <PlayNavbar />

      <main className="flex-1">
        {/* Hero — entertainment-first layered artwork composition */}
        <section className="mx-auto max-w-7xl px-4 sm:px-6 pt-10 pb-14 lg:pt-16 lg:pb-20">
          <div className="grid gap-10 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-6 space-y-6">
              <h1 className="font-display text-4xl sm:text-6xl font-bold tracking-tight leading-[1.04] text-[#F8FAFC]">
                Curiosity meets <span className="text-[#C8FF3D]">play.</span>
              </h1>
              <p className="max-w-lg text-lg text-[#AAB2C5] leading-relaxed">
                Discover quick games inspired by the world around you.
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <Link href="/play">
                  <Button size="lg" className="min-h-[48px] px-7">
                    <Play className="h-4 w-4 fill-current" />
                    Start Playing
                  </Button>
                </Link>
                <Link href="/engine">
                  <Button size="lg" variant="secondary" className="min-h-[48px]">
                    <FlaskConical className="h-4 w-4 text-[#8975FF]" />
                    Explore the AI Engine
                  </Button>
                </Link>
              </div>
            </div>

            {/* Layered artwork showcase + interactive sample */}
            <div className="lg:col-span-6 relative">
              <div className="grid grid-cols-2 gap-3 mb-3">
                <Link href="/discover?category=space" className="group block overflow-hidden rounded-2xl border border-[#2A3040]">
                  <CategoryArt category="space" title="Webb Telescope" priority className="aspect-[16/9] rounded-none" imgClassName="group-hover:scale-105" />
                </Link>
                <Link href="/discover?category=sports" className="group block overflow-hidden rounded-2xl border border-[#2A3040]">
                  <CategoryArt category="sports" title="Cricket DLS" priority className="aspect-[16/9] rounded-none" imgClassName="group-hover:scale-105" />
                </Link>
              </div>

              {/* Polished playable sample */}
              <div className="rounded-2xl border border-[#2A3040] bg-[#151923] p-5 sm:p-6 space-y-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#C8FF3D]">
                    <Sparkles className="h-3.5 w-3.5" />
                    Try a Quick Question
                  </span>
                  <span className="text-xs text-[#AAB2C5]">Beyond the Stars · 45s</span>
                </div>
                <h2 className="font-display text-lg sm:text-xl font-bold text-[#F8FAFC] leading-snug">
                  Which part of the electromagnetic spectrum does Webb primarily observe?
                </h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5" role="group" aria-label="Sample trivia options">
                  {PREVIEW_OPTIONS.map((opt, idx) => {
                    const isPicked = picked === idx;
                    const isCorrect = idx === correctIdx;
                    return (
                      <button
                        key={opt}
                        type="button"
                        onClick={() => setPicked(idx)}
                        aria-pressed={isPicked}
                        className={cn(
                          "flex min-h-[46px] items-center justify-between rounded-xl border px-3.5 py-2.5 text-left text-sm font-medium transition-all duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3D]",
                          picked === null &&
                            "border-[#2A3040] bg-[#1C202B] text-[#F8FAFC] hover:border-[#C8FF3D]/60",
                          picked !== null &&
                            isCorrect &&
                            "border-[#2DE2B6]/60 bg-[#2DE2B6]/12 text-[#E6FFF8] animate-dl-pop",
                          picked !== null &&
                            isPicked &&
                            !isCorrect &&
                            "border-[#FF647C]/60 bg-[#FF647C]/12 text-[#FFE3E8] animate-dl-shake",
                          picked !== null &&
                            !isCorrect &&
                            !isPicked &&
                            "border-[#2A3040]/50 bg-[#0B0D12]/60 text-[#7C879E]",
                        )}
                      >
                        <span>{opt}</span>
                        {picked !== null && isCorrect && (
                          <CheckCircle2 className="h-4 w-4 shrink-0 text-[#2DE2B6]" aria-label="Correct" />
                        )}
                        {picked !== null && isPicked && !isCorrect && (
                          <XCircle className="h-4 w-4 shrink-0 text-[#FF647C]" aria-label="Incorrect" />
                        )}
                      </button>
                    );
                  })}
                </div>
                <div aria-live="polite" className="min-h-[20px]">
                  {picked !== null ? (
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#AAB2C5]">
                      <span className={picked === correctIdx ? "text-[#2DE2B6]" : "text-[#FF8A9D]"}>
                        {picked === correctIdx
                          ? "Nice! Infrared light lets Webb peer through cosmic dust."
                          : "Not quite — infrared wavelengths see through cosmic dust."}
                      </span>
                      <button
                        type="button"
                        onClick={() => setPicked(null)}
                        className="font-semibold text-[#C8FF3D] hover:underline"
                      >
                        Reset
                      </button>
                    </div>
                  ) : (
                    <p className="text-xs text-[#7C879E]">Tap an answer to try it — no sign-in needed.</p>
                  )}
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* 1. Trending & Recommended Games (content before tech!) */}
        <section className="mx-auto max-w-7xl px-4 sm:px-6 pb-16 space-y-6">
          <div className="flex items-end justify-between gap-4">
            <div>
              <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-tight text-[#F8FAFC]">
                Trending games
              </h2>
              <p className="text-sm text-[#AAB2C5]">Jump straight into a quick session.</p>
            </div>
            <Link
              href="/play"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#C8FF3D] hover:underline shrink-0"
            >
              See all
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <ColdStartNotice active={feedQ.isLoading} />

          {feedQ.isLoading && (
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-64 rounded-2xl" />
              ))}
            </div>
          )}

          {!feedQ.isLoading && games.length > 0 && (
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {games.slice(0, 6).map((g) => {
                const theme = getFormatTheme(g.game_type);
                const title = getDisplayTitle(g.title);
                return (
                  <Link
                    key={g.id}
                    href={`/play/${g.id}${g.impression_id ? `?imp=${encodeURIComponent(g.impression_id)}` : ""}`}
                    className="group flex flex-col overflow-hidden rounded-2xl border border-[#2A3040] bg-[#151923] transition-all duration-200 hover:-translate-y-0.5 hover:border-[#374056]"
                  >
                    <div className="relative overflow-hidden">
                      <CategoryArt
                        category={g.category}
                        title={g.title}
                        className="aspect-[16/9] rounded-none"
                        imgClassName="group-hover:scale-105"
                      />
                      <span
                        className="absolute top-3 left-3 rounded-lg border px-2.5 py-0.5 text-[11px] font-semibold backdrop-blur-sm"
                        style={{
                          backgroundColor: "rgba(11, 13, 18, 0.78)",
                          borderColor: theme.border,
                          color: theme.accent,
                        }}
                      >
                        {theme.shortLabel}
                      </span>
                      <span className="absolute bottom-3 right-3 inline-flex items-center gap-1 rounded-lg bg-[#0B0D12]/80 px-2 py-0.5 text-[11px] font-medium text-[#F8FAFC] backdrop-blur-sm">
                        <Clock className="h-3 w-3 text-[#AAB2C5]" />
                        {formatDuration(g.estimated_duration_seconds)}
                      </span>
                    </div>
                    <div className="flex flex-1 flex-col justify-between gap-2 p-4">
                      <div className="space-y-1">
                        <h3 className="font-display text-lg font-bold text-[#F8FAFC] line-clamp-1 group-hover:text-[#C8FF3D] transition-colors">
                          {title}
                        </h3>
                        <p className="text-xs text-[#AAB2C5] line-clamp-1">{g.description}</p>
                      </div>
                      <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#C8FF3D] pt-1">
                        <Play className="h-3 w-3 fill-current" />
                        Play Now
                      </span>
                    </div>
                  </Link>
                );
              })}
            </div>
          )}

          {!feedQ.isLoading && games.length === 0 && (
            <div className="rounded-2xl border border-[#2A3040] bg-[#151923] p-8 text-center space-y-3">
              <p className="text-sm text-[#AAB2C5]">
                Games are getting ready. Open the feed to retry or explore the catalogue.
              </p>
              <Link href="/play">
                <Button size="sm">Open Game Feed</Button>
              </Link>
            </div>
          )}
        </section>

        {/* 2. Game Categories */}
        <section className="border-t border-[#2A3040]/50 bg-[#151923]/40 py-14">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 space-y-6">
            <div className="flex items-end justify-between gap-4">
              <div>
                <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">
                  Browse by topic
                </h2>
                <p className="text-sm text-[#AAB2C5]">Pick a world and start playing.</p>
              </div>
              <Link
                href="/discover"
                className="inline-flex items-center gap-1.5 text-sm font-medium text-[#AAB2C5] hover:text-[#F8FAFC]"
              >
                <Compass className="h-4 w-4" />
                Discover all
              </Link>
            </div>
            <div className="grid gap-4 grid-cols-2 lg:grid-cols-4">
              {["space", "technology", "history", "sports", "science", "nature", "geography", "language"].map((cat) => {
                const meta = CATEGORY_META[cat]!;
                return (
                  <Link
                    key={cat}
                    href={`/discover?category=${cat}`}
                    className="group relative overflow-hidden rounded-2xl border border-[#2A3040] bg-[#151923]"
                  >
                    <CategoryArt
                      category={cat}
                      title={meta.label}
                      className="aspect-[16/10] rounded-none"
                      imgClassName="group-hover:scale-105"
                    />
                    <div className="absolute inset-x-0 bottom-0 p-3.5 sm:p-4">
                      <h3 className="font-display text-base sm:text-lg font-bold text-[#F8FAFC] group-hover:text-[#C8FF3D] transition-colors">
                        {meta.label}
                      </h3>
                      <p className="text-xs text-[#AAB2C5] line-clamp-1">{meta.tagline}</p>
                    </div>
                  </Link>
                );
              })}
            </div>
          </div>
        </section>

        {/* 3. Four Game Format Identities */}
        <section className="mx-auto max-w-7xl px-4 sm:px-6 py-16 space-y-6">
          <div>
            <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">
              Four ways to play
            </h2>
            <p className="text-sm text-[#AAB2C5]">Every format has its own rhythm and feel.</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {Object.values(GAME_FORMAT_THEMES).map((fmt) => {
              const Icon = FORMAT_ICONS[fmt.id as keyof typeof FORMAT_ICONS] ?? Sparkles;
              return (
                <Link
                  key={fmt.id}
                  href={`/discover?type=${fmt.id}`}
                  className="group flex flex-col justify-between gap-4 rounded-2xl border border-[#2A3040] bg-[#151923] p-5 transition-all duration-200 hover:-translate-y-0.5 hover:border-[#374056]"
                >
                  <div className="space-y-3">
                    <div
                      className="flex h-11 w-11 items-center justify-center rounded-xl border"
                      style={{
                        backgroundColor: fmt.accentSoft,
                        borderColor: fmt.border,
                        color: fmt.accent,
                      }}
                    >
                      <Icon className="h-5 w-5" />
                    </div>
                    <h3 className="font-display text-lg font-bold text-[#F8FAFC]">{fmt.label}</h3>
                    <p className="text-sm text-[#AAB2C5] leading-relaxed">{fmt.tagline}</p>
                  </div>
                  <span
                    className="inline-flex items-center gap-1.5 text-xs font-semibold"
                    style={{ color: fmt.accent }}
                  >
                    {fmt.ctaLabel}
                    <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
                  </span>
                </Link>
              );
            })}
          </div>
        </section>

        {/* 4. Concise AI Engine teaser (technical depth lives in /engine) */}
        <section className="mx-auto max-w-7xl px-4 sm:px-6 pb-16">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 rounded-2xl border border-[#2A3040] bg-[#151923] p-6 sm:p-8">
            <div className="space-y-2 max-w-xl">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#8975FF]">
                Behind the games
              </p>
              <h2 className="font-display text-2xl font-bold text-[#F8FAFC]">
                Powered by an inspectable AI engine
              </h2>
              <p className="text-sm text-[#AAB2C5] leading-relaxed">
                Want to see how topics turn into verified games, why flawed drafts get blocked, or
                how feedback shapes future picks? Explore the live read-only engine.
              </p>
            </div>
            <Link href="/engine" className="shrink-0">
              <Button variant="secondary" size="lg" className="min-h-[48px]">
                <FlaskConical className="h-4 w-4 text-[#8975FF]" />
                Explore the AI Engine
              </Button>
            </Link>
          </div>
        </section>
      </main>

      <footer className="border-t border-[#2A3040]/70 py-8">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#7C879E]">
          <p>DubLoop — Independent engineering prototype.</p>
          <div className="flex flex-wrap items-center gap-5">
            <Link href="/play" className="hover:text-[#F8FAFC]">Play</Link>
            <Link href="/discover" className="hover:text-[#F8FAFC]">Discover</Link>
            <Link href="/engine" className="hover:text-[#F8FAFC]">AI Engine</Link>
            <Link href="/studio" className="hover:text-[#F8FAFC]">Operator Studio</Link>
            <a
              href="https://github.com/vinodkadli7022/Dubloop"
              target="_blank"
              rel="noreferrer"
              className="hover:text-[#F8FAFC]"
            >
              GitHub
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
