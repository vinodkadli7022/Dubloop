"use client";

import { useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Brain,
  CheckCircle2,
  Compass,
  FlaskConical,
  Play,
  ShieldCheck,
  TrendingUp,
  XCircle,
} from "lucide-react";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { CategoryArt } from "@/components/ui/CategoryArt";
import { Badge, Button, Card } from "@/components/ui/primitives";
import { CATEGORY_META } from "@/config/env";
import { cn } from "@/utils/cn";

const PREVIEW_OPTIONS = ["Ultraviolet", "Infrared", "Gamma rays", "Acoustic waves"];

const LOOP_STEPS = [
  {
    icon: TrendingUp,
    title: "1. Discover signals",
    desc: "Normalized trend feeds clustered and scored with explainable recency, source diversity, and confidence.",
  },
  {
    icon: ShieldCheck,
    title: "2. Verify before publishing",
    desc: "Every generated game passes schema, factuality, playability, duplication, and safety gates.",
  },
  {
    icon: Play,
    title: "3. Play actively",
    desc: "Four structured interactive formats scored server-side with zero AI-generated JavaScript.",
  },
  {
    icon: Brain,
    title: "4. Adapt next cycle",
    desc: "Idempotent gameplay feedback updates a guarded Thompson Sampling bandit across generation strategies.",
  },
];

