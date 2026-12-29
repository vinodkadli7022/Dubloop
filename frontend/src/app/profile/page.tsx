"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Award, Bookmark, LogOut, Trash2 } from "lucide-react";
import { PlayNavbar } from "@/components/navigation/PlayNavbar";
import { Badge, Button, Card, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { authService } from "@/services/auth";
import { useSessionStore } from "@/stores/session-store";
import { formatMs } from "@/utils/cn";

export default function ProfilePage() {
  const { user, logout } = useSessionStore();
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ["profile-summary", user?.id],
    queryFn: () => authService.getProfile(),
  });

  const handleDelete = async () => {
    if (!window.confirm("Anonymize and delete your DubLoop account? This cannot be undone.")) return;
    await authService.deleteAccount();
    window.location.href = "/";
  };

  return (
    <div className="min-h-screen bg-[#0B0D0E] pb-24 md:pb-12">
      <PlayNavbar />
      <main className="mx-auto max-w-5xl px-4 sm:px-6 py-8 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <h1 className="font-display text-3xl font-bold tracking-tight">
              {user ? user.display_name : "Guest Profile"}
            </h1>
            <p className="text-sm text-[#98A3AD]">
              {user
                ? `${user.email} · role: ${user.role}`
                : "Playing as guest — sign in to persist history across devices and customize preferences."}
            </p>
          </div>
          <div className="flex items-center gap-2">
            {user ? (
              <>
                <Button size="sm" variant="secondary" onClick={() => void logout()}>
                  <LogOut className="h-3.5 w-3.5" />
                  Sign out
                </Button>
                <Button size="sm" variant="danger" onClick={() => void handleDelete()}>
                  <Trash2 className="h-3.5 w-3.5" />
                  Delete account
                </Button>
              </>
            ) : (
              <Link href="/auth/login">
                <Button size="sm">Sign in / Register</Button>
              </Link>
            )}
          </div>
        </div>

        {isLoading && <Skeleton className="h-64 rounded-2xl" />}
        {isError && <ErrorBanner message={(error as Error).message} onRetry={() => void refetch()} />}

        {data && (
          <>
            <div className="grid gap-4 sm:grid-cols-4">
              {[
                { label: "Games Played", val: data.games_played },
                { label: "Completed", val: data.games_completed },
                { label: "Avg Score", val: `${data.average_score_pct}%` },
                { label: "Bookmarked", val: data.bookmarked_game_ids.length },
              ].map((stat) => (
                <Card key={stat.label} className="p-4 space-y-1">
                  <p className="font-mono text-[11px] uppercase text-[#66717B]">{stat.label}</p>
                  <p className="font-display text-2xl font-bold tabular-nums text-[#F2F5F7]">
                    {stat.val}
                  </p>
                </Card>
              ))}
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <Card className="p-5 space-y-4">
                <h2 className="font-display text-lg font-semibold flex items-center gap-2">
                  <Award className="h-5 w-5 text-[#C8FF3E]" />
                  Rule-Based Achievements
                </h2>
                <div className="space-y-2.5">
                  {data.achievements.map((a) => (
                    <div
                      key={a.code}
                      className="flex items-center justify-between gap-3 rounded-xl border border-[#242B31] bg-[#161B20] p-3"
                    >
                      <div>
                        <p className="text-sm font-semibold text-[#F2F5F7]">{a.title}</p>
                        <p className="text-xs text-[#98A3AD]">{a.description}</p>
                      </div>
                      <Badge tone={a.earned ? "lime" : "neutral"}>
                        {a.earned ? "Earned" : a.progress}
                      </Badge>
                    </div>
                  ))}
                </div>
              </Card>

              <Card className="p-5 space-y-4">
                <h2 className="font-display text-lg font-semibold flex items-center gap-2">
                  <Bookmark className="h-5 w-5 text-amber-300" />
                  Recent History
                </h2>
                {data.recent_history.length === 0 ? (
                  <p className="text-sm text-[#98A3AD]">
                    No gameplay sessions recorded yet.{" "}
                    <Link href="/play" className="text-[#C8FF3E] hover:underline">
                      Start a game
                    </Link>
                    .
                  </p>
                ) : (
                  <div className="space-y-2">
                    {data.recent_history.slice(0, 8).map((h) => (
                      <Link
                        key={h.session_id}
                        href={`/play/${h.game_id}`}
                        className="flex items-center justify-between gap-3 rounded-xl border border-[#242B31] bg-[#161B20] px-3 py-2.5 hover:border-[#323C45]"
                      >
                        <div className="min-w-0">
                          <p className="truncate text-sm font-medium text-[#F2F5F7]">{h.game_title}</p>
                          <p className="font-mono text-[11px] text-[#66717B]">
                            {h.category} · {formatMs(h.duration_ms)}
                          </p>
                        </div>
                        <Badge tone={h.status === "completed" ? "emerald" : "amber"}>
                          {h.score}/{h.total_questions}
                        </Badge>
                      </Link>
                    ))}
                  </div>
                )}
              </Card>
            </div>
          </>
        )}
      </main>
    </div>
  );
}
