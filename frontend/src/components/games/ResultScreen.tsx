"use client";

import Link from "next/link";
import { ArrowRight, CheckCircle2, RotateCcw, Trophy, XCircle } from "lucide-react";
import { FeedbackControls } from "@/components/games/FeedbackControls";
import { Button, Card } from "@/components/ui/primitives";
import type { CompleteSessionResponse } from "@/types/api";
import { formatMs } from "@/utils/cn";

export function ResultScreen({
  result,
  gameId,
  gameVersionId,
  impressionId,
  onReplay,
}: {
  result: CompleteSessionResponse;
  gameId: string;
  gameVersionId?: string | null;
  impressionId?: string | null;
  onReplay: () => void;
}) {
  return (
    <div className="space-y-6">
      <Card className="p-6 sm:p-8 text-center space-y-5 border-[#C8FF3E]/25 bg-gradient-to-b from-[#161E14] to-[#121619]">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[#C8FF3E]/15 text-[#C8FF3E]">
          <Trophy className="h-7 w-7" />
        </div>
        <div className="space-y-1">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#C8FF3E]">
            Loop Complete
          </p>
          <h2 className="font-display text-3xl sm:text-4xl font-bold tabular-nums">
            {result.score} / {result.total_questions}
          </h2>
          <p className="text-sm text-[#98A3AD] font-mono tabular-nums">
            {result.accuracy_pct}% accuracy · {formatMs(result.duration_ms)}
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
          <Button onClick={onReplay} variant="secondary">
            <RotateCcw className="h-4 w-4" />
            Replay
          </Button>
          <Link href="/play">
            <Button>
              Next Game
              <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
        </div>

        <div className="flex items-center justify-center pt-2">
          <FeedbackControls
            gameId={gameId}
            gameVersionId={gameVersionId}
            impressionId={impressionId}
          />
        </div>
      </Card>

      <div className="space-y-3">
        <h3 className="font-display text-base font-semibold text-[#F2F5F7]">
          Answer Review & Explanations
        </h3>
        {result.review_items.map((item) => (
          <div
            key={item.item_id}
            className="rounded-xl border border-[#242B31] bg-[#121619] p-4 space-y-1.5"
          >
            <div className="flex items-start justify-between gap-3">
              <p className="text-sm font-medium text-[#F2F5F7]">{item.prompt}</p>
              {item.is_correct ? (
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400 mt-0.5" />
              ) : (
                <XCircle className="h-4 w-4 shrink-0 text-rose-400 mt-0.5" />
              )}
            </div>
            <p className="font-mono text-xs text-[#C8FF3E]">Answer: {item.correct_label}</p>
            {item.explanation && <p className="text-xs text-[#98A3AD]">{item.explanation}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}
