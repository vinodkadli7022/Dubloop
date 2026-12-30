"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  Clock,
  Compass,
  FlaskConical,
  Link2,
  Play,
  Radar,
  RefreshCw,
  ShieldCheck,
  Shuffle,
  Sparkles,
  ToggleLeft,
} from "lucide-react";
import { HeroShowcase } from "@/components/home/HeroShowcase";
import { TopicMarquee } from "@/components/home/TopicMarquee";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { CategoryArt } from "@/components/ui/CategoryArt";
import { ColdStartNotice } from "@/components/ui/ColdStartNotice";
import { Button, Skeleton } from "@/components/ui/primitives";
import { CATEGORY_META, GAME_FORMAT_THEMES, getFormatTheme } from "@/config/env";
import { gamesService } from "@/services/games";
import { getDisplayTitle } from "@/utils/artwork";
import { cn, formatDuration } from "@/utils/cn";

const FORMAT_ICONS = {
  multiple_choice: Sparkles,
  true_false: ToggleLeft,
  word_scramble: Shuffle,
  matching: Link2,
};

const WORLD_ORDER = [
  "space",
  "sports",
  "history",
  "technology",
  "nature",
  "culture",
  "science",
  "geography",
  "language",
] as const;

const LOOP_STEPS = [
  { icon: Radar, label: "Spot trends", desc: "Real-world topics", color: "#38BDF8" },
  { icon: ShieldCheck, label: "Craft & verify", desc: "6-gate checks", color: "#2DE2B6" },
  { icon: Play, label: "You play", desc: "4 quick formats", color: "#C8FF3D" },
  { icon: RefreshCw, label: "Gets smarter", desc: "Feedback loop", color: "#8975FF" },
];

