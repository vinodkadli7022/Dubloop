"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Archive, Eye, Play, ShieldAlert, Upload } from "lucide-react";
import { Badge, Card, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { GAME_TYPE_LABELS } from "@/config/env";
import { studioService } from "@/services/analytics";
import { gamesService } from "@/services/games";
import { formatPct } from "@/utils/cn";

export default function StudioContentPage() {
  const qc = useQueryClient();
  const [status, setStatus] = useState("all");
  const [search, setSearch] = useState("");
  const [previewId, setPreviewId] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<{ tone: "ok" | "err"; text: string } | null>(null);

  const listQ = useQuery({
    queryKey: ["studio-content", status, search],
    queryFn: () => gamesService.studioListGames({ status, search: search || undefined }),
  });

  const previewQ = useQuery({
    queryKey: ["studio-preview", previewId],
    queryFn: () => gamesService.studioPreview(previewId!),
    enabled: !!previewId,
  });

  const publishMut = useMutation({
    mutationFn: (id: string) => studioService.publishGame(id),
    onSuccess: () => {
      setActionMsg({ tone: "ok", text: "Game passed mandatory gates and was published." });
      void qc.invalidateQueries({ queryKey: ["studio-content"] });
    },
    onError: (err) => {
      setActionMsg({ tone: "err", text: (err as Error).message });
    },
  });

  const archiveMut = useMutation({
    mutationFn: (id: string) => studioService.archiveGame(id),
    onSuccess: () => {
      setActionMsg({ tone: "ok", text: "Game archived and removed from public feed." });
      void qc.invalidateQueries({ queryKey: ["studio-content"] });
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">Content Library</h1>
          <p className="text-sm text-[#98A3AD]">
            Unpublished or rejected games never appear in DubLoop Play. Mandatory gates block forced publication.
          </p>
        </div>
        <div className="flex gap-2">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search games..."
            className="rounded-lg border border-[#2C353D] bg-[#121619] px-3 py-2 text-xs text-[#F2F5F7]"
          />
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="rounded-lg border border-[#2C353D] bg-[#121619] px-3 py-2 text-xs font-mono text-[#F2F5F7]"
          >
            <option value="all">All statuses</option>
            <option value="published">Published</option>
            <option value="needs_review">Needs Review</option>
            <option value="rejected">Rejected</option>
            <option value="archived">Archived</option>
          </select>
        </div>
      </div>

      {actionMsg && (
        <div
          className={`flex items-center gap-2 rounded-xl border px-4 py-2.5 text-xs ${
            actionMsg.tone === "ok"
              ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-200"
              : "border-rose-500/30 bg-rose-500/10 text-rose-200"
          }`}
        >
          {actionMsg.tone === "err" && <ShieldAlert className="h-4 w-4 shrink-0" />}
          <span>{actionMsg.text}</span>
        </div>
      )}

      {listQ.isLoading && <Skeleton className="h-72 rounded-2xl" />}
      {listQ.isError && <ErrorBanner message={(listQ.error as Error).message} onRetry={() => void listQ.refetch()} />}

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-8 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#242B31] bg-[#161B20] font-mono text-[10px] uppercase text-[#66717B]">
              <tr>
                <th className="px-4 py-3">Title</th>
                <th className="px-3 py-3">Format</th>
                <th className="px-3 py-3">Status</th>
                <th className="px-3 py-3 text-right">Quality</th>
                <th className="px-3 py-3 text-right">Plays</th>
                <th className="px-3 py-3 text-right">Comp.</th>
                <th className="px-3 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1D2328]">
              {(listQ.data?.items || []).map((g) => (
                <tr key={g.id} className="hover:bg-[#161B20]/60">
                  <td className="px-4 py-3">
                    <p className="font-medium text-[#F2F5F7] line-clamp-1">{g.title}</p>
                    <p className="font-mono text-[10px] text-[#66717B]">
                      {g.category} · v{g.version_number || 1} ·{" "}
                      <span className={g.provider === "groq" && !g.is_fixture ? "text-[#5EEAD4]" : "text-amber-300"}>
                        {g.provider === "groq" && !g.is_fixture ? "GROQ" : g.is_fixture ? "FIXTURE" : "CURATED"}
                      </span>
                    </p>
                  </td>
                  <td className="px-3 py-3 text-[#98A3AD]">{GAME_TYPE_LABELS[g.game_type] || g.game_type}</td>
                  <td className="px-3 py-3">
                    <Badge
                      tone={
                        g.status === "published"
                          ? "emerald"
                          : g.status === "rejected"
                          ? "rose"
                          : "amber"
                      }
                    >
                      {g.status}
                    </Badge>
                  </td>
                  <td className="px-3 py-3 text-right font-mono tabular-nums text-[#F2F5F7]">
                    {g.quality_score ?? "—"}
                  </td>
                  <td className="px-3 py-3 text-right font-mono text-[#98A3AD]">{g.plays_count}</td>
                  <td className="px-3 py-3 text-right font-mono text-[#98A3AD]">{formatPct(g.completion_rate, 0)}</td>
                  <td className="px-3 py-3">
                    <div className="flex items-center justify-end gap-1">
                      <button
                        title="Preview content"
                        onClick={() => setPreviewId(g.id)}
                        className="rounded p-1.5 text-[#98A3AD] hover:bg-[#1F262C] hover:text-[#F2F5F7]"
                      >
                        <Eye className="h-3.5 w-3.5" />
                      </button>
                      {g.status !== "published" && (
                        <button
                          title="Attempt publish (enforces gates)"
                          onClick={() => publishMut.mutate(g.id)}
                          className="rounded p-1.5 text-[#98A3AD] hover:bg-[#1F262C] hover:text-emerald-300"
                        >
                          <Upload className="h-3.5 w-3.5" />
                        </button>
                      )}
                      {g.status === "published" && (
                        <Link
                          href={`/play/${g.id}`}
                          className="rounded p-1.5 text-[#98A3AD] hover:bg-[#1F262C] hover:text-[#C8FF3E]"
                          title="Play live"
                        >
                          <Play className="h-3.5 w-3.5" />
                        </Link>
                      )}
                      <button
                        title="Archive"
                        onClick={() => archiveMut.mutate(g.id)}
                        className="rounded p-1.5 text-[#98A3AD] hover:bg-[#1F262C] hover:text-rose-300"
                      >
                        <Archive className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>

        <Card className="lg:col-span-4 p-5 space-y-3">
          <h2 className="font-display text-sm font-semibold">Operator Content Preview</h2>
          {!previewId ? (
            <p className="text-xs text-[#98A3AD]">Click the eye icon on any game to inspect its full structured JSON payload (including verified answers).</p>
          ) : previewQ.isLoading ? (
            <Skeleton className="h-48" />
          ) : previewQ.data ? (
            <div className="space-y-3">
              <div className="space-y-1">
                <p className="font-semibold text-sm text-[#F2F5F7]">{previewQ.data.title}</p>
                <p className="text-xs text-[#98A3AD]">{previewQ.data.generation_reason}</p>
              </div>
              <pre className="max-h-96 overflow-auto rounded-xl border border-[#242B31] bg-[#0B0D0E] p-3 font-mono text-[11px] text-[#B6C2CC]">
                {JSON.stringify(previewQ.data.content, null, 2)}
              </pre>
            </div>
          ) : null}
        </Card>
      </div>
    </div>
  );
}
