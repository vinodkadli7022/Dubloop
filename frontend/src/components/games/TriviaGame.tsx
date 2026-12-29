"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { ArrowRight, CheckCircle2, XCircle } from "lucide-react";
import { Button } from "@/components/ui/primitives";
import type { PlayerMCContent, SubmitAnswerResponse } from "@/types/api";
import { cn } from "@/utils/cn";

export function TriviaGame({
  content,
  onSubmitAnswer,
  onFinish,
}: {
  content: PlayerMCContent;
  onSubmitAnswer: (itemId: string, answer: number) => Promise<SubmitAnswerResponse>;
  onFinish: () => void;
}) {
  const [index, setIndex] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [selected, setSelected] = useState<number | null>(null);
  const [feedback, setFeedback] = useState<SubmitAnswerResponse | null>(null);
  const [score, setScore] = useState(0);

  const q = content.questions[index];
  const isLast = index >= content.questions.length - 1;

  const choose = async (optIdx: number) => {
    if (!q || feedback || submitting) return;
    setSelected(optIdx);
    setSubmitting(true);
    try {
      const res = await onSubmitAnswer(q.id, optIdx);
      setFeedback(res);
      setScore(res.current_score);
    } finally {
      setSubmitting(false);
    }
  };

  const next = () => {
    if (isLast) {
      onFinish();
      return;
    }
    setIndex((i) => i + 1);
    setSelected(null);
    setFeedback(null);
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (feedback && (e.key === "Enter" || e.key === " ")) {
        e.preventDefault();
        next();
        return;
      }
      const num = parseInt(e.key, 10);
      if (num >= 1 && num <= 4 && !feedback) {
        void choose(num - 1);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (!q) return null;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between text-xs font-mono text-[#98A3AD]">
        <span>
          QUESTION {index + 1} / {content.questions.length}
        </span>
        <span className="tabular-nums text-[#C8FF3E]">SCORE: {score}</span>
      </div>

      <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#1F262C]">
        <div
          className="h-full bg-[#C8FF3E] transition-all duration-300"
          style={{ width: `${((index + (feedback ? 1 : 0)) / content.questions.length) * 100}%` }}
        />
      </div>

      <motion.div
        key={q.id}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2 }}
        className="space-y-5"
      >
        <h2 className="font-display text-xl sm:text-2xl font-semibold leading-snug text-[#F2F5F7]">
          {q.question}
        </h2>

        <div className="grid gap-3">
          {q.options.map((opt, optIdx) => {
            const correctIdx = typeof feedback?.correct_answer === "number" ? feedback.correct_answer : null;
            const isCorrect = feedback && optIdx === correctIdx;
            const isWrongPick = feedback && selected === optIdx && !feedback.is_correct;
            return (
              <button
                key={`${q.id}-${optIdx}`}
                type="button"
                disabled={!!feedback || submitting}
                onClick={() => void choose(optIdx)}
                className={cn(
                  "flex items-center justify-between gap-3 rounded-xl border px-4 py-3.5 text-left text-sm sm:text-base transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3E]",
                  !feedback && "border-[#2C353D] bg-[#161B20] text-[#F2F5F7] hover:border-[#C8FF3E]/60 hover:bg-[#1C2329]",
                  isCorrect && "border-emerald-400/60 bg-emerald-500/12 text-emerald-100",
                  isWrongPick && "border-rose-400/60 bg-rose-500/12 text-rose-100",
                  feedback && !isCorrect && !isWrongPick && "border-[#242B31] bg-[#121619] text-[#66717B]",
                )}
              >
                <span className="flex items-center gap-3">
                  <span className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-md border border-current/25 font-mono text-xs opacity-80">
                    {optIdx + 1}
                  </span>
                  <span>{opt}</span>
                </span>
                {isCorrect && <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-300" aria-label="Correct answer" />}
                {isWrongPick && <XCircle className="h-5 w-5 shrink-0 text-rose-300" aria-label="Incorrect selection" />}
              </button>
            );
          })}
        </div>

        {submitting && !feedback && (
          <p role="status" aria-live="polite" className="font-mono text-xs text-[#A8B3BD]">
            Checking answer...
          </p>
        )}

        {feedback && (
          <motion.div
            role="status"
            aria-live="polite"
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            className={cn(
              "rounded-xl border p-4 space-y-3",
              feedback.is_correct
                ? "border-emerald-500/35 bg-emerald-500/10"
                : "border-rose-500/35 bg-rose-500/10",
            )}
          >
            <div className="space-y-1">
              <p className="font-mono text-xs font-semibold uppercase tracking-wide">
                {feedback.is_correct ? "Verified correct" : "Not quite"}
              </p>
              <p className="text-sm text-[#E2E8ED] leading-relaxed">{feedback.explanation}</p>
            </div>
            <Button onClick={next} size="md" className="w-full sm:w-auto min-h-[44px]">
              {isLast ? "View Results" : "Next Question"}
              <ArrowRight className="h-4 w-4" />
            </Button>
          </motion.div>
        )}
      </motion.div>
    </div>
  );
}
