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
      <div className="flex items-center justify-between text-xs font-semibold text-[#AAB2C5]">
        <span>
          Question {index + 1} of {content.questions.length}
        </span>
        <span className="tabular-nums text-[#C8FF3D]">Score {score}</span>
      </div>

      <div className="flex gap-1.5" aria-hidden="true">
        {content.questions.map((item, i) => (
          <div
            key={item.id}
            className={cn(
              "h-1.5 flex-1 rounded-full transition-all duration-300",
              i < index && "bg-[#C8FF3D]",
              i === index && (feedback ? "bg-[#C8FF3D]" : "bg-[#C8FF3D]/45"),
              i > index && "bg-[#2A3040]",
            )}
          />
        ))}
      </div>

      <motion.div
        key={q.id}
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.22 }}
        className="space-y-5"
      >
        <h2 className="font-display text-2xl sm:text-[1.7rem] font-bold leading-snug text-[#F8FAFC]">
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
                  "flex min-h-[56px] items-center justify-between gap-3 rounded-2xl border px-4 py-3.5 text-left text-sm sm:text-base font-medium transition-all duration-150 active:scale-[0.99] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3D]",
                  !feedback && "border-[#2A3040] bg-[#1C202B] text-[#F8FAFC] hover:border-[#C8FF3D]/70 hover:bg-[#232836]",
                  isCorrect && "border-[#2DE2B6]/70 bg-[#2DE2B6]/14 text-[#E6FFF8] animate-dl-pop",
                  isWrongPick && "border-[#FF647C]/70 bg-[#FF647C]/14 text-[#FFE3E8] animate-dl-shake",
                  feedback && !isCorrect && !isWrongPick && "border-[#2A3040]/50 bg-[#0B0D12]/50 text-[#7C879E]",
                )}
              >
                <span className="flex items-center gap-3">
                  <span className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-current/25 text-xs font-semibold opacity-80">
                    {optIdx + 1}
                  </span>
                  <span>{opt}</span>
                </span>
                {isCorrect && <CheckCircle2 className="h-5 w-5 shrink-0 text-[#2DE2B6]" aria-label="Correct answer" />}
                {isWrongPick && <XCircle className="h-5 w-5 shrink-0 text-[#FF647C]" aria-label="Incorrect selection" />}
              </button>
            );
          })}
        </div>

        {submitting && !feedback && (
          <p role="status" aria-live="polite" className="text-xs font-medium text-[#AAB2C5]">
            Checking your answer...
          </p>
        )}

        {feedback && (
          <motion.div
            role="status"
            aria-live="polite"
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            className={cn(
              "rounded-2xl border p-4 sm:p-5 space-y-3",
              feedback.is_correct
                ? "border-[#2DE2B6]/40 bg-[#2DE2B6]/10"
                : "border-[#FF647C]/40 bg-[#FF647C]/10",
            )}
          >
            <div className="space-y-1">
              <p
                className={cn(
                  "text-xs font-bold uppercase tracking-wide",
                  feedback.is_correct ? "text-[#2DE2B6]" : "text-[#FF8A9D]",
                )}
              >
                {feedback.is_correct ? "Correct" : "Not quite"}
              </p>
              <p className="text-sm text-[#F8FAFC]/90 leading-relaxed">{feedback.explanation}</p>
            </div>
            <Button onClick={next} size="md" className="w-full sm:w-auto min-h-[44px]">
              {isLast ? "See Results" : "Next Question"}
              <ArrowRight className="h-4 w-4" />
            </Button>
          </motion.div>
        )}
      </motion.div>
    </div>
  );
}
