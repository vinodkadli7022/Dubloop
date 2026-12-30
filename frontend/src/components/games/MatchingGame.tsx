"use client";

import { useState } from "react";
import { motion } from "framer-motion";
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
  const [lastFeedback, setLastFeedback] = useState<string | null>(null);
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
        setLastFeedback("Match verified.");
      } else {
        setLastFeedback("Not a match — try the next pair.");
      }
      setSelectedLeft(null);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between text-xs font-semibold text-[#AAB2C5]">
        <span>
          Matched {solvedCount} of {content.left_items.length}
        </span>
        <span className="tabular-nums text-[#FFB454]">Score {score}</span>
      </div>

      <div className="flex gap-1.5" aria-hidden="true">
        {content.left_items.map((item) => {
          const r = resolved[item.id];
          return (
            <div
              key={item.id}
              className={cn(
                "h-1.5 flex-1 rounded-full transition-all duration-300",
                !r && "bg-[#2A3040]",
                r?.is_correct && "bg-[#2DE2B6]",
                r && !r.is_correct && "bg-[#FF647C]",
              )}
            />
          );
        })}
      </div>

      <p className="text-sm text-[#AAB2C5] flex items-center gap-2">
        <Link2 className="h-4 w-4 shrink-0 text-[#FFB454]" />
        <span>
          {selectedLeft ? "Now tap its matching definition." : "Tap a term, then tap its matching definition."}
        </span>
      </p>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="space-y-2.5">
          <p className="text-xs font-bold uppercase tracking-[0.14em] text-[#7C879E]">Terms</p>
          {content.left_items.map((item) => {
            const res = resolved[item.id];
            const active = selectedLeft === item.id;
            return (
              <button
                key={item.id}
                type="button"
                aria-pressed={active}
                disabled={!!res || submitting}
                onClick={() => setSelectedLeft(active ? null : item.id)}
                className={cn(
                  "flex min-h-[54px] w-full items-center justify-between gap-2 rounded-2xl border px-4 py-3 text-left text-sm font-semibold transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FFB454]",
                  !res && !active && "border-[#2A3040] bg-[#1C202B] text-[#F8FAFC] hover:border-[#FFB454]/60",
                  active && "border-[#FFB454] bg-[#FFB454]/15 text-[#FFB454] scale-[1.01]",
                  res?.is_correct && "border-[#2DE2B6]/50 bg-[#2DE2B6]/12 text-[#E6FFF8] animate-dl-pop",
                  res && !res.is_correct && "border-[#FF647C]/50 bg-[#FF647C]/12 text-[#FFE3E8] animate-dl-shake",
                )}
              >
                <span>{item.text}</span>
                {res?.is_correct && <CheckCircle2 className="h-4 w-4 shrink-0 text-[#2DE2B6]" aria-label="Matched correctly" />}
                {res && !res.is_correct && <XCircle className="h-4 w-4 shrink-0 text-[#FF647C]" aria-label="Incorrect match" />}
              </button>
            );
          })}
        </div>

        <div className="space-y-2.5">
          <p className="text-xs font-bold uppercase tracking-[0.14em] text-[#7C879E]">Definitions</p>
          {content.right_items.map((item) => {
            const taken = usedRight.has(item.text);
            return (
              <button
                key={item.token}
                type="button"
                disabled={!selectedLeft || taken || submitting}
                onClick={() => void tryMatch(item.text)}
                className={cn(
                  "min-h-[54px] w-full rounded-2xl border px-4 py-3 text-left text-sm transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FFB454]",
                  taken && "border-[#2DE2B6]/25 bg-[#2DE2B6]/6 text-[#7C879E] line-through",
                  !taken && selectedLeft && "border-[#374056] bg-[#1C202B] text-[#F8FAFC] hover:border-[#FFB454] hover:bg-[#232836]",
                  !taken && !selectedLeft && "border-[#2A3040]/60 bg-[#0B0D12]/50 text-[#AAB2C5]",
                )}
              >
                {item.text}
              </button>
            );
          })}
        </div>
      </div>

      {lastFeedback && !allDone && (
        <p role="status" aria-live="polite" className="text-xs font-medium text-[#AAB2C5]">
          {lastFeedback}
        </p>
      )}

      {allDone && (
        <motion.div
          role="status"
          aria-live="polite"
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-2xl border border-[#FFB454]/40 bg-[#FFB454]/10 p-5 flex flex-wrap items-center justify-between gap-3"
        >
          <div>
            <p className="font-display text-lg font-bold text-[#F8FAFC]">All pairs complete</p>
            <p className="text-sm text-[#AAB2C5]">
              You matched {score} of {content.left_items.length} accurately.
            </p>
          </div>
          <Button onClick={onFinish} className="min-h-[44px]">
            See Results
            <ArrowRight className="h-4 w-4" />
          </Button>
        </motion.div>
      )}
    </div>
  );
}
