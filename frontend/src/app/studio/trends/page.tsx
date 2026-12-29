"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, Plus, RefreshCw, Sparkles } from "lucide-react";
import { Badge, Button, Card, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { trendsService } from "@/services/trends";
import type { TrendDetail } from "@/types/api";
import { formatRelativeTime } from "@/utils/cn";

export default function StudioTrendsPage() {
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [showManual, setShowManual] = useState(false);
  const [title, setTitle] = useState("");
  const [desc, setDesc] = useState("");
  const [cat, setCat] = useState("technology");
  const [sourceUrl, setSourceUrl] = useState("");
  const [ingestMsg, setIngestMsg] = useState<string | null>(null);

  const trendsQ = useQuery({
    queryKey: ["studio-trends"],
    queryFn: () => trendsService.list(),
  });

  const detailQ = useQuery({
    queryKey: ["studio-trend-detail", selectedId],
    queryFn: () => trendsService.getDetail(selectedId!),
    enabled: !!selectedId,
  });

  const ingestMut = useMutation({
    mutationFn: (includeLive: boolean) => trendsService.ingest(includeLive),
    onSuccess: (res) => {
      setIngestMsg(
        `Ingested ${res.observations_inserted} new observation(s) (${res.observations_skipped_duplicate} duplicates skipped) from ${res.sources_queried.join(", ")}.`,
      );
      void qc.invalidateQueries({ queryKey: ["studio-trends"] });
    },
  });

  const manualMut = useMutation({
    mutationFn: () =>
      trendsService.createManual({
        title,
        description: desc,
        category: cat,
        source_url: sourceUrl || undefined,
      }),
    onSuccess: (topic) => {
      setShowManual(false);
      setTitle("");
      setDesc("");
      setSourceUrl("");
      setSelectedId(topic.id);
      void qc.invalidateQueries({ queryKey: ["studio-trends"] });
    },
  });

  const detail: TrendDetail | undefined = detailQ.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">
            Trend Intelligence
          </h1>
          <p className="text-sm text-[#98A3AD]">
            Explainable topic scoring using recency, source diversity, source quality & novelty. No fabricated search volumes.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="secondary" onClick={() => setShowManual((v) => !v)}>
            <Plus className="h-3.5 w-3.5" />
            Add Manual Topic
          </Button>
          <Button
            size="sm"
            variant="secondary"
            disabled={ingestMut.isPending}
            onClick={() => ingestMut.mutate(false)}
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Ingest Fixtures
          </Button>
          <Button
            size="sm"
            disabled={ingestMut.isPending}
            onClick={() => ingestMut.mutate(true)}
          >
            Ingest Public Live
          </Button>
        </div>
      </div>

      {ingestMsg && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-200">
          {ingestMsg}
        </div>
      )}

      {showManual && (
        <Card className="p-5 space-y-3">
          <h2 className="font-display text-sm font-semibold">Create Manual Topic Brief</h2>
          <div className="grid gap-3 md:grid-cols-2">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Topic title"
              className="rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3 py-2 text-sm text-[#F2F5F7]"
            />
            <select
              value={cat}
              onChange={(e) => setCat(e.target.value)}
              className="rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3 py-2 text-sm text-[#F2F5F7]"
            >
              {["science", "technology", "space", "nature", "history", "sports", "geography", "language"].map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <textarea
            value={desc}
            onChange={(e) => setDesc(e.target.value)}
            placeholder="Factual evidence summary excerpt (used to ground generated questions)..."
            rows={3}
            className="w-full rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3 py-2 text-sm text-[#F2F5F7]"
          />
          <input
            value={sourceUrl}
            onChange={(e) => setSourceUrl(e.target.value)}
            placeholder="Optional public reference URL (https://...)"
            className="w-full rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3 py-2 text-sm text-[#F2F5F7]"
          />
          <div className="flex gap-2">
            <Button size="sm" disabled={!title.trim() || manualMut.isPending} onClick={() => manualMut.mutate()}>
              Save Topic
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setShowManual(false)}>
              Cancel
            </Button>
          </div>
        </Card>
      )}

      {trendsQ.isLoading && <Skeleton className="h-72 rounded-2xl" />}
      {trendsQ.isError && <ErrorBanner message={(trendsQ.error as Error).message} onRetry={() => void trendsQ.refetch()} />}

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#242B31] bg-[#161B20] font-mono text-[10px] uppercase text-[#66717B]">
              <tr>
                <th className="px-4 py-3">Topic</th>
                <th className="px-3 py-3">Category</th>
                <th className="px-3 py-3 text-right">Score</th>
                <th className="px-3 py-3 text-right">Sources</th>
                <th className="px-3 py-3 text-right">Games</th>
                <th className="px-3 py-3 text-right">Observed</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1D2328]">
              {(trendsQ.data || []).map((t) => (
                <tr
                  key={t.id}
                  onClick={() => setSelectedId(t.id)}
                  className={`cursor-pointer hover:bg-[#161B20]/80 ${selectedId === t.id ? "bg-[#C8FF3E]/8" : ""}`}
                >
                  <td className="px-4 py-3">
                    <p className="font-medium text-[#F2F5F7] line-clamp-1">{t.title}</p>
                    <p className="font-mono text-[10px] text-[#66717B]">
                      {t.is_fixture ? "fixture" : "live/manual"} · conf {Math.round(t.confidence * 100)}%
                    </p>
                  </td>
                  <td className="px-3 py-3">
                    <Badge tone="neutral">{t.category}</Badge>
                  </td>
                  <td className="px-3 py-3 text-right font-mono font-semibold tabular-nums text-[#C8FF3E]">
                    {t.trend_score.toFixed(1)}
                  </td>
                  <td className="px-3 py-3 text-right font-mono text-[#98A3AD]">{t.independent_source_count}</td>
                  <td className="px-3 py-3 text-right font-mono text-[#98A3AD]">{t.generated_games_count}</td>
                  <td className="px-3 py-3 text-right font-mono text-[#66717B]">{formatRelativeTime(t.last_seen_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>

        <Card className="lg:col-span-5 p-5 space-y-4">
          {!selectedId ? (
            <p className="text-sm text-[#98A3AD]">
              Select any topic row to inspect its scoring breakdown, observations, evidence links, and launch game generation.
            </p>
          ) : detailQ.isLoading ? (
            <Skeleton className="h-48" />
          ) : detail ? (
            <>
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <Badge tone={detail.is_fixture ? "amber" : "emerald"}>
                    {detail.is_fixture ? "Fixture" : "Live / Manual"}
                  </Badge>
                  <Badge tone="neutral">{detail.category}</Badge>
                </div>
                <h2 className="font-display text-lg font-bold text-[#F2F5F7]">{detail.title}</h2>
                <p className="text-xs text-[#98A3AD] leading-relaxed">{detail.summary}</p>
              </div>

              <div className="grid grid-cols-2 gap-2">
                {Object.entries(detail.score_components).map(([k, v]) => (
                  <div key={k} className="rounded-lg border border-[#242B31] bg-[#161B20] px-3 py-2">
                    <p className="font-mono text-[10px] uppercase text-[#66717B]">{k.replaceAll("_", " ")}</p>
                    <p className="font-mono text-sm font-semibold tabular-nums text-[#F2F5F7]">{(v * 100).toFixed(0)}%</p>
                  </div>
                ))}
              </div>

              <p className="font-mono text-[11px] text-[#66717B]">
                Growth indicator: {detail.growth_indicator === null ? "N/A (no prior baseline observed)" : `${(detail.growth_indicator * 100).toFixed(1)}%`}
              </p>

              <div className="space-y-2">
                <p className="font-mono text-[10px] uppercase tracking-wider text-[#66717B]">Evidence & Sources</p>
                {detail.observations.slice(0, 4).map((o) => (
                  <div key={o.id} className="flex items-center justify-between gap-2 rounded-lg border border-[#242B31] px-3 py-2 text-xs">
                    <span className="truncate text-[#D6DFE6]">{o.source}</span>
                    {o.source_url && (
                      <a href={o.source_url} target="_blank" rel="noreferrer" className="text-[#5EEAD4] hover:underline inline-flex items-center gap-1 shrink-0">
                        Source <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                ))}
              </div>

              <Link href={`/studio/generator?topicId=${encodeURIComponent(detail.id)}`} className="block">
                <Button className="w-full">
                  <Sparkles className="h-4 w-4" />
                  Generate Game from Topic
                </Button>
              </Link>
            </>
          ) : null}
        </Card>
      </div>
    </div>
  );
}
