"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { ArrowLeft, Clock, ExternalLink, ShieldCheck } from "lucide-react";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { GameRenderer } from "@/components/games/GameRenderer";
import { ResultScreen } from "@/components/games/ResultScreen";
import { Timer } from "@/components/games/Timer";
import { ColdStartNotice } from "@/components/ui/ColdStartNotice";
import { Badge, Card, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { GAME_TYPE_LABELS } from "@/config/env";
import { gamesService } from "@/services/games";
import { eventsService } from "@/services/events";
import type {
  CompleteSessionResponse,
  GameCard,
  GameDetail,
  StartSessionResponse,
} from "@/types/api";
import { formatDuration } from "@/utils/cn";
import {
  formatQualityLabel,
  formatSourcePublisher,
  getProvenanceDisplay,
  isValidExternalUrl,
  QUALITY_SCORE_TOOLTIP,
} from "@/utils/labels";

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
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const startedAtRef = useRef<number>(Date.now());
  const finishingRef = useRef<boolean>(false);

  const initSession = useCallback(
    async (isReplay = false) => {
      setLoading(true);
      setError(null);
      setResult(null);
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

  // Pre-select the next eligible game so "Next Game" flows straight into play without bouncing to /play.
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

  const prov = detail ? getProvenanceDisplay(detail) : null;

  return (
    <div className="min-h-screen bg-[#0B0D0E] pb-24 md:pb-12">
      <PlayNavbar />

      <main className="mx-auto max-w-3xl px-4 sm:px-6 py-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link
            href="/play"
            className="inline-flex min-h-[40px] items-center gap-1.5 text-sm text-[#A8B3BD] hover:text-[#F2F5F7]"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Feed
          </Link>

          {session && !result && (
            <Timer
              totalSeconds={session.content.time_limit_seconds || Math.max(60, (session.content.estimated_duration_seconds || 45) * 2)}
              running={!result}
              label="limit"
              onExpire={() => void handleFinish()}
            />
          )}
        </div>

        <ColdStartNotice active={loading} />
        {loading && <Skeleton className="h-96 w-full rounded-2xl" />}

        {error && <ErrorBanner message={error} onRetry={() => void initSession(false)} />}

        {!loading && !error && detail && (
          <>
            <header className="space-y-2.5">
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone="lime">{GAME_TYPE_LABELS[detail.game_type] || detail.game_type}</Badge>
                <Badge tone="neutral">{detail.category}</Badge>
                <Badge tone="neutral">{detail.difficulty}</Badge>
                {prov && (
                  <Badge tone={prov.tone}>
                    <span title={prov.title}>{prov.label}</span>
                  </Badge>
                )}
                {detail.quality_score !== null && (
                  <span title={QUALITY_SCORE_TOOLTIP}>
                    <Badge tone="emerald">
                      <ShieldCheck className="h-3 w-3" />
                      {formatQualityLabel(detail.quality_score)}
                    </Badge>
                  </span>
                )}
              </div>
              <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">
                {detail.title}
              </h1>
              <p className="inline-flex items-center gap-1.5 font-mono text-xs text-[#A8B3BD]">
                <Clock className="h-3.5 w-3.5" />
                Est. play time: {formatDuration(detail.estimated_duration_seconds)}
                {session?.content.time_limit_seconds
                  ? ` · Absolute limit: ${session.content.time_limit_seconds}s`
                  : ""}
              </p>
            </header>

            <Card className="p-5 sm:p-7">
              {result ? (
                <ResultScreen
                  result={result}
                  gameId={detail.id}
                  gameVersionId={detail.version_id}
                  impressionId={impressionId}
                  nextGameHref={nextGameHref}
                  nextGameTitle={nextGame?.title}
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
            </Card>

            {/* Evidence transparency strip */}
            {detail.evidence_summary?.length > 0 && !result && (
              <Card className="p-4 space-y-2.5">
                <p className="font-mono text-[11px] uppercase tracking-wider text-[#8A96A1]">
                  Verified Source References
                </p>
                <ul className="space-y-2">
                  {detail.evidence_summary.map((ev) => (
                    <li
                      key={ev.id}
                      className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#A8B3BD]"
                    >
                      <span className="font-medium text-[#E2E8ED]">
                        {formatSourcePublisher(ev.source_name)} — {ev.title}
                      </span>
                      {isValidExternalUrl(ev.source_url) && (
                        <a
                          href={ev.source_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 font-mono text-[#5EEAD4] hover:underline"
                        >
                          Open source
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </li>
                  ))}
                </ul>
              </Card>
            )}
          </>
        )}
      </main>
    </div>
  );
}
