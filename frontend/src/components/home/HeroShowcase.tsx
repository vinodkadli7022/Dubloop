"use client";

import { useState } from "react";
import Link from "next/link";
import {
  Check,
  CheckCircle2,
  FlaskConical,
  Play,
  RotateCcw,
  Shuffle,
  Sparkles,
  ToggleLeft,
  X,
  XCircle,
} from "lucide-react";
import { Button } from "@/components/ui/primitives";
import { cn } from "@/utils/cn";

type DemoMode = "trivia" | "true_false" | "word_sprint";

const TRIVIA_OPTIONS = ["Ultraviolet", "Infrared", "Gamma rays", "Acoustic waves"];
const TRIVIA_CORRECT = 1;

const WORD_TARGET = "ORBIT";
const WORD_TILES = ["B", "O", "T", "R", "I"];

const MOSAIC_COVERS = [
  "/covers/space.webp",
  "/covers/sports.webp",
  "/covers/nature.webp",
  "/covers/history.webp",
  "/covers/technology.webp",
  "/covers/culture.webp",
  "/covers/geography.webp",
  "/covers/science.webp",
  "/covers/language.webp",
];

const MODE_META: Record<
  DemoMode,
  {
    label: string;
    cover: string;
    coverAlt: string;
    gameTitle: string;
    duration: string;
    accent: string;
    border: string;
    softBg: string;
    icon: typeof Sparkles;
  }
> = {
  trivia: {
    label: "Trivia",
    cover: "/covers/space.webp",
    coverAlt: "James Webb telescope illustration",
    gameTitle: "Beyond the Stars",
    duration: "45s",
    accent: "#C8FF3D",
    border: "rgba(200, 255, 61, 0.42)",
    softBg: "rgba(200, 255, 61, 0.12)",
    icon: Sparkles,
  },
  true_false: {
    label: "True / False",
    cover: "/covers/history.webp",
    coverAlt: "Ancient Roman aqueduct over coastal water",
    gameTitle: "Secrets of Ancient Rome",
    duration: "30s",
    accent: "#2DE2B6",
    border: "rgba(45, 226, 182, 0.42)",
    softBg: "rgba(45, 226, 182, 0.12)",
    icon: ToggleLeft,
  },
  word_sprint: {
    label: "Word Sprint",
    cover: "/covers/language.webp",
    coverAlt: "Dimensional translucent letter tiles illustration",
    gameTitle: "Deep Space Words",
    duration: "40s",
    accent: "#BE93FD",
    border: "rgba(190, 147, 253, 0.45)",
    softBg: "rgba(190, 147, 253, 0.14)",
    icon: Shuffle,
  },
};

