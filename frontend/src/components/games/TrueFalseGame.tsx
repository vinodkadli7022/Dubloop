"use client";

import { useEffect, useState } from "react";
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

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (feedback && (e.key === "Enter" || e.key === " ")) {
        e.preventDefault();
        next();
        return;
      }
      if (!feedback && e.key.toLowerCase() === "t") void choose(true);
      if (!feedback && e.key.toLowerCase() === "f") void choose(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (!stmt) return null;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between text-xs font-semibold text-[#AAB2C5]">
        <span>
          Statement {index + 1} of {content.statements.length}
        </span>
        <span className="tabular-nums text-[#2DE2B6]">Score {score}</span>
      </div>

      <div className="flex gap-1.5" aria-hidden="true">
        {content.statements.map((item, i) => (
          <div
            key={item.id}
            className={cn(
              "h-1.5 flex-1 rounded-full transition-all duration-300",
              i < index && "bg-[#2DE2B6]",
              i === index && (feedback ? "bg-[#2DE2B6]" : "bg-[#2DE2B6]/45"),
              i > index && "bg-[#2A3040]",
            )}
          />
        ))}
      </div>

      <motion.div
        key={stmt.id}
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.22 }}
        className="rounded-2xl border border-[#2A3040] bg-[#1C202B] p-6 sm:p-10 text-center space-y-3"
      >
        <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#2DE2B6]">
          Fact or Myth
        </p>
        <h2 className="font-display text-xl sm:text-2xl font-bold leading-snug text-[#F8FAFC]">
          {stmt.statement}
        </h2>
      </motion.div>

      <div className="grid grid-cols-2 gap-3 sm:gap-4">
        {[
          { label: "True", hint: "T", value: true, icon: Check },
          { label: "False", hint: "F", value: false, icon: X },
        ].map(({ label, hint, value, icon: Icon }) => {
          const isCorrect = feedback && feedback.correct_answer === value;
          const isWrong = feedback && picked === value && !feedback.is_correct;
          return (
            <button
              key={label}
              type="button"
              disabled={!!feedback || submitting}
              onClick={() => void choose(value)}
              className={cn(
                "flex min-h-[72px] flex-col items-center justify-center gap-1 rounded-2xl border py-5 font-display text-lg font-bold transition-all duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2DE2B6]",
                !feedback &&
                  value &&
                  "border-[#2DE2B6]/35 bg-[#2DE2B6]/10 text-[#2DE2B6] hover:bg-[#2DE2B6]/20 hover:border-[#2DE2B6]/60",
                !feedback &&
                  !value &&
                  "border-[#FF647C]/35 bg-[#FF647C]/10 text-[#FF8A9D] hover:bg-[#FF647C]/20 hover:border-[#FF647C]/60",
                isCorrect && "border-[#2DE2B6] bg-[#2DE2B6]/22 text-[#E6FFF8] animate-dl-pop",
                isWrong && "border-[#FF647C] bg-[#FF647C]/22 text-[#FFE3E8] animate-dl-shake",
                feedback && !isCorrect && !isWrong && "opacity-40 border-[#2A3040] bg-[#151923]",
              )}
            >
              <span className="inline-flex items-center gap-2">
                <Icon className="h-5 w-5" />
                {label}
              </span>
              <span className="text-[10px] font-medium opacity-70">Press {hint}</span>
            </button>
          );
        })}
      </div>

      {submitting && !feedback && (
        <p role="status" aria-live="polite" className="text-xs font-medium text-[#AAB2C5] text-center">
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
          <p
            className={cn(
              "text-xs font-bold uppercase tracking-wide",
              feedback.is_correct ? "text-[#2DE2B6]" : "text-[#FF8A9D]",
            )}
          >
            {feedback.is_correct
              ? "Spot on"
              : `Answer is ${feedback.correct_answer ? "True" : "False"}`}
          </p>
          <p className="text-sm text-[#F8FAFC]/90 leading-relaxed">{feedback.explanation}</p>
          <Button onClick={next} size="md" className="w-full sm:w-auto min-h-[44px]">
            {isLast ? "See Results" : "Next Statement"}
            <ArrowRight className="h-4 w-4" />
          </Button>
        </motion.div>
      )}
    </div>
  );
}
