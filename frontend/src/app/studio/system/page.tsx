"use client";

import { useQuery } from "@tanstack/react-query";
import { Activity, RefreshCw } from "lucide-react";
import { Badge, Button, Card, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { studioService } from "@/services/analytics";
import { formatMs } from "@/utils/cn";

export default function StudioSystemHealthPage() {
  const healthQ = useQuery({
    queryKey: ["studio-system-health"],
    queryFn: () => studioService.getSystemHealth(),
    refetchInterval: 15_000,
  });

  const h = healthQ.data as Record<string, any> | undefined;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight flex items-center gap-2.5">
            <Activity className="h-7 w-7 text-[#C8FF3E]" />
            System Health
          </h1>
          <p className="text-sm text-[#98A3AD]">
            Live service checks — degraded states (such as optional Redis in local dev) are reported transparently.
          </p>
        </div>
        <Button size="sm" variant="secondary" onClick={() => void healthQ.refetch()}>
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh Checks
        </Button>
      </div>

      {healthQ.isLoading && <Skeleton className="h-64 rounded-2xl" />}
      {healthQ.isError && <ErrorBanner message={(healthQ.error as Error).message} />}

      {h && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card className="p-4 space-y-2">
              <p className="font-mono text-[10px] uppercase text-[#66717B]">Database</p>
              <Badge tone={h.database?.connected ? "emerald" : "rose"}>
                {h.database?.status} ({h.database?.dialect})
              </Badge>
            </Card>
            <Card className="p-4 space-y-2">
              <p className="font-mono text-[10px] uppercase text-[#66717B]">Redis Cache / RL</p>
              <Badge tone={h.redis?.connected ? "emerald" : "amber"}>
                {h.redis?.status} ({h.redis?.backend})
              </Badge>
            </Card>
            <Card className="p-4 space-y-2">
              <p className="font-mono text-[10px] uppercase text-[#66717B]">Task Worker</p>
              <Badge tone={h.worker?.status === "ok" ? "emerald" : "amber"}>
                {h.worker?.status} ({h.worker?.mode})
              </Badge>
            </Card>
            <Card className="p-4 space-y-2">
              <p className="font-mono text-[10px] uppercase text-[#66717B]">LLM Provider</p>
              <Badge tone={h.llm_provider?.is_fixture_mode ? "amber" : "emerald"}>
                {h.llm_provider?.configured} {h.llm_provider?.is_fixture_mode ? "(fixture)" : ""}
              </Badge>
            </Card>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card className="p-4 space-y-1">
              <p className="font-mono text-[10px] uppercase text-[#66717B]">Queue Depth</p>
              <p className="font-display text-2xl font-bold tabular-nums">{h.queue?.queued_jobs ?? 0}</p>
              <p className="text-[11px] text-[#98A3AD]">{h.queue?.running_jobs ?? 0} running · {h.queue?.failed_jobs ?? 0} failed</p>
            </Card>
            <Card className="p-4 space-y-1">
              <p className="font-mono text-[10px] uppercase text-[#66717B]">HTTP Requests</p>
              <p className="font-display text-2xl font-bold tabular-nums">{h.metrics?.total_http_requests ?? 0}</p>
              <p className="text-[11px] text-[#98A3AD]">Error rate: {((h.metrics?.error_rate ?? 0) * 100).toFixed(2)}%</p>
            </Card>
            <Card className="p-4 space-y-1">
              <p className="font-mono text-[10px] uppercase text-[#66717B]">Avg API Latency</p>
              <p className="font-display text-2xl font-bold tabular-nums">{formatMs(h.metrics?.avg_request_latency_ms)}</p>
            </Card>
            <Card className="p-4 space-y-1">
              <p className="font-mono text-[10px] uppercase text-[#66717B]">Version</p>
              <p className="font-display text-2xl font-bold font-mono">{h.version}</p>
              <p className="text-[11px] text-[#98A3AD]">{h.environment}</p>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="p-5 space-y-3">
              <h2 className="font-display text-base font-semibold">Recent Job Failures</h2>
              {(h.recent_failures || []).length === 0 ? (
                <p className="text-xs text-[#98A3AD]">Zero failed generation jobs recorded.</p>
              ) : (
                <div className="space-y-2">
                  {h.recent_failures.map((f: any) => (
                    <div key={f.id} className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-100">
                      <p className="font-mono font-semibold">{f.error_category}</p>
                      <p>{f.error_message}</p>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            <Card className="p-5 space-y-3">
              <h2 className="font-display text-base font-semibold">Audit Log</h2>
              {(h.audit_logs || []).length === 0 ? (
                <p className="text-xs text-[#98A3AD]">No operator audit actions yet.</p>
              ) : (
                <div className="space-y-2 max-h-72 overflow-y-auto">
                  {h.audit_logs.map((a: any) => (
                    <div key={a.id} className="flex items-center justify-between gap-3 rounded-lg border border-[#242B31] bg-[#161B20] px-3 py-2 text-xs">
                      <span className="font-mono text-[#F2F5F7]">{a.action}</span>
                      <span className="font-mono text-[10px] text-[#66717B]">{a.resource_type}</span>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
