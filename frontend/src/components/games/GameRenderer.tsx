"use client";

import { MatchingGame } from "@/components/games/MatchingGame";
import { TriviaGame } from "@/components/games/TriviaGame";
import { TrueFalseGame } from "@/components/games/TrueFalseGame";
import { WordPuzzle } from "@/components/games/WordPuzzle";
import type { PlayerGameContent, SubmitAnswerResponse } from "@/types/api";

/** Dispatches trusted React renderers from a discriminated union schema. Never executes AI code. */
export function GameRenderer({
  content,
  onSubmitAnswer,
  onFinish,
}: {
  content: PlayerGameContent;
  onSubmitAnswer: (itemId: string, answer: unknown) => Promise<SubmitAnswerResponse>;
  onFinish: () => void;
}) {
  switch (content.game_type) {
    case "multiple_choice":
      return (
        <TriviaGame
          content={content}
          onSubmitAnswer={(id, ans) => onSubmitAnswer(id, ans)}
          onFinish={onFinish}
        />
      );
    case "true_false":
      return (
        <TrueFalseGame
          content={content}
          onSubmitAnswer={(id, ans) => onSubmitAnswer(id, ans)}
          onFinish={onFinish}
        />
      );
    case "word_scramble":
      return (
        <WordPuzzle
          content={content}
          onSubmitAnswer={(id, ans) => onSubmitAnswer(id, ans)}
          onFinish={onFinish}
        />
      );
    case "matching":
      return (
        <MatchingGame
          content={content}
          onSubmitAnswer={(id, ans) => onSubmitAnswer(id, ans)}
          onFinish={onFinish}
        />
      );
    default:
      return (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-6 text-sm text-rose-200">
          Unsupported game type. Only registered structured renderers are permitted.
        </div>
      );
  }
}
