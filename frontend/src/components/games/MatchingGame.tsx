"use client";

import { useState } from "react";
import { ArrowRight, CheckCircle2, Link2, XCircle } from "lucide-react";
import { Button } from "@/components/ui/primitives";
import type { PlayerMatchingContent, SubmitAnswerResponse } from "@/types/api";
import { cn } from "@/utils/cn";

export function MatchingGame({
  content,
  onSubmitAnswer,
  onFinish,
}: {
  content: PlayerMatchingContent;
  onSubmitAnswer: (itemId: string, answer: { right_text: string }) => Promise<SubmitAnswerResponse>;
  onFinish: () => void;
}) {
  const [selectedLeft, setSelectedLeft] = useState<string | null>(null);
  const [resolved, setResolved] = useState<Record<string, SubmitAnswerResponse>>({});
  const [usedRight, setUsedRight] = useState<Set<string>>(new Set());
  const [submitting, setSubmitting] = useState(false);

  const solvedCount = Object.keys(resolved).length;
  const allDone = solvedCount >= content.left_items.length;
  const score = Object.values(resolved).filter((r) => r.is_correct).length;

  const tryMatch = async (rightText: string) => {
    if (!selectedLeft || resolved[selectedLeft] || submitting) return;
    setSubmitting(true);
    try {
      const res = await onSubmitAnswer(selectedLeft, { right_text: rightText });
      setResolved((prev) => ({ ...prev, [selectedLeft]: res }));
      if (res.is_correct) {
        setUsedRight((prev) => new Set(prev).add(rightText));
      }
      setSelectedLeft(null);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between text-xs font-mono text-[#98A3AD]">
        <span>
          MATCHED {solvedCount} / {content.left_items.length}
        </span>
        <span className="tabular-nums text-[#C8FF3E]">SCORE: {score}</span>
      </div>

      <p className="text-sm text-[#98A3AD] flex items-center gap-2">
        <Link2 className="h-4 w-4 text-[#C8FF3E]" />
        Select a term on the left, then click its matching definition on the right.
      </p>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="space-y-2.5">
          <p className="font-mono text-[11px] uppercase tracking-widest text-[#66717B]">Terms</p>
          {content.left_items.map((item) => {
            const res = resolved[item.id];
            const active = selectedLeft === item.id;
            return (
              <button
                key={item.id}
                type="button"
                aria-pressed={active}
                disabled={!!res || submitting}
                onClick={() => setSelectedLeft(item.id)}
                className={cn(
                  "flex min-h-[48px] w-full items-center justify-between gap-2 rounded-xl border px-4 py-3 text-left text-sm font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3E]",
                  !res && !active && "border-[#2C353D] bg-[#161B20] text-[#F2F5F7] hover:border-[#C8FF3E]/50",
                  active && "border-[#C8FF3E] bg-[#C8FF3E]/12 text-[#C8FF3E]",
                  res?.is_correct && "border-emerald-500/40 bg-emerald-500/10 text-emerald-200",
                  res && !res.is_correct && "border-rose-500/40 bg-rose-500/10 text-rose-200",
                )}
              >
                <span>{item.text}</span>
                {res?.is_correct && <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-300" />}
                {res && !res.is_correct && <XCircle className="h-4 w-4 shrink-0 text-rose-300" />}
              </button>
            );
          })}
        </div>

        <div className="space-y-2.5">
          <p className="font-mono text-[11px] uppercase tracking-widest text-[#66717B]">Definitions</p>
          {content.right_items.map((item) => {
            const taken = usedRight.has(item.text);
            return (
              <button
                key={item.token}
                type="button"
                disabled={!selectedLeft || taken || submitting}
                onClick={() => void tryMatch(item.text)}
                className={cn(
                  "w-full rounded-xl border px-4 py-3 text-left text-sm transition-all",
                  taken && "border-emerald-500/25 bg-emerald-500/5 text-[#66717B] line-through",
                  !taken && selectedLeft && "border-[#3D4954] bg-[#181D22] text-[#F2F5F7] hover:border-[#C8FF3E]",
                  !taken && !selectedLeft && "border-[#242B31] bg-[#121619] text-[#98A3AD]",
                )}
              >
                {item.text}
              </button>
            );
          })}
        </div>
      </div>

      {allDone && (
        <div
          role="status"
          aria-live="polite"
          className="rounded-xl border border-[#C8FF3E]/30 bg-[#C8FF3E]/8 p-4 flex flex-wrap items-center justify-between gap-3"
        >
          <div>
            <p className="font-display font-semibold text-[#F2F5F7]">All pairs evaluated</p>
            <p className="text-xs text-[#A8B3BD]">
              You matched {score} of {content.left_items.length} accurately.
            </p>
          </div>
          <Button onClick={onFinish} className="min-h-[44px]">
            View Results
            <ArrowRight className="h-4 w-4" />
          </Button>
        </div>
      )}
    </div>
  );
}