export function HeroShowcase() {
  const [mode, setMode] = useState<DemoMode>("trivia");

  // Trivia state
  const [triviaPick, setTriviaPick] = useState<number | null>(null);

  // True/False state
  const [tfPick, setTfPick] = useState<boolean | null>(null);

  // Word Sprint state
  const [pickedTiles, setPickedTiles] = useState<number[]>([]);
  const currentWord = pickedTiles.map((idx) => WORD_TILES[idx]).join("");
  const wordSolved = currentWord === WORD_TARGET;
  const wordFullWrong = currentWord.length === WORD_TARGET.length && !wordSolved;

  const active = MODE_META[mode];
  const ActiveIcon = active.icon;

  const handleTileTap = (idx: number) => {
    if (wordSolved) return;
    if (pickedTiles.includes(idx)) {
      setPickedTiles((prev) => prev.filter((item) => item !== idx));
      return;
    }
    if (pickedTiles.length >= WORD_TARGET.length) return;
    setPickedTiles((prev) => [...prev, idx]);
  };

  return (
    <section className="relative overflow-hidden border-b border-[#2A3040]/50">
      {/* Subtle angled full-bleed cover-art mosaic backdrop */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 overflow-hidden select-none"
      >
        <div className="absolute -inset-x-16 -top-24 -bottom-16 grid grid-cols-3 gap-3 -rotate-[8deg] scale-110 opacity-[0.17] blur-[1px]">
          {MOSAIC_COVERS.map((src, i) => (
            <div
              key={`${src}-${i}`}
              className="relative overflow-hidden rounded-2xl border border-[#2A3040]/40 bg-[#151923]"
            >
              <img
                src={src}
                alt=""
                className="h-full w-full object-cover"
                loading="eager"
                decoding="async"
              />
            </div>
          ))}
        </div>

        {/* Directional dark vignettes keep foreground typography razor crisp */}
        <div
          className="absolute inset-0"
          style={{
            background:
              "radial-gradient(ellipse 62% 72% at 72% 48%, rgba(11,13,18,0.28) 0%, rgba(11,13,18,0.86) 62%, #0B0D12 100%)",
          }}
        />
        <div
          className="absolute inset-0"
          style={{
            background:
              "linear-gradient(90deg, rgba(11,13,18,0.96) 0%, rgba(11,13,18,0.82) 44%, rgba(11,13,18,0.35) 100%)",
          }}
        />
        <div
          className="absolute inset-x-0 bottom-0 h-32"
          style={{
            background: "linear-gradient(180deg, rgba(11,13,18,0) 0%, #0B0D12 100%)",
          }}
        />
        {/* Subtle ambient accent glow tied to active game format */}
        <div
          className="absolute right-[8%] top-[18%] h-72 w-72 rounded-full blur-[110px] transition-colors duration-500 opacity-[0.22]"
          style={{ backgroundColor: active.accent }}
        />
      </div>

      {/* Hero foreground content */}
      <div className="relative mx-auto max-w-7xl px-4 sm:px-6 pt-10 pb-12 lg:pt-14 lg:pb-16">
        <div className="grid gap-10 lg:grid-cols-12 lg:items-center lg:gap-12">
          {/* Left column — bold display typography + format switcher */}
          <div className="lg:col-span-6 space-y-6">
            <h1 className="font-display text-5xl sm:text-6xl xl:text-[4.5rem] font-bold tracking-[-0.03em] leading-[1.01] text-[#F8FAFC]">
              Curiosity
              <br />
              meets{" "}
              <span className="relative inline-block text-[#C8FF3D]">
                play.
                <svg
                  aria-hidden="true"
                  viewBox="0 0 180 14"
                  fill="none"
                  className="absolute -bottom-1.5 left-0 w-full h-3 text-[#C8FF3D]/65"
                >
                  <path
                    d="M3 10C48 2.5 128 2 177 8.5"
                    stroke="currentColor"
                    strokeWidth="4"
                    strokeLinecap="round"
                  />
                </svg>
              </span>
            </h1>

            <p className="max-w-md text-base sm:text-lg text-[#C7D0E0] leading-relaxed">
              Quick, fact-checked mini-games inspired by the world around you. Play a round right
              here — no sign-in required.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link href="/play">
                <Button size="lg" className="min-h-[50px] px-7 text-base">
                  <Play className="h-4 w-4 fill-current" />
                  Start Playing
                </Button>
              </Link>
              <Link href="/engine">
                <Button size="lg" variant="secondary" className="min-h-[50px] bg-[#151923]/90 backdrop-blur-sm">
                  <FlaskConical className="h-4 w-4 text-[#8975FF]" />
                  Explore the AI Engine
                </Button>
              </Link>
            </div>

            {/* Interactive mini-game mode switcher */}
            <div className="pt-3 space-y-2.5">
              <p className="text-xs font-medium tracking-wide text-[#AAB2C5]">
                Try a live format on the deck
              </p>
              <div
                className="flex flex-wrap gap-2"
                role="tablist"
                aria-label="Choose interactive hero preview format"
              >
                {(Object.keys(MODE_META) as DemoMode[]).map((key) => {
                  const meta = MODE_META[key];
                  const Icon = meta.icon;
                  const selected = mode === key;
                  return (
                    <button
                      key={key}
                      type="button"
                      role="tab"
                      aria-selected={selected}
                      onClick={() => setMode(key)}
                      className={cn(
                        "inline-flex min-h-[42px] items-center gap-2 rounded-xl border px-3.5 py-2 text-xs sm:text-sm font-semibold transition-all duration-150 active:scale-[0.97] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3D]",
                        selected
                          ? "bg-[#1C202B] text-[#F8FAFC] shadow-lg"
                          : "border-[#2A3040]/80 bg-[#151923]/75 text-[#AAB2C5] hover:text-[#F8FAFC] hover:border-[#374056]",
                      )}
                      style={selected ? { borderColor: meta.border, color: meta.accent } : undefined}
                    >
                      <Icon className="h-3.5 w-3.5" />
                      {meta.label}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Right column — Tactile stacked card deck + live playable stage */}
          <div className="lg:col-span-6 relative mx-auto w-full max-w-xl lg:max-w-none pt-3 pb-3 px-1 sm:px-4">
            {/* Back tilted peek card 1 */}
            <div
              aria-hidden="true"
              className="hidden sm:block absolute -top-2 -left-1 right-10 bottom-8 rounded-3xl border border-[#2A3040]/80 bg-[#151923] overflow-hidden -rotate-[4deg] opacity-75 transition-transform duration-500"
            >
              <img
                src="/covers/sports.webp"
                alt=""
                className="h-full w-full object-cover opacity-55"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-[#0B0D12] via-[#0B0D12]/40 to-transparent" />
            </div>

            {/* Back tilted peek card 2 */}
            <div
              aria-hidden="true"
              className="hidden sm:block absolute top-4 left-12 -right-2 -bottom-2 rounded-3xl border border-[#2A3040]/80 bg-[#151923] overflow-hidden rotate-[3.5deg] opacity-75 transition-transform duration-500"
            >
              <img
                src="/covers/nature.webp"
                alt=""
                className="h-full w-full object-cover opacity-55"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-[#0B0D12] via-[#0B0D12]/40 to-transparent" />
            </div>

            {/* Front active playable deck card */}
            <div
              className="relative overflow-hidden rounded-3xl border bg-[#151923]/95 shadow-[0_24px_80px_rgba(0,0,0,0.62)] backdrop-blur-md transition-colors duration-300"
              style={{ borderColor: active.border }}
            >
              {/* Expressive cover header banner */}
              <div className="relative h-36 sm:h-40 overflow-hidden bg-[#0B0D12]">
                <img
                  key={active.cover}
                  src={active.cover}
                  alt={active.coverAlt}
                  className="h-full w-full object-cover animate-dl-fade-up"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-[#151923] via-[#151923]/35 to-transparent" />
                <div className="absolute top-3.5 left-4 right-4 flex items-center justify-between gap-2">
                  <span
                    className="inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold backdrop-blur-md"
                    style={{
                      backgroundColor: "rgba(11, 13, 18, 0.78)",
                      borderColor: active.border,
                      color: active.accent,
                    }}
                  >
                    <ActiveIcon className="h-3.5 w-3.5" />
                    {active.label}
                  </span>
                  <span className="rounded-lg bg-[#0B0D12]/78 px-2.5 py-1 text-xs font-medium text-[#F8FAFC] backdrop-blur-md">
                    {active.gameTitle} · {active.duration}
                  </span>
                </div>
              </div>

              {/* Interactive stage body */}
              <div className="p-5 sm:p-6 space-y-4">
                {mode === "trivia" && (
                  <div className="space-y-4 animate-dl-fade-up" key="panel-trivia">
                    <h2 className="font-display text-lg sm:text-xl font-bold text-[#F8FAFC] leading-snug">
                      Which part of the electromagnetic spectrum does Webb primarily observe?
                    </h2>
                    <div
                      className="grid grid-cols-1 sm:grid-cols-2 gap-2.5"
                      role="group"
                      aria-label="Sample trivia options"
                    >
                      {TRIVIA_OPTIONS.map((opt, idx) => {
                        const isPicked = triviaPick === idx;
                        const isCorrect = idx === TRIVIA_CORRECT;
                        return (
                          <button
                            key={opt}
                            type="button"
                            onClick={() => setTriviaPick(idx)}
                            aria-pressed={isPicked}
                            className={cn(
                              "flex min-h-[46px] items-center justify-between rounded-xl border px-3.5 py-2.5 text-left text-sm font-medium transition-all duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3D]",
                              triviaPick === null &&
                                "border-[#2A3040] bg-[#1C202B] text-[#F8FAFC] hover:border-[#C8FF3D]/65 hover:bg-[#232836]",
                              triviaPick !== null &&
                                isCorrect &&
                                "border-[#2DE2B6]/65 bg-[#2DE2B6]/14 text-[#E6FFF8] animate-dl-pop",
                              triviaPick !== null &&
                                isPicked &&
                                !isCorrect &&
                                "border-[#FF647C]/65 bg-[#FF647C]/14 text-[#FFE3E8] animate-dl-shake",
                              triviaPick !== null &&
                                !isCorrect &&
                                !isPicked &&
                                "border-[#2A3040]/50 bg-[#0B0D12]/60 text-[#7C879E]",
                            )}
                          >
                            <span>{opt}</span>
                            {triviaPick !== null && isCorrect && (
                              <CheckCircle2 className="h-4 w-4 shrink-0 text-[#2DE2B6]" aria-label="Correct" />
                            )}
                            {triviaPick !== null && isPicked && !isCorrect && (
                              <XCircle className="h-4 w-4 shrink-0 text-[#FF647C]" aria-label="Incorrect" />
                            )}
                          </button>
                        );
                      })}
                    </div>
                    <div aria-live="polite" className="min-h-[22px]">
                      {triviaPick !== null ? (
                        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                          <span className={triviaPick === TRIVIA_CORRECT ? "text-[#2DE2B6]" : "text-[#FF8A9D]"}>
                            {triviaPick === TRIVIA_CORRECT
                              ? "Nice! Infrared light lets Webb peer through cosmic dust."
                              : "Not quite — infrared wavelengths see through cosmic dust."}
                          </span>
                          <button
                            type="button"
                            onClick={() => setTriviaPick(null)}
                            className="font-semibold text-[#C8FF3D] hover:underline"
                          >
                            Reset
                          </button>
                        </div>
                      ) : (
                        <p className="text-xs text-[#AAB2C5]">Tap an option to try a round.</p>
                      )}
                    </div>
                  </div>
                )}

                {mode === "true_false" && (
                  <div className="space-y-4 animate-dl-fade-up" key="panel-tf">
                    <h2 className="font-display text-lg sm:text-xl font-bold text-[#F8FAFC] leading-snug">
                      Ancient Roman marine concrete grows stronger over centuries when exposed to
                      seawater.
                    </h2>
                    <div className="grid grid-cols-2 gap-3" role="group" aria-label="True or False">
                      {[
                        { label: "True", value: true, icon: Check },
                        { label: "False", value: false, icon: X },
                      ].map(({ label, value, icon: Icon }) => {
                        const isPicked = tfPick === value;
                        const isCorrect = value === true;
                        return (
                          <button
                            key={label}
                            type="button"
                            onClick={() => setTfPick(value)}
                            aria-pressed={isPicked}
                            className={cn(
                              "flex min-h-[58px] items-center justify-center gap-2 rounded-2xl border font-display text-base font-bold transition-all duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2DE2B6]",
                              tfPick === null &&
                                value &&
                                "border-[#2DE2B6]/40 bg-[#2DE2B6]/10 text-[#2DE2B6] hover:bg-[#2DE2B6]/20",
                              tfPick === null &&
                                !value &&
                                "border-[#FF647C]/40 bg-[#FF647C]/10 text-[#FF8A9D] hover:bg-[#FF647C]/20",
                              tfPick !== null &&
                                isCorrect &&
                                "border-[#2DE2B6] bg-[#2DE2B6]/22 text-[#E6FFF8] animate-dl-pop",
                              tfPick !== null &&
                                isPicked &&
                                !isCorrect &&
                                "border-[#FF647C] bg-[#FF647C]/22 text-[#FFE3E8] animate-dl-shake",
                              tfPick !== null &&
                                !isCorrect &&
                                !isPicked &&
                                "border-[#2A3040]/50 bg-[#0B0D12]/50 text-[#7C879E]",
                            )}
                          >
                            <Icon className="h-5 w-5" />
                            {label}
                          </button>
                        );
                      })}
                    </div>
                    <div aria-live="polite" className="min-h-[22px]">
                      {tfPick !== null ? (
                        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                          <span className={tfPick === true ? "text-[#2DE2B6]" : "text-[#FF8A9D]"}>
                            {tfPick === true
                              ? "True! Volcanic ash reacts with seawater to form reinforcing crystals."
                              : "Actually True — volcanic ash and seawater form reinforcing minerals."}
                          </span>
                          <button
                            type="button"
                            onClick={() => setTfPick(null)}
                            className="font-semibold text-[#2DE2B6] hover:underline"
                          >
                            Reset
                          </button>
                        </div>
                      ) : (
                        <p className="text-xs text-[#AAB2C5]">Fact or myth? Make the call.</p>
                      )}
                    </div>
                  </div>
                )}

                {mode === "word_sprint" && (
                  <div className="space-y-4 animate-dl-fade-up" key="panel-word">
                    <div className="space-y-1">
                      <h2 className="font-display text-lg sm:text-xl font-bold text-[#F8FAFC] leading-snug">
                        Unscramble the curved path a planet takes around a star.
                      </h2>
                    </div>

                    {/* Answer slots */}
                    <div className="flex items-center justify-center gap-2 py-1" aria-label="Word slots">
                      {Array.from({ length: WORD_TARGET.length }).map((_, slotIdx) => {
                        const ch = currentWord[slotIdx] ?? "";
                        return (
                          <div
                            key={`hero-slot-${slotIdx}`}
                            className={cn(
                              "flex h-11 w-10 sm:h-12 sm:w-11 items-center justify-center rounded-xl border font-display text-lg sm:text-xl font-bold transition-all",
                              !ch && "border-dashed border-[#374056] bg-[#0B0D12]/60 text-transparent",
                              ch &&
                                !wordSolved &&
                                !wordFullWrong &&
                                "border-[#BE93FD]/70 bg-[#BE93FD]/16 text-[#F8FAFC] animate-dl-pop",
                              wordSolved &&
                                "border-[#2DE2B6] bg-[#2DE2B6]/18 text-[#E6FFF8] animate-dl-pop",
                              wordFullWrong &&
                                "border-[#FF647C] bg-[#FF647C]/16 text-[#FFE3E8] animate-dl-shake",
                            )}
                          >
                            {ch || "_"}
                          </div>
                        );
                      })}
                    </div>

                    {/* Tactile letter tiles */}
                    <div className="flex flex-wrap items-center justify-center gap-2" role="group" aria-label="Letter tiles">
                      {WORD_TILES.map((ch, idx) => {
                        const used = pickedTiles.includes(idx);
                        return (
                          <button
                            key={`hero-tile-${idx}`}
                            type="button"
                            onClick={() => handleTileTap(idx)}
                            aria-label={`Letter ${ch}${used ? " (selected)" : ""}`}
                            className={cn(
                              "inline-flex h-12 w-11 items-center justify-center rounded-xl border font-display text-lg font-bold transition-all duration-150 active:translate-y-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#BE93FD]",
                              !used
                                ? "border-[#374056] bg-[#1C202B] text-[#BE93FD] shadow-[0_3px_0_0_#0B0D12] hover:border-[#BE93FD]/80 hover:text-[#F8FAFC]"
                                : "border-[#2A3040]/50 bg-[#0B0D12]/40 text-[#7C879E]/40",
                            )}
                          >
                            {ch}
                          </button>
                        );
                      })}
                      {pickedTiles.length > 0 && (
                        <button
                          type="button"
                          onClick={() => setPickedTiles([])}
                          aria-label="Reset tiles"
                          className="ml-1 inline-flex h-10 w-10 items-center justify-center rounded-xl border border-[#2A3040] text-[#AAB2C5] hover:text-[#F8FAFC] hover:border-[#374056]"
                        >
                          <RotateCcw className="h-4 w-4" />
                        </button>
                      )}
                    </div>

                    <div aria-live="polite" className="min-h-[22px] text-center">
                      {wordSolved ? (
                        <span className="text-xs font-semibold text-[#2DE2B6]">
                          Solved! ORBIT — ready for the full sprint?
                        </span>
                      ) : wordFullWrong ? (
                        <span className="text-xs font-medium text-[#FF8A9D]">
                          Close! Tap a tile or reset to rearrange.
                        </span>
                      ) : (
                        <span className="text-xs text-[#AAB2C5]">Tap the tiles in order to spell it.</span>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
