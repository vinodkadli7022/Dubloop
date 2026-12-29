"use client";

import { useEffect, useRef } from "react";
import Link from "next/link";
import { Clock, Play, Sparkles } from "lucide-react";
import { FeedbackControls } from "@/components/games/FeedbackControls";
import { CategoryArt } from "@/components/ui/CategoryArt";
import { Badge, Button } from "@/components/ui/primitives";
import { DIFFICULTY_STYLES, GAME_TYPE_LABELS } from "@/config/env";
import { eventsService } from "@/services/events";
import type { GameCard as GameCardType } from "@/types/api";
import { cn, formatDuration } from "@/utils/cn";

/** Vertical feed card with IntersectionObserver impression tracking (>=60% visible for >=500ms). */
export function GameCard({
  game,
  onSkip,
  compact = false,
}: {
  game: GameCardType;
  onSkip?: () => void;
  compact?: boolean;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const trackedRef = useRef(false);

  useEffect(() => {
    const node = ref.current;
    if (!node || trackedRef.current || typeof IntersectionObserver === "undefined") return;

    let timer: ReturnType<typeof setTimeout> | null = null;
    const observer = new IntersectionObserver(
      (entries) => {
        const entry = entries[0];
        if (!entry) return;
        if (entry.isIntersecting && entry.intersectionRatio >= 0.6 && !trackedRef.current) {
          timer = setTimeout(() => {
            if (!trackedRef.current) {
              trackedRef.current = true;
              eventsService.track({
                event_type: "game_impression",
                game_id: game.id,
                game_version_id: game.version_id,
                impression_id: game.impression_id,
                metadata: { reasons: game.recommendation_reasons },
              });
            }
          }, 500);
        } else if (timer) {
          clearTimeout(timer);
          timer = null;
        }
      },
      { threshold: [0.6] },
    );
    observer.observe(node);
    return () => {
      if (timer) clearTimeout(timer);
      observer.disconnect();
    };
  }, [game.id, game.impression_id, game.version_id, game.recommendation_reasons]);

  const handleSkip = () => {
    eventsService.track({
      event_type: "game_skipped",
      game_id: game.id,
      game_version_id: game.version_id,
      impression_id: game.impression_id,
    });
    onSkip?.();
  };

  const playHref = game.impression_id
    ? `/play/${game.id}?imp=${encodeURIComponent(game.impression_id)}`
    : `/play/${game.id}`;

  return (
    <article
      ref={ref}
      className={cn(
        "flex flex-col overflow-hidden rounded-2xl border border-[#242B31] bg-[#121619] transition-colors hover:border-[#323C45]",
        !compact && "w-full max-w-xl mx-auto",
      )}
    >
      <div className="p-3 pb-0">
        <CategoryArt
          category={game.category}
          title={game.title}
          className={compact ? "h-36" : "h-48 sm:h-56"}
        />
      </div>

      <div className="flex flex-1 flex-col justify-between gap-4 p-5">
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone="lime">{GAME_TYPE_LABELS[game.game_type] || game.game_type}</Badge>
            <span
              className={cn(
                "rounded-md border px-2 py-0.5 font-mono text-[11px] uppercase",
                DIFFICULTY_STYLES[game.difficulty] || "border-[#2C353D] text-[#98A3AD]",
              )}
            >
              {game.difficulty}
            </span>
            <span className="inline-flex items-center gap-1 font-mono text-[11px] text-[#98A3AD]">
              <Clock className="h-3 w-3" />
              {formatDuration(game.estimated_duration_seconds)}
            </span>
            {game.provider === "groq" && !game.is_fixture ? (
              <Badge tone="cyan">GROQ LIVE</Badge>
            ) : game.provider === "gemini" && !game.is_fixture ? (
              <Badge tone="cyan">GEMINI LIVE</Badge>
            ) : game.is_fixture ? (
              <Badge tone="amber">FIXTURE</Badge>
            ) : (
              <Badge tone="neutral">CURATED</Badge>
            )}
            {game.quality_score !== null && (
              <span className="ml-auto inline-flex items-center gap-1 font-mono text-[11px] text-emerald-300 tabular-nums">
                <Sparkles className="h-3 w-3" />
                Q {game.quality_score}
              </span>
            )}
          </div>

          <div className="space-y-1.5">
            <h3 className="font-display text-xl font-bold leading-snug text-[#F2F5F7]">
              {game.title}
            </h3>
            <p className="text-sm text-[#98A3AD] line-clamp-2">{game.description}</p>
          </div>

          {!compact && game.recommendation_reasons?.length > 0 && (
            <div className="flex flex-wrap gap-1.5 pt-1">
              {game.recommendation_reasons.slice(0, 3).map((code) => (
                <span
                  key={code}
                  className="rounded border border-[#242B31] bg-[#0B0D0E] px-1.5 py-0.5 font-mono text-[10px] text-[#66717B]"
                >
                  {code}
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-[#1D2328]">
          <Link href={playHref}>
            <Button size="md">
              <Play className="h-4 w-4 fill-current" />
              Start Game
            </Button>
          </Link>
          <FeedbackControls
            gameId={game.id}
            gameVersionId={game.version_id}
            impressionId={game.impression_id}
            initialBookmarked={game.is_bookmarked}
            onSkip={onSkip ? handleSkip : undefined}
            compact
          />
        </div>
      </div>
    </article>
  );
}
