"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Lock } from "lucide-react";
import { StudioSidebar } from "@/components/navigation/StudioSidebar";
import { Badge, Button, Card } from "@/components/ui/primitives";
import { studioService } from "@/services/analytics";
import { useSessionStore } from "@/stores/session-store";

export default function StudioLayout({ children }: { children: React.ReactNode }) {
  const { user, checked } = useSessionStore();
  const { data: liveStatus } = useQuery({
    queryKey: ["health-live"],
    queryFn: () => studioService.getLiveStatus(),
    staleTime: 60_000,
  });

  if (!checked) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0B0D0E] text-sm text-[#98A3AD]">
        Checking operator access...
      </div>
    );
  }

  if (!user || user.role !== "operator") {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0B0D0E] p-6">
        <Card className="max-w-md w-full p-7 text-center space-y-4">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-[#C8FF3E]/12 text-[#C8FF3E]">
            <Lock className="h-6 w-6" />
          </div>
          <h1 className="font-display text-2xl font-bold">Operator Access Required</h1>
          <p className="text-sm text-[#98A3AD]">
            DubLoop Studio controls trend ingestion, AI generation, evaluation gates, experiments,
            and learning updates. Sign in with an operator account to continue.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
            <Link href="/auth/login">
              <Button>Sign in as Operator</Button>
            </Link>
            <Link href="/play">
              <Button variant="secondary">Back to Play</Button>
            </Link>
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#0B0D0E] flex flex-col lg:flex-row">
      <StudioSidebar />
      <div className="flex-1 min-w-0 flex flex-col">
        {liveStatus && (
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#242B31] bg-[#101417] px-4 sm:px-6 py-2 text-xs">
            <div className="flex items-center gap-2">
              {liveStatus.demo_mode ? (
                <>
                  <AlertTriangle className="h-3.5 w-3.5 text-amber-300" />
                  <span className="text-amber-200 font-medium">
                    Offline Demonstration Mode — LLM provider: <code className="font-mono">fixture</code> (deterministic outputs, NOT live LLM calls)
                  </span>
                </>
              ) : (
                <span className="text-emerald-300 font-medium">
                  Live LLM Provider Active: <code className="font-mono">{liveStatus.llm_provider}</code>
                </span>
              )}
            </div>
            <Badge tone="neutral">v{liveStatus.version} · {liveStatus.environment}</Badge>
          </div>
        )}
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1400px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
