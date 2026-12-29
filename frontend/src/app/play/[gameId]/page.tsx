"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { ArrowLeft, ExternalLink, ShieldCheck } from "lucide-react";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { GameRenderer } from "@/components/games/GameRenderer";
import { ResultScreen } from "@/components/games/ResultScreen";
import { Timer } from "@/components/games/Timer";
import { Badge, Card, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { GAME_TYPE_LABELS } from "@/config/env";
import { gamesService } from "@/services/games";
import { eventsService } from "@/services/events";
import type {
  CompleteSessionResponse,
  GameDetail,
  StartSessionResponse,
} from "@/types/api";

export default function PlayGamePage() {
  const params = useParams<{ gameId: string }>();
  const searchParams = useSearchParams();
  const gameId = params.gameId;
  const impressionId = searchParams.get("imp");

  const [detail, setDetail] = useState<GameDetail | null>(null);
  const [session, setSession] = useState<StartSessionResponse | null>(null);
  const [result, setResult] = useState<CompleteSessionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const startedAtRef = useRef<number>(Date.now());

  const initSession = useCallback(
    async (isReplay = false) => {
      setLoading(true);
      setError(null);
      setResult(null);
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

  const handleFinish = useCallback(async () => {
    if (!session || result) return;
    try {
      const durationMs = Math.max(500, Date.now() - startedAtRef.current);
      const comp = await gamesService.completeSession(session.session_id, durationMs);
      setResult(comp);
      void eventsService.flush();
    } catch (err) {
      setError((err as Error).message || "Could not complete session.");
    }
  }, [session, result]);

  return (
    <div className="min-h-screen bg-[#0B0D0E] pb-24 md:pb-12">
      <PlayNavbar />

      <main className="mx-auto max-w-3xl px-4 sm:px-6 py-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link
            href="/play"
            className="inline-flex items-center gap-1.5 text-sm text-[#98A3AD] hover:text-[#F2F5F7]"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Feed
          </Link>

          {session && !result && (
            <Timer
              totalSeconds={session.content.time_limit_seconds || 90}
              running={!result}
              onExpire={() => void handleFinish()}
            />
          )}
        </div>

        {loading && <Skeleton className="h-96 w-full rounded-2xl" />}

        {error && <ErrorBanner message={error} onRetry={() => void initSession(false)} />}

        {!loading && !error && detail && (
          <>
            <header className="space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone="lime">{GAME_TYPE_LABELS[detail.game_type] || detail.game_type}</Badge>
                <Badge tone="neutral">{detail.category}</Badge>
                <Badge tone="neutral">{detail.difficulty}</Badge>
                {detail.provider === "groq" && !detail.is_fixture ? (
                  <Badge tone="cyan">GROQ LIVE</Badge>
                ) : detail.provider === "gemini" && !detail.is_fixture ? (
                  <Badge tone="cyan">GEMINI LIVE</Badge>
                ) : detail.is_fixture ? (
                  <Badge tone="amber">FIXTURE</Badge>
                ) : (
                  <Badge tone="neutral">CURATED</Badge>
                )}
                {detail.quality_score !== null && (
                  <Badge tone="emerald">
                    <ShieldCheck className="h-3 w-3" />
                    Quality {detail.quality_score}
                  </Badge>
                )}
              </div>
              <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">
                {detail.title}
              </h1>
            </header>

            <Card className="p-5 sm:p-7">
              {result ? (
                <ResultScreen
                  result={result}
                  gameId={detail.id}
                  gameVersionId={detail.version_id}
                  impressionId={impressionId}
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
            {detail.evidence_summary?.length > 0 && (
              <Card className="p-4 space-y-2">
                <p className="font-mono text-[11px] uppercase tracking-wider text-[#66717B]">
                  Grounded Evidence Sources
                </p>
                <ul className="space-y-1.5">
                  {detail.evidence_summary.map((ev) => (
                    <li
                      key={ev.id}
                      className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#98A3AD]"
                    >
                      <span className="font-medium text-[#E2E8ED]">{ev.title}</span>
                      <a
                        href={ev.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 font-mono text-[#5EEAD4] hover:underline"
                      >
                        {ev.source_name}
                        <ExternalLink className="h-3 w-3" />
                      </a>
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
