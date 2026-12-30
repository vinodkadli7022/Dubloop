"use client";

import { useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, CheckCircle2, ExternalLink, RotateCcw, Trophy, XCircle } from "lucide-react";
import { FeedbackControls } from "@/components/games/FeedbackControls";
import { Button } from "@/components/ui/primitives";
import type { CompleteSessionResponse, GameDetail } from "@/types/api";
import { formatMs } from "@/utils/cn";
import { formatSourcePublisher, isValidExternalUrl } from "@/utils/labels";

function getPerformanceMessage(accuracyPct: number): string {
  if (accuracyPct >= 100) return "Flawless run.";
  if (accuracyPct >= 75) return "Sharp play — nicely done.";
  if (accuracyPct >= 50) return "Solid effort. Ready for another round?";
  return "Good warm-up. Review the notes below and try again.";
}

export function ResultScreen({
  result,
  gameId,
  gameVersionId,
  impressionId,
  nextGameHref,
  nextGameTitle,
  evidence = [],
  onReplay,
}: {
  result: CompleteSessionResponse;
  gameId: string;
  gameVersionId?: string | null;
  impressionId?: string | null;
  nextGameHref?: string | null;
  nextGameTitle?: string | null;
  evidence?: GameDetail["evidence_summary"];
  onReplay: () => void;
}) {
  const [feedbackSaved, setFeedbackSaved] = useState(false);

  const pct = Math.max(0, Math.min(100, result.accuracy_pct));
  const ringRadius = 54;
  const circumference = 2 * Math.PI * ringRadius;
  const dashOffset = circumference * (1 - pct / 100);
  const ringColor = pct >= 75 ? "#C8FF3D" : pct >= 50 ? "#2DE2B6" : "#FFB454";

  return (
    <div className="space-y-6">
      <motion.div
        initial={{ opacity: 0, scale: 0.97 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
        className="rounded-2xl border border-[#2A3040] bg-[#0B0D12]/60 p-6 sm:p-8 text-center space-y-5"
      >
        {/* Animated SVG Accuracy Ring */}
        <div className="relative mx-auto flex h-32 w-32 items-center justify-center">
          <svg className="h-32 w-32 -rotate-90" viewBox="0 0 128 128" aria-hidden="true">
            <circle
              cx="64"
              cy="64"
              r={ringRadius}
              fill="none"
              stroke="#2A3040"
              strokeWidth="9"
            />
            <motion.circle
              cx="64"
              cy="64"
              r={ringRadius}
              fill="none"
              stroke={ringColor}
              strokeWidth="9"
              strokeLinecap="round"
              strokeDasharray={circumference}
              initial={{ strokeDashoffset: circumference }}
              animate={{ strokeDashoffset: dashOffset }}
              transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}
            />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <Trophy className="h-4 w-4 mb-0.5" style={{ color: ringColor }} />
            <span className="font-display text-2xl font-bold tabular-nums text-[#F8FAFC]">
              {result.score}/{result.total_questions}
            </span>
          </div>
        </div>

        <div className="space-y-1.5">
          <h2 className="font-display text-2xl sm:text-3xl font-bold text-[#F8FAFC]">
            {getPerformanceMessage(pct)}
          </h2>
          <p className="text-sm text-[#AAB2C5] tabular-nums">
            {pct}% accuracy · {formatMs(result.duration_ms)}
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-center gap-3 pt-1">
          <Button onClick={onReplay} variant="secondary" size="lg" className="min-h-[48px]">
            <RotateCcw className="h-4 w-4" />
            Replay
          </Button>
          {nextGameHref ? (
            <Link href={nextGameHref}>
              <Button size="lg" className="min-h-[48px] px-7">
                Next Game
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          ) : (
            <Link href="/play">
              <Button size="lg" className="min-h-[48px]">
                Back to Feed
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          )}
        </div>

        {nextGameTitle && (
          <p className="text-xs text-[#AAB2C5]">
            Up next: <span className="font-semibold text-[#F8FAFC]">{nextGameTitle}</span>
            {" · "}
            <Link href="/play" className="text-[#2DE2B6] hover:underline">
              Browse all
            </Link>
          </p>
        )}

        <div className="flex flex-col items-center gap-2 pt-3 border-t border-[#2A3040]/60">
          <FeedbackControls
            gameId={gameId}
            gameVersionId={gameVersionId}
            impressionId={impressionId}
            onFeedbackRecorded={() => setFeedbackSaved(true)}
          />
          <p className="text-xs text-[#7C879E]" aria-live="polite">
            {feedbackSaved
              ? "Feedback recorded — thanks for helping tune future picks."
              : "Your session and feedback help improve future recommendations."}
          </p>
        </div>
      </motion.div>

      <div className="space-y-3">
        <h3 className="font-display text-base font-bold text-[#F8FAFC]">
          Answer Review
        </h3>
        {result.review_items.map((item) => (
          <div
            key={item.item_id}
            className="rounded-2xl border border-[#2A3040] bg-[#1C202B] p-4 space-y-1.5"
          >
            <div className="flex items-start justify-between gap-3">
              <p className="text-sm font-medium text-[#F8FAFC]">{item.prompt}</p>
              {item.is_correct ? (
                <span className="inline-flex shrink-0 items-center gap-1 text-xs font-semibold text-[#2DE2B6]">
                  <CheckCircle2 className="h-4 w-4" />
                  Correct
                </span>
              ) : (
                <span className="inline-flex shrink-0 items-center gap-1 text-xs font-semibold text-[#FF8A9D]">
                  <XCircle className="h-4 w-4" />
                  Missed
                </span>
              )}
            </div>
            <p className="text-xs font-semibold text-[#C8FF3D]">Answer: {item.correct_label}</p>
            {item.explanation && (
              <p className="text-xs text-[#AAB2C5] leading-relaxed">{item.explanation}</p>
            )}
          </div>
        ))}
      </div>

      {evidence.length > 0 && (
        <div className="space-y-2.5">
          <h3 className="font-display text-base font-bold text-[#F8FAFC]">
            Sources
          </h3>
          {evidence.map((ev) => (
            <div
              key={ev.id}
              className="rounded-2xl border border-[#2A3040] bg-[#1C202B] p-4 space-y-1"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-semibold text-[#F8FAFC]">
                  {formatSourcePublisher(ev.source_name)} — {ev.title}
                </span>
                {isValidExternalUrl(ev.source_url) && (
                  <a
                    href={ev.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-xs text-[#2DE2B6] hover:underline"
                  >
                    Open source
                    <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </div>
              {ev.excerpt && (
                <p className="text-xs text-[#AAB2C5] leading-relaxed">{ev.excerpt}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
