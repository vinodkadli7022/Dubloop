"use client";

import { useState } from "react";
import { Bookmark, Check, Share2, SkipForward, ThumbsDown, ThumbsUp } from "lucide-react";
import { gamesService } from "@/services/games";
import { eventsService } from "@/services/events";
import { cn } from "@/utils/cn";

export function FeedbackControls({
  gameId,
  gameVersionId,
  impressionId,
  initialBookmarked = false,
  onSkip,
  onFeedbackRecorded,
  compact = false,
}: {
  gameId: string;
  gameVersionId?: string | null;
  impressionId?: string | null;
  initialBookmarked?: boolean;
  onSkip?: () => void;
  onFeedbackRecorded?: () => void;
  compact?: boolean;
}) {
  const [liked, setLiked] = useState<"up" | "down" | null>(null);
  const [bookmarked, setBookmarked] = useState(initialBookmarked);
  const [copied, setCopied] = useState(false);

  const handleLike = (dir: "up" | "down") => {
    setLiked(dir);
    eventsService.track({
      event_type: dir === "up" ? "game_liked" : "game_disliked",
      game_id: gameId,
      game_version_id: gameVersionId,
      impression_id: impressionId,
    });
    onFeedbackRecorded?.();
  };

  const handleBookmark = async () => {
    const next = !bookmarked;
    setBookmarked(next);
    try {
      await gamesService.bookmark(gameId, next);
    } catch {
      eventsService.track({
        event_type: "game_bookmarked",
        game_id: gameId,
        game_version_id: gameVersionId,
        impression_id: impressionId,
        metadata: { active: next },
      });
    }
  };

  const handleShare = async () => {
    const url =
      typeof window !== "undefined" ? `${window.location.origin}/play/${gameId}` : `/play/${gameId}`;
    try {
      if (navigator.clipboard) await navigator.clipboard.writeText(url);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // clipboard denied — silently ignore
    }
    eventsService.track({
      event_type: "game_shared",
      game_id: gameId,
      game_version_id: gameVersionId,
      impression_id: impressionId,
    });
  };

  const btnCls = cn(
    "inline-flex items-center justify-center gap-1.5 rounded-lg border border-[#2C353D] bg-[#161B20] text-[#A8B3BD] hover:text-[#F2F5F7] hover:border-[#3D4954] transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3E]",
    compact ? "h-11 w-11 sm:h-9 sm:w-9" : "h-11 sm:h-9 px-3 text-xs font-medium",
  );

  return (
    <div className="flex items-center gap-2">
      <button
        type="button"
        onClick={() => handleLike("up")}
        aria-label="Like game"
        title="Like this game"
        aria-pressed={liked === "up"}
        className={cn(
          btnCls,
          liked === "up" && "border-[#C8FF3E]/50 bg-[#C8FF3E]/12 text-[#C8FF3E]",
        )}
      >
        <ThumbsUp className="h-4 w-4" />
        {!compact && <span>Like</span>}
      </button>
      <button
        type="button"
        onClick={() => handleLike("down")}
        aria-label="Dislike game"
        title="Not for me"
        aria-pressed={liked === "down"}
        className={cn(
          btnCls,
          liked === "down" && "border-rose-500/40 bg-rose-500/12 text-rose-300",
        )}
      >
        <ThumbsDown className="h-4 w-4" />
        {!compact && <span>Not for me</span>}
      </button>
      <button
        type="button"
        onClick={() => void handleBookmark()}
        aria-label={bookmarked ? "Remove bookmark" : "Bookmark game"}
        title={bookmarked ? "Remove bookmark" : "Save for later"}
        aria-pressed={bookmarked}
        className={cn(
          btnCls,
          bookmarked && "border-amber-400/40 bg-amber-400/12 text-amber-300",
        )}
      >
        <Bookmark className={cn("h-4 w-4", bookmarked && "fill-current")} />
      </button>
      <button
        type="button"
        onClick={() => void handleShare()}
        aria-label={copied ? "Link copied" : "Share game link"}
        title={copied ? "Link copied!" : "Copy share link"}
        className={btnCls}
      >
        {copied ? <Check className="h-4 w-4 text-emerald-300" /> : <Share2 className="h-4 w-4" />}
      </button>
      {onSkip && (
        <button
          type="button"
          onClick={onSkip}
          aria-label="Skip to next game"
          title="Skip to next game"
          className={cn(btnCls, "hover:border-amber-400/40 hover:text-amber-200")}
        >
          <SkipForward className="h-4 w-4" />
          {!compact && <span>Skip</span>}
        </button>
      )}
    </div>
  );
}
