"use client";

import { useState } from "react";
import { ArrowRight, HelpCircle } from "lucide-react";
import { Button } from "@/components/ui/primitives";
import type { PlayerScrambleContent, SubmitAnswerResponse } from "@/types/api";
import { cn } from "@/utils/cn";

export function WordPuzzle({
  content,
  onSubmitAnswer,
  onFinish,
}: {
  content: PlayerScrambleContent;
  onSubmitAnswer: (itemId: string, answer: string) => Promise<SubmitAnswerResponse>;
  onFinish: () => void;
}) {
  const [index, setIndex] = useState(0);
  const [guess, setGuess] = useState("");
  const [showHint, setShowHint] = useState(true);
  const [feedback, setFeedback] = useState<SubmitAnswerResponse | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [score, setScore] = useState(0);

  const puzzle = content.puzzles[index];
  const isLast = index >= content.puzzles.length - 1;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!puzzle || !guess.trim() || feedback || submitting) return;
    setSubmitting(true);
    try {
      const normalized = guess.trim().toUpperCase().replace(/[^A-Z0-9]/g, "");
      const res = await onSubmitAnswer(puzzle.id, normalized);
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
    setGuess("");
    setFeedback(null);
  };

  if (!puzzle) return null;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between text-xs font-mono text-[#98A3AD]">
        <span>
          WORD {index + 1} / {content.puzzles.length}
        </span>
        <span className="tabular-nums text-[#C8FF3E]">SCORE: {score}</span>
      </div>

      <div className="rounded-2xl border border-[#2C353D] bg-[#161B20] p-6 text-center space-y-4">
        <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-[#A78BFA]">
          Unscramble {puzzle.letter_count} Letters
        </p>
        <div className="flex flex-wrap justify-center gap-2">
          {puzzle.scrambled.split("").map((ch, idx) => (
            <span
              key={`${puzzle.id}-${idx}`}
              className="inline-flex h-11 w-10 sm:h-12 sm:w-11 items-center justify-center rounded-lg border border-[#323C45] bg-[#0B0D0E] font-mono text-lg sm:text-xl font-bold text-[#C8FF3E]"
            >
              {ch}
            </span>
          ))}
        </div>
        <button
          type="button"
          onClick={() => setShowHint((h) => !h)}
          className="inline-flex items-center gap-1.5 text-xs text-[#98A3AD] hover:text-[#F2F5F7]"
        >
          <HelpCircle className="h-3.5 w-3.5" />
          {showHint ? "Hide hint" : "Show hint"}
        </button>
        {showHint && <p className="text-sm text-[#D6DFE6]">{puzzle.hint}</p>}
      </div>

      <form onSubmit={(e) => void submit(e)} className="flex flex-col sm:flex-row gap-3">
        <input
          type="text"
          aria-label="Your unscrambled word"
          value={guess}
          disabled={!!feedback || submitting}
          onChange={(e) => setGuess(e.target.value.toUpperCase())}
          placeholder="Type the unscrambled word..."
          className="min-h-[48px] flex-1 rounded-xl border border-[#323C45] bg-[#121619] px-4 py-3 font-mono text-base uppercase tracking-widest text-[#F2F5F7] placeholder:text-[#8A96A1] placeholder:tracking-normal placeholder:normal-case focus:border-[#C8FF3E] focus:outline-none"
          autoComplete="off"
          autoCapitalize="characters"
        />
        <Button type="submit" size="lg" className="min-h-[48px]" disabled={!!feedback || submitting || !guess.trim()}>
          {submitting ? "Checking..." : "Check Answer"}
        </Button>
      </form>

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
            {feedback.is_correct ? "Correct!" : `Correct word: ${String(feedback.correct_answer)}`}
          </p>
          <p className="text-sm text-[#E2E8ED]">{feedback.explanation}</p>
          <Button onClick={next} size="md" className="min-h-[44px]">
            {isLast ? "View Results" : "Next Word"}
            <ArrowRight className="h-4 w-4" />
          </Button>
        </div>
      )}
    </div>
  );
}
