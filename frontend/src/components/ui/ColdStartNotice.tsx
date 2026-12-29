"use client";

import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";

/** Surfaces a calm, non-alarming notice if initial API loading exceeds delayMs (e.g., Render cold start). */
export function ColdStartNotice({
  active,
  delayMs = 2500,
  message = "Getting your games ready. The engine may take a moment to wake up.",
}: {
  active: boolean;
  delayMs?: number;
  message?: string;
}) {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (!active) {
      setVisible(false);
      return;
    }
    const id = setTimeout(() => setVisible(true), delayMs);
    return () => clearTimeout(id);
  }, [active, delayMs]);

  if (!active || !visible) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="flex items-center gap-2.5 rounded-xl border border-[#2C353D] bg-[#121619] px-4 py-3 text-sm text-[#A8B3BD]"
    >
      <Loader2 className="h-4 w-4 shrink-0 animate-spin text-[#C8FF3E]" />
      <span>{message}</span>
    </div>
  );
}
