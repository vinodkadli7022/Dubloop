import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { TriviaGame } from "@/components/games/TriviaGame";
import { WordPuzzle } from "@/components/games/WordPuzzle";
import { TrueFalseGame } from "@/components/games/TrueFalseGame";

describe("DubLoop Game Renderers", () => {
  it("renders TriviaGame, handles answer feedback, and finishes cleanly", async () => {
    const onSubmit = vi.fn().mockResolvedValue({
      item_id: "q1",
      is_correct: true,
      correct_answer: 1,
      explanation: "Webb observes primarily in infrared wavelengths.",
      current_score: 1,
      answered_count: 1,
      total_questions: 1,
    });
    const onFinish = vi.fn();

    render(
      <TriviaGame
        content={{
          schema_version: "1.0",
          game_type: "multiple_choice",
          title: "Webb Test",
          description: "Test",
          category: "science",
          difficulty: "easy",
          estimated_duration_seconds: 30,
          time_limit_seconds: 60,
          questions: [
            {
              id: "q1",
              question: "Which band does Webb observe?",
              options: ["Ultraviolet", "Infrared", "Gamma", "Radio"],
            },
          ],
        }}
        onSubmitAnswer={onSubmit}
        onFinish={onFinish}
      />,
    );

    fireEvent.click(screen.getByText("Infrared"));
    await waitFor(() => expect(screen.getByText(/^Correct$/i)).toBeInTheDocument());
    expect(onSubmit).toHaveBeenCalledWith("q1", 1);
    fireEvent.click(screen.getByRole("button", { name: /See Results/i }));
    expect(onFinish).toHaveBeenCalledTimes(1);
  });

  it("normalizes WordPuzzle input and submits uppercase letters", async () => {
    const onSubmit = vi.fn().mockResolvedValue({
      item_id: "w1",
      is_correct: true,
      correct_answer: "ORBIT",
      explanation: "Curved path.",
      current_score: 1,
      answered_count: 1,
      total_questions: 1,
    });

    render(
      <WordPuzzle
        content={{
          schema_version: "1.0",
          game_type: "word_scramble",
          title: "Word Test",
          description: "",
          category: "space",
          difficulty: "easy",
          estimated_duration_seconds: 30,
          time_limit_seconds: 60,
          puzzles: [{ id: "w1", scrambled: "BITRO", hint: "Path around planet", letter_count: 5 }],
        }}
        onSubmitAnswer={onSubmit}
        onFinish={vi.fn()}
      />,
    );

    fireEvent.change(screen.getByLabelText(/Or type your answer/i), {
      target: { value: "  orbit! " },
    });
    fireEvent.click(screen.getByRole("button", { name: /Check Word/i }));
    await waitFor(() => expect(onSubmit).toHaveBeenCalledWith("w1", "ORBIT"));
  });

  it("handles incorrect TrueFalse answer and shows explanation", async () => {
    const onSubmit = vi.fn().mockResolvedValue({
      item_id: "s1",
      is_correct: false,
      correct_answer: false,
      explanation: "Insufficient evidence is never support.",
      current_score: 0,
      answered_count: 1,
      total_questions: 1,
    });

    render(
      <TrueFalseGame
        content={{
          schema_version: "1.0",
          game_type: "true_false",
          title: "TF Test",
          description: "",
          category: "science",
          difficulty: "easy",
          estimated_duration_seconds: 25,
          time_limit_seconds: 60,
          statements: [{ id: "s1", statement: "Unverified rumors prove breakthroughs." }],
        }}
        onSubmitAnswer={onSubmit}
        onFinish={vi.fn()}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: /^True/i }));
    await waitFor(() => expect(screen.getByText(/Answer is False/i)).toBeInTheDocument());
  });

  it("supports tapping letter tiles in WordPuzzle", async () => {
    const onSubmit = vi.fn().mockResolvedValue({
      item_id: "w1",
      is_correct: true,
      correct_answer: "CAT",
      explanation: "A feline.",
      current_score: 1,
      answered_count: 1,
      total_questions: 1,
    });

    render(
      <WordPuzzle
        content={{
          schema_version: "1.0",
          game_type: "word_scramble",
          title: "Tile Test",
          description: "",
          category: "language",
          difficulty: "easy",
          estimated_duration_seconds: 25,
          time_limit_seconds: 60,
          puzzles: [{ id: "w1", scrambled: "TAC", hint: "Purrs", letter_count: 3 }],
        }}
        onSubmitAnswer={onSubmit}
        onFinish={vi.fn()}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Letter C" }));
    fireEvent.click(screen.getByRole("button", { name: "Letter A" }));
    fireEvent.click(screen.getByRole("button", { name: "Letter T" }));
    fireEvent.click(screen.getByRole("button", { name: /Check Word/i }));
    await waitFor(() => expect(onSubmit).toHaveBeenCalledWith("w1", "CAT"));
  });
});
