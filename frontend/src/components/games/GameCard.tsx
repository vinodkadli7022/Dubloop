"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ChevronDown, Clock, Play, Sparkles } from "lucide-react";
import { FeedbackControls } from "@/components/games/FeedbackControls";
import { CategoryArt } from "@/components/ui/CategoryArt";
import { Badge, Button } from "@/components/ui/primitives";
import { DIFFICULTY_STYLES, GAME_TYPE_LABELS } from "@/config/env";
import { eventsService } from "@/services/events";
import type { GameCard as GameCardType } from "@/types/api";
import { cn, formatDuration } from "@/utils/cn";
import {
  formatQualityLabel,
  formatReasonLabel,
  getProvenanceDisplay,
  QUALITY_SCORE_TOOLTIP,
} from "@/utils/labels";

/** Vertical feed & discover card with IntersectionObserver impression tracking (>=60% visible for >=500ms). */
export function GameCard({
  game,
  onSkip,
  compact = false,
  categoryFilter,
}: {
  game: GameCardType;
  onSkip?: () => void;
  compact?: boolean;
  categoryFilter?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const trackedRef = useRef(false);
  const [showRanking, setShowRanking] = useState(false);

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

  const qs = new URLSearchParams();
  if (game.impression_id) qs.set("imp", game.impression_id);
  if (categoryFilter && categoryFilter !== "all") qs.set("cat", categoryFilter);
  const playHref = `/play/${game.id}${qs.toString() ? `?${qs}` : ""}`;
  const prov = getProvenanceDisplay(game);

  return (
    <article
      ref={ref}
      className={cn(
        "flex h-full flex-col overflow-hidden rounded-2xl border border-[#242B31] bg-[#121619] transition-all duration-150 hover:border-[#323C45]",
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
          <div className="flex flex-wrap items-center gap-1.5 min-h-[26px]">
            <Badge tone="lime">{GAME_TYPE_LABELS[game.game_type] || game.game_type}</Badge>
            <span
              className={cn(
                "rounded-md border px-2 py-0.5 font-mono text-[11px] uppercase",
                DIFFICULTY_STYLES[game.difficulty] || "border-[#2C353D] text-[#A8B3BD]",
              )}
            >
              {game.difficulty}
            </span>
            <Badge tone={prov.tone} className="whitespace-nowrap">
              <span title={prov.title}>{prov.label}</span>
            </Badge>
            {game.quality_score !== null && (
              <span
                title={QUALITY_SCORE_TOOLTIP}
                className="ml-auto inline-flex items-center gap-1 font-mono text-[11px] text-emerald-300 tabular-nums whitespace-nowrap"
              >
                <Sparkles className="h-3 w-3" />
                {compact ? `${game.quality_score}/100` : formatQualityLabel(game.quality_score)}
              </span>
            )}
          </div>

          <div className="space-y-1.5">
            <h3 className="font-display text-lg sm:text-xl font-bold leading-snug text-[#F2F5F7] line-clamp-2">
              {game.title}
            </h3>
            <p className="text-sm text-[#A8B3BD] line-clamp-2 leading-relaxed">{game.description}</p>
            <p className="inline-flex items-center gap-1 font-mono text-[11px] text-[#8A96A1]">
              <Clock className="h-3 w-3" />
              Est. {formatDuration(game.estimated_duration_seconds)}
            </p>
          </div>

          {!compact && game.recommendation_reasons?.length > 0 && (
            <div className="space-y-2 pt-1">
              <div className="flex flex-wrap gap-1.5">
                {game.recommendation_reasons.slice(0, 3).map((code) => (
                  <span
                    key={code}
                    className="rounded-md border border-[#242B31] bg-[#0E1216] px-2 py-0.5 text-[11px] font-medium text-[#A8B3BD]"
                  >
                    {formatReasonLabel(code)}
                  </span>
                ))}
              </div>
              {game.score_breakdown && Object.keys(game.score_breakdown).length > 0 && (
                <div>
                  <button
                    type="button"
                    onClick={() => setShowRanking((v) => !v)}
                    aria-expanded={showRanking}
                    className="inline-flex items-center gap-1 text-[11px] text-[#8A96A1] hover:text-[#F2F5F7]"
                  >
                    <ChevronDown
                      className={cn("h-3 w-3 transition-transform", showRanking && "rotate-180")}
                    />
                    How this was ranked
                  </button>
                  {showRanking && (
                    <div className="mt-2 grid grid-cols-2 gap-1.5 rounded-lg border border-[#242B31] bg-[#0B0D0E] p-2.5 font-mono text-[10px] text-[#A8B3BD]">
                      {Object.entries(game.score_breakdown).map(([k, v]) => (
                        <div key={k} className="flex items-center justify-between gap-2">
                          <span className="capitalize">{k.replace(/_/g, " ")}</span>
                          <span className="tabular-nums text-[#F2F5F7]">
                            {Number(v).toFixed(2)}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-[#1D2328]">
          <Link href={playHref}>
            <Button size="md" className="min-h-[44px] sm:min-h-[40px]">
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
