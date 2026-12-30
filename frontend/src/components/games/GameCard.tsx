"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ChevronDown, Clock, Play } from "lucide-react";
import { FeedbackControls } from "@/components/games/FeedbackControls";
import { CategoryArt } from "@/components/ui/CategoryArt";
import { Button } from "@/components/ui/primitives";
import { getFormatTheme } from "@/config/env";
import { eventsService } from "@/services/events";
import type { GameCard as GameCardType } from "@/types/api";
import { getDisplayTitle } from "@/utils/artwork";
import { cn, formatDuration } from "@/utils/cn";
import {
  formatQualityLabel,
  formatReasonLabel,
  getProvenanceDisplay,
  QUALITY_SCORE_TOOLTIP,
} from "@/utils/labels";

/**
 * Cover-first consumer game card with IntersectionObserver impression tracking.
 * Primary hierarchy: Artwork -> Title -> Duration & Format -> Play Now.
 * Technical details (quality score, provenance, ranking breakdown) live inside an optional disclosure.
 */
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
  const [showDetails, setShowDetails] = useState(false);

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

  const theme = getFormatTheme(game.game_type);
  const displayTitle = getDisplayTitle(game.title);
  const prov = getProvenanceDisplay(game);

  return (
    <article
      ref={ref}
      className={cn(
        "group flex h-full flex-col overflow-hidden rounded-2xl border border-[#2A3040] bg-[#151923] transition-all duration-200 hover:-translate-y-0.5 hover:border-[#374056]",
        !compact && "w-full max-w-xl mx-auto",
      )}
    >
      <Link href={playHref} className="relative block overflow-hidden">
        <CategoryArt
          category={game.category}
          title={game.title}
          className={cn("rounded-none aspect-[16/9] w-full", compact ? "min-h-[156px]" : "min-h-[210px]")}
          imgClassName="group-hover:scale-[1.04]"
        />
        <span
          className="absolute top-3 left-3 rounded-lg border px-2.5 py-1 text-[11px] font-semibold backdrop-blur-sm"
          style={{
            backgroundColor: "rgba(11, 13, 18, 0.78)",
            borderColor: theme.border,
            color: theme.accent,
          }}
        >
          {theme.shortLabel}
        </span>
        <span className="absolute bottom-3 right-3 inline-flex items-center gap-1 rounded-lg bg-[#0B0D12]/80 px-2 py-1 text-[11px] font-medium text-[#F8FAFC] backdrop-blur-sm">
          <Clock className="h-3 w-3 text-[#AAB2C5]" />
          {formatDuration(game.estimated_duration_seconds)}
        </span>
      </Link>

      <div className="flex flex-1 flex-col justify-between gap-4 p-4 sm:p-5">
        <div className="space-y-2">
          <div className="flex items-start justify-between gap-2">
            <h3 className="font-display text-lg font-bold leading-snug text-[#F8FAFC] line-clamp-2 group-hover:text-[#C8FF3D] transition-colors">
              <Link href={playHref}>{displayTitle}</Link>
            </h3>
          </div>
          <p className="text-sm text-[#AAB2C5] line-clamp-2 leading-relaxed">
            {game.description}
          </p>
          <p className="text-xs font-medium capitalize text-[#AAB2C5]">
            {game.category} · {game.difficulty}
          </p>
        </div>

        <div className="space-y-3">
          <div className="flex items-center justify-between gap-2 pt-3 border-t border-[#2A3040]/70">
            <Link href={playHref} className={compact ? "flex-1" : ""}>
              <Button size="md" className={cn("min-h-[44px]", compact && "w-full")}>
                <Play className="h-4 w-4 fill-current" />
                Play Now
              </Button>
            </Link>
            {!compact && (
              <FeedbackControls
                gameId={game.id}
                gameVersionId={game.version_id}
                impressionId={game.impression_id}
                initialBookmarked={game.is_bookmarked}
                onSkip={onSkip ? handleSkip : undefined}
                compact
              />
            )}
          </div>

          <button
            type="button"
            onClick={() => setShowDetails((v) => !v)}
            aria-expanded={showDetails}
            className="inline-flex min-h-[32px] items-center gap-1 text-xs font-medium text-[#AAB2C5] hover:text-[#F8FAFC] transition-colors"
          >
            <ChevronDown
              className={cn("h-3.5 w-3.5 transition-transform duration-150", showDetails && "rotate-180")}
            />
            {showDetails ? "Hide details" : "Game details"}
          </button>

          {showDetails && (
            <div className="animate-dl-fade-up rounded-xl border border-[#2A3040] bg-[#0B0D12] p-3 space-y-2 text-xs text-[#AAB2C5]">
              {displayTitle !== game.title && (
                <p>
                  <span className="text-[#CBD5E1] font-medium">Original title:</span> {game.title}
                </p>
              )}
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                <span title={prov.title}>{prov.label}</span>
                {game.quality_score !== null && (
                  <span title={QUALITY_SCORE_TOOLTIP} className="text-[#2DE2B6]">
                    {formatQualityLabel(game.quality_score)}
                  </span>
                )}
              </div>
              {game.recommendation_reasons?.length > 0 && (
                <div className="flex flex-wrap gap-1.5 pt-0.5">
                  {game.recommendation_reasons.slice(0, 3).map((code) => (
                    <span
                      key={code}
                      className="rounded-md border border-[#2A3040] bg-[#151923] px-2 py-0.5 text-[11px] text-[#AAB2C5]"
                    >
                      {formatReasonLabel(code)}
                    </span>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </article>
  );
}