export default function LandingPage() {
  const feedQ = useQuery({
    queryKey: ["landing-games"],
    queryFn: () => gamesService.getFeed({ limit: 5 }),
  });

  const games = feedQ.data || [];
  const leadGame = games[0] ?? null;
  const sideGames = games.slice(1, 5);

  return (
    <div className="min-h-screen flex flex-col bg-[#0B0D12] pb-24 md:pb-0">
      <PlayNavbar />

      <main className="flex-1">
        {/* Unique interactive arcade-deck hero with full-bleed cover mosaic backdrop */}
        <HeroShowcase />

        {/* Live continuous world ribbon right at the fold */}
        <TopicMarquee />

        {/* 1. Asymmetric Bento Trending Games Showcase */}
        <section className="mx-auto max-w-7xl px-4 sm:px-6 pt-14 pb-16 space-y-6">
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
            <div className="grid gap-5 lg:grid-cols-12">
              <Skeleton className="h-[360px] lg:col-span-6 rounded-3xl" />
              <div className="grid gap-5 sm:grid-cols-2 lg:col-span-6">
                {[1, 2, 3, 4].map((i) => (
                  <Skeleton key={i} className="h-[170px] rounded-2xl" />
                ))}
              </div>
            </div>
          )}

          {!feedQ.isLoading && leadGame && (
            <div className="grid gap-5 lg:grid-cols-12">
              {/* Spotlight feature card */}
              {(() => {
                const theme = getFormatTheme(leadGame.game_type);
                const title = getDisplayTitle(leadGame.title);
                const href = `/play/${leadGame.id}${leadGame.impression_id ? `?imp=${encodeURIComponent(leadGame.impression_id)}` : ""}`;
                return (
                  <Link
                    href={href}
                    className="group relative lg:col-span-6 flex min-h-[320px] sm:min-h-[390px] flex-col justify-end overflow-hidden rounded-3xl border border-[#2A3040] bg-[#151923] transition-all duration-200 hover:border-[#374056]"
                  >
                    <div className="absolute inset-0">
                      <CategoryArt
                        category={leadGame.category}
                        title={leadGame.title}
                        className="h-full w-full rounded-none"
                        imgClassName="group-hover:scale-105"
                      />
                    </div>
                    <div
                      aria-hidden="true"
                      className="absolute inset-0 bg-gradient-to-t from-[#0B0D12] via-[#0B0D12]/60 to-transparent"
                    />
                    <div className="absolute top-4 left-4 right-4 flex items-center justify-between gap-2">
                      <span
                        className="rounded-lg border px-2.5 py-1 text-xs font-semibold backdrop-blur-md"
                        style={{
                          backgroundColor: "rgba(11, 13, 18, 0.78)",
                          borderColor: theme.border,
                          color: theme.accent,
                        }}
                      >
                        Featured · {theme.shortLabel}
                      </span>
                      <span className="inline-flex items-center gap-1 rounded-lg bg-[#0B0D12]/80 px-2.5 py-1 text-xs font-medium text-[#F8FAFC] backdrop-blur-md">
                        <Clock className="h-3.5 w-3.5 text-[#AAB2C5]" />
                        {formatDuration(leadGame.estimated_duration_seconds)}
                      </span>
                    </div>
                    <div className="relative p-6 sm:p-7 space-y-3">
                      <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#C8FF3D]">
                        {leadGame.category} · {leadGame.difficulty}
                      </p>
                      <h3 className="font-display text-2xl sm:text-3xl font-bold text-[#F8FAFC] leading-tight group-hover:text-[#C8FF3D] transition-colors">
                        {title}
                      </h3>
                      <p className="max-w-lg text-sm text-[#C7D0E0] line-clamp-2 leading-relaxed">
                        {leadGame.description}
                      </p>
                      <span className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-[#C8FF3D] px-5 py-2.5 text-sm font-bold text-[#0B0D12] transition-transform duration-150 group-hover:scale-[1.02]">
                        <Play className="h-4 w-4 fill-current" />
                        Play Now
                      </span>
                    </div>
                  </Link>
                );
              })()}

              {/* Surrounding 2x2 quick-play grid */}
              <div className="grid gap-5 sm:grid-cols-2 lg:col-span-6">
                {sideGames.map((g) => {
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
                          className="absolute top-2.5 left-2.5 rounded-lg border px-2 py-0.5 text-[11px] font-semibold backdrop-blur-sm"
                          style={{
                            backgroundColor: "rgba(11, 13, 18, 0.78)",
                            borderColor: theme.border,
                            color: theme.accent,
                          }}
                        >
                          {theme.shortLabel}
                        </span>
                        <span className="absolute bottom-2.5 right-2.5 inline-flex items-center gap-1 rounded-lg bg-[#0B0D12]/80 px-2 py-0.5 text-[11px] font-medium text-[#F8FAFC] backdrop-blur-sm">
                          <Clock className="h-3 w-3 text-[#AAB2C5]" />
                          {formatDuration(g.estimated_duration_seconds)}
                        </span>
                      </div>
                      <div className="flex flex-1 flex-col justify-between gap-2 p-4">
                        <div className="space-y-1">
                          <h3 className="font-display text-base font-bold text-[#F8FAFC] line-clamp-1 group-hover:text-[#C8FF3D] transition-colors">
                            {title}
                          </h3>
                          <p className="text-xs text-[#AAB2C5] line-clamp-1">{g.description}</p>
                        </div>
                        <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#C8FF3D]">
                          <Play className="h-3 w-3 fill-current" />
                          Play
                        </span>
                      </div>
                    </Link>
                  );
                })}
              </div>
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

        {/* 2. Balanced 4x3 Bento — All 9 Game Worlds */}
        <section className="border-t border-[#2A3040]/50 bg-[#151923]/35 py-16">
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
            <div className="grid gap-4 grid-cols-2 lg:grid-cols-4 lg:auto-rows-[160px]">
              {WORLD_ORDER.map((cat, idx) => {
                const meta = CATEGORY_META[cat]!;
                const isHeroTile = idx === 0;
                return (
                  <Link
                    key={cat}
                    href={`/discover?category=${cat}`}
                    className={cn(
                      "group relative overflow-hidden rounded-2xl border border-[#2A3040] bg-[#151923] transition-all duration-200 hover:border-[#374056]",
                      isHeroTile
                        ? "col-span-2 min-h-[220px] lg:row-span-2 lg:min-h-0"
                        : "min-h-[140px] lg:min-h-0",
                    )}
                  >
                    <div className="absolute inset-0">
                      <CategoryArt
                        category={cat}
                        title={meta.label}
                        className="h-full w-full rounded-none"
                        imgClassName="group-hover:scale-105"
                      />
                    </div>
                    <div
                      aria-hidden="true"
                      className="absolute inset-0 bg-gradient-to-t from-[#0B0D12]/90 via-[#0B0D12]/35 to-transparent"
                    />
                    <div className="absolute inset-x-0 bottom-0 p-4 sm:p-5">
                      <h3
                        className={cn(
                          "font-display font-bold text-[#F8FAFC] group-hover:text-[#C8FF3D] transition-colors",
                          isHeroTile ? "text-2xl sm:text-3xl" : "text-base sm:text-lg",
                        )}
                      >
                        {meta.label}
                      </h3>
                      <p className={cn("text-[#C7D0E0] line-clamp-1", isHeroTile ? "text-sm mt-0.5" : "text-xs")}>
                        {meta.tagline}
                      </p>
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

        {/* 4. Concise closed-loop visual + AI Engine teaser */}
        <section className="mx-auto max-w-7xl px-4 sm:px-6 pb-16">
          <div className="rounded-3xl border border-[#2A3040] bg-[#151923] p-6 sm:p-8 space-y-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-5">
              <div className="space-y-2 max-w-xl">
                <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#8975FF]">
                  Behind the games
                </p>
                <h2 className="font-display text-2xl sm:text-3xl font-bold text-[#F8FAFC]">
                  Powered by an inspectable AI engine
                </h2>
                <p className="text-sm text-[#AAB2C5] leading-relaxed">
                  See how real topics become verified games, why flawed drafts get blocked, and how
                  feedback shapes future picks.
                </p>
              </div>
              <Link href="/engine" className="shrink-0">
                <Button variant="secondary" size="lg" className="min-h-[48px]">
                  <FlaskConical className="h-4 w-4 text-[#8975FF]" />
                  Explore the AI Engine
                </Button>
              </Link>
            </div>

            <div className="grid gap-3 grid-cols-2 lg:grid-cols-4 pt-2 border-t border-[#2A3040]/70">
              {LOOP_STEPS.map(({ icon: Icon, label, desc, color }, idx) => (
                <div
                  key={label}
                  className="flex items-center gap-3 rounded-2xl border border-[#2A3040]/70 bg-[#0B0D12]/60 p-3.5"
                >
                  <div
                    className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border"
                    style={{
                      borderColor: `${color}55`,
                      backgroundColor: `${color}18`,
                      color,
                    }}
                  >
                    <Icon className="h-4 w-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="font-display text-sm font-bold text-[#F8FAFC] truncate">
                      {idx + 1}. {label}
                    </p>
                    <p className="text-xs text-[#AAB2C5] truncate">{desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-[#2A3040]/70 py-8">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#AAB2C5]">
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
