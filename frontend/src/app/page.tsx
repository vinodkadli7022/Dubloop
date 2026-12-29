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
} from "lucide-react";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { CategoryArt } from "@/components/ui/CategoryArt";
import { Badge, Button, Card } from "@/components/ui/primitives";
import { CATEGORY_META } from "@/config/env";
import { cn } from "@/utils/cn";

const PREVIEW_OPTIONS = [
  "Ultraviolet",
  "Infrared",
  "Gamma rays",
  "Acoustic waves",
];

const LOOP_STEPS = [
  {
    icon: TrendingUp,
    title: "1. Discover Signals",
    desc: "Normalized trend feeds clustered and scored with explainable recency, diversity, and source weights.",
  },
  {
    icon: ShieldCheck,
    title: "2. Verify & Gate",
    desc: "Every generated game passes schema, factuality, playability, duplication, and safety hard gates.",
  },
  {
    icon: Play,
    title: "3. Play Actively",
    desc: "Four structured interactive renderers scored server-side with zero AI-generated JavaScript.",
  },
  {
    icon: Brain,
    title: "4. Learn & Adapt",
    desc: "Idempotent engagement events feed a guarded Thompson Sampling bandit to shift generation strategies.",
  },
];

export default function LandingPage() {
  const [picked, setPicked] = useState<number | null>(null);
  const correctIdx = 1;

  return (
    <div className="min-h-screen flex flex-col bg-[#0B0D0E] pb-20 md:pb-0">
      <PlayNavbar />

      <main className="flex-1">
        {/* Hero */}
        <section className="mx-auto max-w-6xl px-4 sm:px-6 pt-14 pb-16 lg:pt-20 lg:pb-24">
          <div className="grid gap-12 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-7 space-y-6">
              <Badge tone="lime">Closed-Loop Interactive AI Engine</Badge>
              <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight leading-[1.06] text-[#F2F5F7]">
                Discover your next{" "}
                <span className="text-[#C8FF3E]">favourite game</span>.
              </h1>
              <p className="max-w-xl text-base sm:text-lg text-[#98A3AD] leading-relaxed">
                DubLoop turns emerging topics into bite-sized trivia, fact-checks, word sprints,
                and matching puzzles — verified against cited evidence before publication and
                refined continuously from player feedback.
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-2">
                <Link href="/play">
                  <Button size="lg">
                    <Play className="h-4 w-4 fill-current" />
                    Start Playing
                  </Button>
                </Link>
                <Link href="/studio">
                  <Button size="lg" variant="secondary">
                    <FlaskConical className="h-4 w-4 text-[#C8FF3E]" />
                    Explore the Engine
                  </Button>
                </Link>
              </div>

              <div className="flex flex-wrap items-center gap-x-6 gap-y-2 pt-4 font-mono text-xs text-[#66717B]">
                <span>4 structured game types</span>
                <span>·</span>
                <span>6-stage evaluation gates</span>
                <span>·</span>
                <span>Thompson Sampling feedback loop</span>
              </div>
            </div>

            {/* Live interactive preview card */}
            <div className="lg:col-span-5">
              <Card className="p-5 sm:p-6 space-y-5 border-[#2C353D] bg-[#121619]">
                <div className="flex items-center justify-between">
                  <Badge tone="cyan">Live Preview · Sample</Badge>
                  <span className="font-mono text-[11px] text-[#66717B]">Science · 45s</span>
                </div>
                <div className="space-y-2">
                  <p className="font-mono text-[11px] uppercase tracking-wider text-[#C8FF3E]">
                    James Webb Space Telescope
                  </p>
                  <h2 className="font-display text-lg font-bold text-[#F2F5F7]">
                    Which region of the electromagnetic spectrum does Webb primarily observe?
                  </h2>
                </div>
                <div className="grid gap-2">
                  {PREVIEW_OPTIONS.map((opt, idx) => {
                    const isPicked = picked === idx;
                    const isCorrect = idx === correctIdx;
                    return (
                      <button
                        key={opt}
                        type="button"
                        onClick={() => setPicked(idx)}
                        className={cn(
                          "flex items-center justify-between rounded-xl border px-3.5 py-2.5 text-left text-sm transition-colors",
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
                            "border-[#242B31] bg-[#101417] text-[#66717B]",
                        )}
                      >
                        <span>{opt}</span>
                        {picked !== null && isCorrect && (
                          <CheckCircle2 className="h-4 w-4 text-emerald-300" />
                        )}
                      </button>
                    );
                  })}
                </div>
                {picked !== null ? (
                  <p className="rounded-lg border border-emerald-500/25 bg-emerald-500/8 px-3 py-2 text-xs text-emerald-100">
                    Infrared wavelengths let Webb peer through cosmic dust clouds and inspect
                    distant exoplanet atmospheres.
                  </p>
                ) : (
                  <p className="text-xs text-[#66717B]">
                    Tap an option to try the renderer — no account required.
                  </p>
                )}
              </Card>
            </div>
          </div>
        </section>

        {/* How it adapts */}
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
                href="/studio/evaluations"
                className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#C8FF3E] hover:underline"
              >
                Inspect Evaluation Gates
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
                  <p className="text-sm text-[#98A3AD] leading-relaxed">{desc}</p>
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
              <p className="text-sm text-[#98A3AD]">
                Filter published games by subject, game type, difficulty, or duration.
              </p>
            </div>
            <Link
              href="/discover"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-[#98A3AD] hover:text-[#F2F5F7]"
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
                    <p className="text-xs text-[#98A3AD]">{meta.tagline}</p>
                  </div>
                </Link>
              );
            })}
          </div>
        </section>
      </main>

      <footer className="border-t border-[#1D2328] py-8">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[#66717B]">
          <p>DubLoop — Independent engineering prototype demonstrating closed-loop AI content generation.</p>
          <div className="flex items-center gap-5">
            <Link href="/play" className="hover:text-[#F2F5F7]">Play Feed</Link>
            <Link href="/discover" className="hover:text-[#F2F5F7]">Discover</Link>
            <Link href="/studio" className="hover:text-[#F2F5F7]">Studio Console</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
