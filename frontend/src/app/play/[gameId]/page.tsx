"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { ArrowLeft, ChevronDown, Clock, ExternalLink } from "lucide-react";
import { GameRenderer } from "@/components/games/GameRenderer";
import { ResultScreen } from "@/components/games/ResultScreen";
import { Timer } from "@/components/games/Timer";
import { ColdStartNotice } from "@/components/ui/ColdStartNotice";
import { Card, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { getFormatTheme } from "@/config/env";
import { gamesService } from "@/services/games";
import { eventsService } from "@/services/events";
import type {
  CompleteSessionResponse,
  GameCard,
  GameDetail,
  StartSessionResponse,
} from "@/types/api";
import { getDisplayTitle } from "@/utils/artwork";
import { cn, formatDuration } from "@/utils/cn";
import { formatSourcePublisher, isValidExternalUrl } from "@/utils/labels";

export default function PlayGamePage() {
  const params = useParams<{ gameId: string }>();
  const searchParams = useSearchParams();
  const gameId = params.gameId;
  const impressionId = searchParams.get("imp");
  const categoryFilter = searchParams.get("cat") || undefined;

  const [detail, setDetail] = useState<GameDetail | null>(null);
  const [session, setSession] = useState<StartSessionResponse | null>(null);
  const [result, setResult] = useState<CompleteSessionResponse | null>(null);
  const [nextGame, setNextGame] = useState<GameCard | null>(null);
  const [showSources, setShowSources] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const startedAtRef = useRef<number>(Date.now());
  const finishingRef = useRef<boolean>(false);

  const initSession = useCallback(
    async (isReplay = false) => {
      setLoading(true);
      setError(null);
      setResult(null);
      setShowSources(false);
      finishingRef.current = false;
      try {
        const [d, s] = await Promise.all([
          gamesService.getDetail(gameId),
          gamesService.startSession(gameId, impressionId, isReplay),
        ]);
        setDetail(d);
        setSession(s);
        startedAtRef.current = Date.now();
      } catch (err) {
        setError((err as Error).message || "Could not start game session.");
      } finally {
        setLoading(false);
      }
    },
    [gameId, impressionId],
  );

  useEffect(() => {
    void initSession(false);
  }, [initSession]);

  useEffect(() => {
    let active = true;
    gamesService
      .getFeed({ category: categoryFilter, limit: 20 })
      .then((feed) => {
        if (!active) return;
        const candidate = feed.find((g) => g.id !== gameId) || null;
        if (candidate) {
          setNextGame(candidate);
        } else if (categoryFilter) {
          return gamesService.getFeed({ limit: 20 }).then((allFeed) => {
            if (!active) return;
            setNextGame(allFeed.find((g) => g.id !== gameId) || null);
          });
        } else {
          setNextGame(null);
        }
      })
      .catch(() => {
        if (active) setNextGame(null);
      });
    return () => {
      active = false;
    };
  }, [gameId, categoryFilter]);

  const handleFinish = useCallback(async () => {
    if (!session || result || finishingRef.current) return;
    finishingRef.current = true;
    try {
      const durationMs = Math.max(500, Date.now() - startedAtRef.current);
      const comp = await gamesService.completeSession(session.session_id, durationMs);
      setResult(comp);
      void eventsService.flush();
    } catch (err) {
      finishingRef.current = false;
      setError((err as Error).message || "Could not complete session.");
    }
  }, [session, result]);

  const nextGameHref = nextGame
    ? `/play/${nextGame.id}?${new URLSearchParams({
        ...(nextGame.impression_id ? { imp: nextGame.impression_id } : {}),
        ...(categoryFilter ? { cat: categoryFilter } : {}),
      }).toString()}`
    : null;

  const theme = getFormatTheme(detail?.game_type || session?.content.game_type || "multiple_choice");
  const displayTitle = detail ? getDisplayTitle(detail.title) : "Loading game...";

  return (
    <div className="min-h-screen bg-[#0B0D12] pb-12">
      {/* Immersive minimal top bar */}
      <header className="sticky top-0 z-40 border-b border-[#2A3040]/80 bg-[#0B0D12]/92 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-3xl items-center justify-between gap-3 px-4 sm:px-6">
          <Link
            href="/play"
            className="inline-flex min-h-[40px] shrink-0 items-center gap-1.5 rounded-xl border border-[#2A3040] bg-[#151923] px-3 text-xs font-semibold text-[#AAB2C5] hover:border-[#374056] hover:text-[#F8FAFC] transition-colors"
            aria-label="Exit game and return to feed"
          >
            <ArrowLeft className="h-4 w-4" />
            <span className="hidden sm:inline">Exit</span>
          </Link>

          <div className="min-w-0 flex-1 text-center">
            <p className="text-[11px] font-semibold tracking-wide" style={{ color: theme.accent }}>
              {theme.label}
            </p>
            <p className="font-display text-sm font-bold text-[#F8FAFC] truncate">
              {displayTitle}
            </p>
          </div>

          <div className="shrink-0">
            {session && !result ? (
              <Timer
                totalSeconds={
                  session.content.time_limit_seconds ||
                  Math.max(60, (session.content.estimated_duration_seconds || 45) * 2)
                }
                running={!result}
                label="limit"
                onExpire={() => void handleFinish()}
              />
            ) : (
              <span className="inline-block w-14" aria-hidden="true" />
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-4 sm:px-6 pt-6 sm:pt-8 space-y-6">
        <ColdStartNotice active={loading} />
        {loading && <Skeleton className="h-[420px] w-full rounded-3xl" />}

        {error && <ErrorBanner message={error} onRetry={() => void initSession(false)} />}

        {!loading && !error && detail && (
          <>
            {!result && (
              <div className="flex flex-wrap items-center justify-center gap-2 text-xs text-[#7C879E]">
                <span className="capitalize">{detail.category}</span>
                <span>·</span>
                <span className="capitalize">{detail.difficulty}</span>
                <span>·</span>
                <span className="inline-flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5" />
                  Est. {formatDuration(detail.estimated_duration_seconds)}
                </span>
              </div>
            )}

            <div
              className="rounded-3xl border bg-[#151923] p-5 sm:p-8 transition-all"
              style={{ borderColor: result ? "#2A3040" : theme.border }}
            >
              {result ? (
                <ResultScreen
                  result={result}
                  gameId={detail.id}
                  gameVersionId={detail.version_id}
                  impressionId={impressionId}
                  nextGameHref={nextGameHref}
                  nextGameTitle={nextGame ? getDisplayTitle(nextGame.title) : null}
                  evidence={detail.evidence_summary}
                  onReplay={() => void initSession(true)}
                />
              ) : (
                session && (
                  <GameRenderer
                    content={session.content}
                    onSubmitAnswer={(itemId, answer) =>
                      gamesService.submitAnswer(session.session_id, itemId, answer)
                    }
                    onFinish={() => void handleFinish()}
                  />
                )
              )}
            </div>

            {detail.evidence_summary?.length > 0 && !result && (
              <Card className="p-4">
                <button
                  type="button"
                  onClick={() => setShowSources((v) => !v)}
                  aria-expanded={showSources}
                  className="flex w-full items-center justify-between text-xs font-medium text-[#AAB2C5] hover:text-[#F8FAFC]"
                >
                  <span>Source references ({detail.evidence_summary.length})</span>
                  <ChevronDown
                    className={cn("h-4 w-4 transition-transform duration-150", showSources && "rotate-180")}
                  />
                </button>
                {showSources && (
                  <ul className="mt-3 space-y-2 border-t border-[#2A3040] pt-3 animate-dl-fade-up">
                    {detail.evidence_summary.map((ev) => (
                      <li
                        key={ev.id}
                        className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#AAB2C5]"
                      >
                        <span className="font-medium text-[#F8FAFC]">
                          {formatSourcePublisher(ev.source_name)} — {ev.title}
                        </span>
                        {isValidExternalUrl(ev.source_url) && (
                          <a
                            href={ev.source_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 text-[#2DE2B6] hover:underline"
                          >
                            Source
                            <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </Card>
            )}
          </>
        )}
      </main>
    </div>
  );
}