export default function LandingPage() {
  const [picked, setPicked] = useState<number | null>(null);
  const correctIdx = 1;

  return (
    <div className="min-h-screen flex flex-col bg-[#0B0D0E] pb-24 md:pb-0">
      <PlayNavbar />

      <main className="flex-1">
        {/* Hero */}
        <section className="mx-auto max-w-6xl px-4 sm:px-6 pt-12 pb-16 lg:pt-20 lg:pb-24">
          <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-7 space-y-6">
              <h1 className="font-display text-3xl sm:text-5xl lg:text-[3.4rem] font-extrabold tracking-tight leading-[1.08] text-[#F2F5F7]">
                From trending topics to playable games.
                <span className="block mt-2 text-[#C8FF3E]">
                  Every session makes the next game better.
                </span>
              </h1>
              <p className="max-w-xl text-base sm:text-lg text-[#A8B3BD] leading-relaxed">
                Discover what people care about, generate interactive experiences, verify their
                quality, and improve content through player feedback.
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-2">
                <Link href="/play">
                  <Button size="lg">
                    <Play className="h-4 w-4 fill-current" />
                    Play a Game
                  </Button>
                </Link>
                <Link href="/engine">
                  <Button size="lg" variant="secondary">
                    <FlaskConical className="h-4 w-4 text-[#C8FF3E]" />
                    Explore the AI Engine
                  </Button>
                </Link>
              </div>

              <div className="flex flex-wrap items-center gap-x-5 gap-y-2 pt-3 font-mono text-xs text-[#8A96A1]">
                <span>4 interactive game formats</span>
                <span aria-hidden="true">·</span>
                <span>6-stage evaluation gates</span>
                <span aria-hidden="true">·</span>
                <span>Public read-only engine inspector</span>
              </div>
            </div>

            {/* Interactive Trivia Preview */}
            <div className="lg:col-span-5">
              <Card className="p-5 sm:p-6 space-y-5 border-[#2C353D] bg-[#121619]">
                <div className="flex items-center justify-between gap-2">
                  <Badge tone="cyan">Interactive Sample</Badge>
                  <span className="font-mono text-[11px] text-[#A8B3BD]">Science · ~45s</span>
                </div>
                <div className="space-y-2">
                  <p className="font-mono text-[11px] uppercase tracking-wider text-[#C8FF3E]">
                    James Webb Space Telescope
                  </p>
                  <h2 className="font-display text-lg font-bold text-[#F2F5F7] leading-snug">
                    Which region of the electromagnetic spectrum does Webb primarily observe?
                  </h2>
                </div>
                <div className="grid gap-2.5" role="group" aria-label="Sample trivia options">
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
                          "flex min-h-[44px] items-center justify-between rounded-xl border px-3.5 py-2.5 text-left text-sm transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3E]",
                          picked === null &&
                            "border-[#2C353D] bg-[#181D22] text-[#F2F5F7] hover:border-[#C8FF3E]/60",
                          picked !== null &&
                            isCorrect &&
                            "border-emerald-400/60 bg-emerald-500/12 text-emerald-100",
                          picked !== null &&
                            isPicked &&
                            !isCorrect &&
                            "border-rose-400/60 bg-rose-500/12 text-rose-100",
                          picked !== null &&
                            !isCorrect &&
                            !isPicked &&
                            "border-[#242B31] bg-[#101417] text-[#8A96A1]",
                        )}
                      >
                        <span>{opt}</span>
                        {picked !== null && isCorrect && (
                          <span className="inline-flex items-center gap-1 text-xs font-mono text-emerald-300">
                            <CheckCircle2 className="h-4 w-4" />
                            Correct
                          </span>
                        )}
                        {picked !== null && isPicked && !isCorrect && (
                          <span className="inline-flex items-center gap-1 text-xs font-mono text-rose-300">
                            <XCircle className="h-4 w-4" />
                            Incorrect
                          </span>
                        )}
                      </button>
                    );
                  })}
                </div>
                <div aria-live="polite">
                  {picked !== null ? (
                    <div className="rounded-lg border border-emerald-500/25 bg-emerald-500/8 px-3 py-2.5 text-xs text-emerald-100 space-y-1.5">
                      <p>
                        Infrared wavelengths let Webb peer through cosmic dust clouds and inspect
                        distant exoplanet atmospheres.
                      </p>
                      <button
                        type="button"
                        onClick={() => setPicked(null)}
                        className="font-mono text-[11px] text-[#C8FF3E] hover:underline"
                      >
                        Try again
                      </button>
                    </div>
                  ) : (
                    <p className="text-xs text-[#8A96A1]">
                      Select an answer to preview instant feedback — no account required.
                    </p>
                  )}
                </div>
              </Card>
            </div>
          </div>
        </section>

        {/* Closed-loop workflow */}
        <section className="border-t border-[#1D2328] bg-[#0E1113] py-16">
          <div className="mx-auto max-w-6xl px-4 sm:px-6 space-y-10">
            <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
              <div className="space-y-2">
                <p className="font-mono text-xs uppercase tracking-[0.18em] text-[#C8FF3E]">
                  Closed-Loop Architecture
                </p>
                <h2 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">
                  Built to verify quality and learn from every session
                </h2>
              </div>
              <Link
                href="/engine"
                className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#C8FF3E] hover:underline"
              >
                Inspect live engine data
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {LOOP_STEPS.map(({ icon: Icon, title, desc }) => (
                <Card key={title} className="p-5 space-y-3 bg-[#121619]">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#1A2026] text-[#C8FF3E] border border-[#2C353D]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="font-display text-base font-bold text-[#F2F5F7]">{title}</h3>
                  <p className="text-sm text-[#A8B3BD] leading-relaxed">{desc}</p>
                </Card>
              ))}
            </div>
          </div>
        </section>

        {/* Categories */}
        <section className="mx-auto max-w-6xl px-4 sm:px-6 py-16 space-y-8">
          <div className="flex items-end justify-between gap-4">
            <div className="space-y-1.5">
              <h2 className="font-display text-2xl font-bold tracking-tight">Explore categories</h2>
              <p className="text-sm text-[#A8B3BD]">
                Jump straight into quick games by subject, format, or difficulty.
              </p>
            </div>
            <Link
              href="/discover"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-[#A8B3BD] hover:text-[#F2F5F7]"
            >
              <Compass className="h-4 w-4" />
              Browse all
            </Link>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {["science", "technology", "space", "history"].map((cat) => {
              const meta = CATEGORY_META[cat]!;
              return (
                <Link key={cat} href={`/discover?category=${cat}`} className="group space-y-2.5">
                  <CategoryArt
                    category={cat}
                    title={meta.label}
                    className="h-32 transition-transform duration-200 group-hover:scale-[1.02]"
                  />
                  <div>
                    <h3 className="font-display font-semibold text-[#F2F5F7] group-hover:text-[#C8FF3E] transition-colors">
                      {meta.label}
                    </h3>
                    <p className="text-xs text-[#A8B3BD]">{meta.tagline}</p>
                  </div>
                </Link>
              );
            })}
          </div>
        </section>
      </main>

      <footer className="border-t border-[#1D2328] py-8">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#8A96A1]">
          <p>DubLoop — Independent engineering prototype demonstrating closed-loop AI content generation.</p>
          <div className="flex flex-wrap items-center gap-5">
            <Link href="/play" className="hover:text-[#F2F5F7]">Play Feed</Link>
            <Link href="/discover" className="hover:text-[#F2F5F7]">Discover</Link>
            <Link href="/engine" className="hover:text-[#F2F5F7]">AI Engine</Link>
            <Link href="/studio" className="hover:text-[#F2F5F7]">Operator Studio</Link>
            <a
              href="https://github.com/vinodkadli7022/Dubloop"
              target="_blank"
              rel="noreferrer"
              className="hover:text-[#F2F5F7]"
            >
              GitHub
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
