"use client";

import { useMemo, useState } from "react";
import { motion } from "framer-motion";
import { ArrowRight, Delete, HelpCircle, RotateCcw } from "lucide-react";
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
  const [selectedTileIndices, setSelectedTileIndices] = useState<number[]>([]);
  const [typedGuess, setTypedGuess] = useState("");
  const [showHint, setShowHint] = useState(true);
  const [feedback, setFeedback] = useState<SubmitAnswerResponse | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [score, setScore] = useState(0);

  const puzzle = content.puzzles[index];
  const isLast = index >= content.puzzles.length - 1;
  const tiles = useMemo(() => (puzzle ? puzzle.scrambled.split("") : []), [puzzle]);

  const activeGuess = typedGuess || selectedTileIndices.map((i) => tiles[i] ?? "").join("");

  const tapTile = (tileIdx: number) => {
    if (feedback || submitting) return;
    if (typedGuess) setTypedGuess("");
    if (selectedTileIndices.includes(tileIdx)) {
      setSelectedTileIndices((prev) => prev.filter((i) => i !== tileIdx));
    } else if (selectedTileIndices.length < tiles.length) {
      setSelectedTileIndices((prev) => [...prev, tileIdx]);
    }
  };

  const backspace = () => {
    if (feedback || submitting) return;
    if (typedGuess) setTypedGuess((g) => g.slice(0, -1));
    else setSelectedTileIndices((prev) => prev.slice(0, -1));
  };

  const clearAll = () => {
    if (feedback || submitting) return;
    setSelectedTileIndices([]);
    setTypedGuess("");
  };

  const submit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!puzzle || !activeGuess.trim() || feedback || submitting) return;
    setSubmitting(true);
    try {
      const normalized = activeGuess.trim().toUpperCase().replace(/[^A-Z0-9]/g, "");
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
    setSelectedTileIndices([]);
    setTypedGuess("");
    setFeedback(null);
  };

  if (!puzzle) return null;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between text-xs font-semibold text-[#AAB2C5]">
        <span>
          Word {index + 1} of {content.puzzles.length}
        </span>
        <span className="tabular-nums text-[#BE93FD]">Score {score}</span>
      </div>

      <div className="flex gap-1.5" aria-hidden="true">
        {content.puzzles.map((item, i) => (
          <div
            key={item.id}
            className={cn(
              "h-1.5 flex-1 rounded-full transition-all duration-300",
              i < index && "bg-[#BE93FD]",
              i === index && (feedback ? "bg-[#BE93FD]" : "bg-[#BE93FD]/45"),
              i > index && "bg-[#2A3040]",
            )}
          />
        ))}
      </div>

      <motion.div
        key={puzzle.id}
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="rounded-2xl border border-[#2A3040] bg-[#1C202B] p-5 sm:p-7 text-center space-y-5"
      >
        <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#BE93FD]">
          Unscramble {puzzle.letter_count} Letters
        </p>

        <div className="flex flex-wrap justify-center gap-2 min-h-[50px]" aria-label="Your current word">
          {Array.from({ length: puzzle.letter_count }).map((_, slotIdx) => {
            const ch = activeGuess[slotIdx] ?? "";
            return (
              <div
                key={`slot-${slotIdx}`}
                className={cn(
                  "flex h-11 w-10 sm:h-12 sm:w-11 items-center justify-center rounded-xl border font-display text-lg sm:text-xl font-bold transition-all",
                  !ch && "border-dashed border-[#374056] bg-[#0B0D12]/60 text-transparent",
                  ch && !feedback && "border-[#BE93FD]/70 bg-[#BE93FD]/15 text-[#F8FAFC] animate-dl-pop",
                  ch && feedback?.is_correct && "border-[#2DE2B6] bg-[#2DE2B6]/15 text-[#E6FFF8]",
                  ch && feedback && !feedback.is_correct && "border-[#FF647C] bg-[#FF647C]/15 text-[#FFE3E8] animate-dl-shake",
                )}
              >
                {ch || "_"}
              </div>
            );
          })}
        </div>

        <div className="flex flex-wrap justify-center gap-2" role="group" aria-label="Scrambled letter tiles">
          {tiles.map((ch, idx) => {
            const used = !typedGuess && selectedTileIndices.includes(idx);
            return (
              <button
                key={`${puzzle.id}-tile-${idx}`}
                type="button"
                disabled={!!feedback || submitting}
                onClick={() => tapTile(idx)}
                aria-label={`Letter ${ch}${used ? " (selected)" : ""}`}
                className={cn(
                  "inline-flex h-12 w-11 items-center justify-center rounded-xl border font-display text-xl font-bold transition-all duration-150 active:translate-y-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#BE93FD]",
                  !used
                    ? "border-[#374056] bg-[#151923] text-[#BE93FD] shadow-[0_3px_0_0_#0B0D12] hover:border-[#BE93FD]/70 hover:text-[#F8FAFC]"
                    : "border-[#2A3040]/50 bg-[#0B0D12]/40 text-[#7C879E]/40",
                )}
              >
                {ch}
              </button>
            );
          })}
        </div>

        <div className="flex flex-wrap items-center justify-center gap-3">
          <button
            type="button"
            disabled={!!feedback || !activeGuess}
            onClick={backspace}
            className="inline-flex min-h-[36px] items-center gap-1 rounded-lg border border-[#2A3040] px-2.5 text-xs text-[#AAB2C5] hover:text-[#F8FAFC] disabled:opacity-40"
          >
            <Delete className="h-3.5 w-3.5" />
            Backspace
          </button>
          <button
            type="button"
            disabled={!!feedback || !activeGuess}
            onClick={clearAll}
            className="inline-flex min-h-[36px] items-center gap-1 rounded-lg border border-[#2A3040] px-2.5 text-xs text-[#AAB2C5] hover:text-[#F8FAFC] disabled:opacity-40"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Clear
          </button>
          <button
            type="button"
            onClick={() => setShowHint((h) => !h)}
            className="inline-flex min-h-[36px] items-center gap-1 text-xs text-[#AAB2C5] hover:text-[#BE93FD]"
          >
            <HelpCircle className="h-3.5 w-3.5" />
            {showHint ? "Hide hint" : "Show hint"}
          </button>
        </div>

        {showHint && <p className="text-sm text-[#F8FAFC]/85">{puzzle.hint}</p>}
      </motion.div>

      <form onSubmit={(e) => void submit(e)} className="flex flex-col sm:flex-row gap-3">
        <input
          type="text"
          aria-label="Or type your answer"
          value={typedGuess}
          disabled={!!feedback || submitting}
          onChange={(e) => {
            setTypedGuess(e.target.value.toUpperCase());
            if (selectedTileIndices.length > 0) setSelectedTileIndices([]);
          }}
          placeholder="Tap tiles above or type here..."
          className="min-h-[48px] flex-1 rounded-xl border border-[#2A3040] bg-[#1C202B] px-4 py-3 text-base uppercase tracking-widest text-[#F8FAFC] placeholder:text-[#7C879E] placeholder:tracking-normal placeholder:normal-case focus:border-[#BE93FD] focus:outline-none"
          autoComplete="off"
          autoCapitalize="characters"
        />
        <Button type="submit" size="lg" className="min-h-[48px]" disabled={!!feedback || submitting || !activeGuess.trim()}>
          {submitting ? "Checking..." : "Check Word"}
        </Button>
      </form>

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
            {feedback.is_correct ? "Solved!" : `Correct word: ${String(feedback.correct_answer)}`}
          </p>
          <p className="text-sm text-[#F8FAFC]/90 leading-relaxed">{feedback.explanation}</p>
          <Button onClick={next} size="md" className="w-full sm:w-auto min-h-[44px]">
            {isLast ? "See Results" : "Next Word"}
            <ArrowRight className="h-4 w-4" />
          </Button>
        </motion.div>
      )}
    </div>
  );
}
