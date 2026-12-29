"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pause, Play, Plus } from "lucide-react";
import { Badge, Button, Card, ErrorBanner, Skeleton } from "@/components/ui/primitives";
import { studioService } from "@/services/analytics";

export default function StudioExperimentsPage() {
  const qc = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [hypothesis, setHypothesis] = useState("");
  const [expType, setExpType] = useState<"online" | "offline">("online");
  const [provenance, setProvenance] = useState<"real" | "synthetic">("real");

  const expsQ = useQuery({
    queryKey: ["studio-experiments"],
    queryFn: () => studioService.listExperiments(),
  });

  const createMut = useMutation({
    mutationFn: () =>
      studioService.createExperiment({
        name,
        hypothesis,
        experiment_type: expType,
        provenance,
        traffic_split: 0.5,
        min_sample_size: 30,
      }),
    onSuccess: () => {
      setShowForm(false);
      setName("");
      setHypothesis("");
      void qc.invalidateQueries({ queryKey: ["studio-experiments"] });
    },
  });

  const startMut = useMutation({
    mutationFn: (id: string) => studioService.startExperiment(id),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["studio-experiments"] }),
  });
  const pauseMut = useMutation({
    mutationFn: (id: string) => studioService.pauseExperiment(id),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["studio-experiments"] }),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <h1 className="font-display text-2xl sm:text-3xl font-bold tracking-tight">Experiments</h1>
          <p className="text-sm text-[#98A3AD]">
            Offline prompt evaluations stay strictly separate from online A/B player experiments.
          </p>
        </div>
        <Button size="sm" onClick={() => setShowForm((v) => !v)}>
          <Plus className="h-4 w-4" />
          New Experiment
        </Button>
      </div>

      {showForm && (
        <Card className="p-5 space-y-3">
          <h2 className="font-display text-sm font-semibold">Define Experiment</h2>
          <div className="grid gap-3 md:grid-cols-3">
            <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Experiment name" className="rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3 py-2 text-sm text-[#F2F5F7]" />
            <select value={expType} onChange={(e) => setExpType(e.target.value as "online" | "offline")} className="rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3 py-2 text-sm text-[#F2F5F7]">
              <option value="online">Online (Player A/B)</option>
              <option value="offline">Offline (Prompt Benchmark)</option>
            </select>
            <select value={provenance} onChange={(e) => setProvenance(e.target.value as "real" | "synthetic")} className="rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3 py-2 text-sm text-[#F2F5F7]">
              <option value="real">Real Traffic</option>
              <option value="synthetic">Synthetic Simulation</option>
            </select>
          </div>
          <textarea value={hypothesis} onChange={(e) => setHypothesis(e.target.value)} placeholder="Testable hypothesis..." rows={2} className="w-full rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3 py-2 text-sm text-[#F2F5F7]" />
          <div className="flex gap-2">
            <Button size="sm" disabled={!name.trim()} onClick={() => createMut.mutate()}>Create</Button>
            <Button size="sm" variant="ghost" onClick={() => setShowForm(false)}>Cancel</Button>
          </div>
        </Card>
      )}

      {expsQ.isLoading && <Skeleton className="h-64 rounded-2xl" />}
      {expsQ.isError && <ErrorBanner message={(expsQ.error as Error).message} onRetry={() => void expsQ.refetch()} />}

      <div className="grid gap-4">
        {(expsQ.data || []).map((exp) => (
          <Card key={exp.id} className="p-5 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={exp.experiment_type === "offline" ? "cyan" : "lime"}>
                    {exp.experiment_type}
                  </Badge>
                  <Badge tone={exp.status === "running" ? "emerald" : exp.status === "paused" ? "amber" : "neutral"}>
                    {exp.status}
                  </Badge>
                  <Badge tone={exp.provenance === "synthetic" ? "amber" : "neutral"}>
                    {exp.provenance}
                  </Badge>
                </div>
                <h2 className="font-display text-lg font-bold text-[#F2F5F7]">{exp.name}</h2>
                <p className="text-xs text-[#98A3AD]">{exp.hypothesis}</p>
              </div>
              <div className="flex gap-2">
                {exp.status !== "running" && (
                  <Button size="sm" variant="secondary" onClick={() => startMut.mutate(exp.id)}>
                    <Play className="h-3.5 w-3.5" /> Start
                  </Button>
                )}
                {exp.status === "running" && (
                  <Button size="sm" variant="secondary" onClick={() => pauseMut.mutate(exp.id)}>
                    <Pause className="h-3.5 w-3.5" /> Pause
                  </Button>
                )}
              </div>
            </div>

            <div className="grid gap-2 sm:grid-cols-4 text-xs font-mono">
              <div className="rounded-lg bg-[#161B20] p-2.5">
                <p className="text-[10px] text-[#66717B]">PRIMARY METRIC</p>
                <p className="text-[#F2F5F7]">{exp.primary_metric}</p>
              </div>
              <div className="rounded-lg bg-[#161B20] p-2.5">
                <p className="text-[10px] text-[#66717B]">TRAFFIC SPLIT</p>
                <p className="text-[#F2F5F7]">{Math.round(exp.traffic_split * 100)}% treatment</p>
              </div>
              <div className="rounded-lg bg-[#161B20] p-2.5">
                <p className="text-[10px] text-[#66717B]">MIN SAMPLE / ARM</p>
                <p className="text-[#F2F5F7]">{exp.min_sample_size}</p>
              </div>
              <div className="rounded-lg bg-[#161B20] p-2.5">
                <p className="text-[10px] text-[#66717B]">POWERED?</p>
                <p className="text-[#F2F5F7]">{String(exp.results?.adequately_powered ?? "offline")}</p>
              </div>
            </div>

            {typeof exp.results?.uncertainty_note === "string" && (
              <p className="rounded-lg border border-amber-500/25 bg-amber-500/8 px-3 py-2 text-xs text-amber-200">
                {exp.results.uncertainty_note}
              </p>
            )}
            {typeof exp.results?.note === "string" && (
              <p className="text-xs text-[#98A3AD] font-mono">{exp.results.note}</p>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
