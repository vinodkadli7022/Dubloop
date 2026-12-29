"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, ExternalLink, RotateCcw, Trophy, XCircle } from "lucide-react";
import { FeedbackControls } from "@/components/games/FeedbackControls";
import { Button, Card } from "@/components/ui/primitives";
import type { CompleteSessionResponse, GameDetail } from "@/types/api";
import { formatMs } from "@/utils/cn";
import { formatSourcePublisher, isValidExternalUrl } from "@/utils/labels";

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

  return (
    <div className="space-y-6">
      <Card className="p-6 sm:p-8 text-center space-y-5 border-[#C8FF3E]/25 bg-[#131A14]">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[#C8FF3E]/15 text-[#C8FF3E]">
          <Trophy className="h-7 w-7" />
        </div>
        <div className="space-y-1.5">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#C8FF3E]">
            Session Complete
          </p>
          <h2 className="font-display text-3xl sm:text-4xl font-bold tabular-nums text-[#F2F5F7]">
            {result.score} / {result.total_questions}
          </h2>
          <p className="text-sm text-[#A8B3BD] font-mono tabular-nums">
            {result.accuracy_pct}% accuracy · {formatMs(result.duration_ms)} taken
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
          <Button onClick={onReplay} variant="secondary" className="min-h-[44px]">
            <RotateCcw className="h-4 w-4" />
            Replay
          </Button>
          {nextGameHref ? (
            <Link href={nextGameHref}>
              <Button className="min-h-[44px]">
                Next Game
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          ) : (
            <Link href="/play">
              <Button className="min-h-[44px]">
                Back to Feed
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          )}
        </div>

        {nextGameTitle && (
          <p className="text-xs text-[#A8B3BD]">
            Up next: <span className="font-medium text-[#F2F5F7]">{nextGameTitle}</span>{" "}
            ·{" "}
            <Link href="/play" className="text-[#5EEAD4] hover:underline">
              Browse feed
            </Link>
          </p>
        )}

        <div className="flex flex-col items-center gap-2 pt-2">
          <FeedbackControls
            gameId={gameId}
            gameVersionId={gameVersionId}
            impressionId={impressionId}
            onFeedbackRecorded={() => setFeedbackSaved(true)}
          />
          <p className="text-[11px] text-[#8A96A1]" aria-live="polite">
            {feedbackSaved
              ? "Feedback recorded — it helps shape future recommendations and strategy updates."
              : "Your session and feedback help shape future recommendations."}
          </p>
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
                <span className="inline-flex shrink-0 items-center gap-1 font-mono text-[11px] text-emerald-400">
                  <CheckCircle2 className="h-4 w-4" />
                  Correct
                </span>
              ) : (
                <span className="inline-flex shrink-0 items-center gap-1 font-mono text-[11px] text-rose-400">
                  <XCircle className="h-4 w-4" />
                  Missed
                </span>
              )}
            </div>
            <p className="font-mono text-xs text-[#C8FF3E]">Answer: {item.correct_label}</p>
            {item.explanation && (
              <p className="text-xs text-[#A8B3BD] leading-relaxed">{item.explanation}</p>
            )}
          </div>
        ))}
      </div>

      {evidence.length > 0 && (
        <div className="space-y-2.5">
          <h3 className="font-display text-base font-semibold text-[#F2F5F7]">
            Supporting Evidence
          </h3>
          {evidence.map((ev) => (
            <div
              key={ev.id}
              className="rounded-xl border border-[#242B31] bg-[#121619] p-4 space-y-1"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-semibold text-[#F2F5F7]">
                  {formatSourcePublisher(ev.source_name)} — {ev.title}
                </span>
                {isValidExternalUrl(ev.source_url) && (
                  <a
                    href={ev.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-mono text-[11px] text-[#5EEAD4] hover:underline"
                  >
                    Open source
                    <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </div>
              {ev.excerpt && (
                <p className="text-xs text-[#A8B3BD] leading-relaxed">{ev.excerpt}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
