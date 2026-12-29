"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { ArrowRight, Check, X } from "lucide-react";
import { Button } from "@/components/ui/primitives";
import type { PlayerTFContent, SubmitAnswerResponse } from "@/types/api";
import { cn } from "@/utils/cn";

export function TrueFalseGame({
  content,
  onSubmitAnswer,
  onFinish,
}: {
  content: PlayerTFContent;
  onSubmitAnswer: (itemId: string, answer: boolean) => Promise<SubmitAnswerResponse>;
  onFinish: () => void;
}) {
  const [index, setIndex] = useState(0);
  const [feedback, setFeedback] = useState<SubmitAnswerResponse | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [picked, setPicked] = useState<boolean | null>(null);
  const [score, setScore] = useState(0);

  const stmt = content.statements[index];
  const isLast = index >= content.statements.length - 1;

  const choose = async (val: boolean) => {
    if (!stmt || feedback || submitting) return;
    setPicked(val);
    setSubmitting(true);
    try {
      const res = await onSubmitAnswer(stmt.id, val);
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
    setPicked(null);
    setFeedback(null);
  };

  if (!stmt) return null;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between text-xs font-mono text-[#98A3AD]">
        <span>
          STATEMENT {index + 1} / {content.statements.length}
        </span>
        <span className="tabular-nums text-[#C8FF3E]">SCORE: {score}</span>
      </div>

      <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#1F262C]">
        <div
          className="h-full bg-[#C8FF3E] transition-all duration-300"
          style={{ width: `${((index + (feedback ? 1 : 0)) / content.statements.length) * 100}%` }}
        />
      </div>

      <motion.div
        key={stmt.id}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="rounded-2xl border border-[#2C353D] bg-[#161B20] p-6 sm:p-8 text-center"
      >
        <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-[#5EEAD4] mb-3">
          Fact or Myth
        </p>
        <h2 className="font-display text-xl sm:text-2xl font-semibold leading-snug text-[#F2F5F7]">
          {stmt.statement}
        </h2>
      </motion.div>

      <div className="grid grid-cols-2 gap-3 sm:gap-4">
        {[
          { label: "True", value: true, icon: Check },
          { label: "False", value: false, icon: X },
        ].map(({ label, value, icon: Icon }) => {
          const isCorrect = feedback && feedback.correct_answer === value;
          const isWrong = feedback && picked === value && !feedback.is_correct;
          return (
            <button
              key={label}
              type="button"
              disabled={!!feedback || submitting}
              onClick={() => void choose(value)}
              className={cn(
                "flex items-center justify-center gap-2 rounded-xl border py-5 font-display text-lg font-bold transition-all",
                !feedback &&
                  value &&
                  "border-emerald-500/30 bg-emerald-500/10 text-emerald-200 hover:bg-emerald-500/20",
                !feedback &&
                  !value &&
                  "border-rose-500/30 bg-rose-500/10 text-rose-200 hover:bg-rose-500/20",
                isCorrect && "border-emerald-400 bg-emerald-500/20 text-emerald-100",
                isWrong && "border-rose-400 bg-rose-500/20 text-rose-100",
                feedback && !isCorrect && !isWrong && "opacity-40 border-[#242B31] bg-[#121619]",
              )}
            >
              <Icon className="h-5 w-5" />
              {label}
            </button>
          );
        })}
      </div>

      {submitting && !feedback && (
        <p role="status" aria-live="polite" className="font-mono text-xs text-[#A8B3BD] text-center">
          Checking answer...
        </p>
      )}

      {feedback && (
        <div
          role="status"
          aria-live="polite"
          className={cn(
            "rounded-xl border p-4 space-y-3",
            feedback.is_correct
              ? "border-emerald-500/35 bg-emerald-500/10"
              : "border-rose-500/35 bg-rose-500/10",
          )}
        >
          <p className="font-mono text-xs font-semibold uppercase">
            {feedback.is_correct ? "Spot on" : `Answer is ${feedback.correct_answer ? "True" : "False"}`}
          </p>
          <p className="text-sm text-[#E2E8ED]">{feedback.explanation}</p>
          <Button onClick={next} size="md" className="min-h-[44px]">
            {isLast ? "View Results" : "Next Statement"}
            <ArrowRight className="h-4 w-4" />
          </Button>
        </div>
      )}
    </div>
  );
}
