"use client";

import { useEffect, useState } from "react";
import { Clock } from "lucide-react";
import { cn } from "@/utils/cn";

export function Timer({
  totalSeconds,
  running,
  onExpire,
}: {
  totalSeconds: number;
  running: boolean;
  onExpire?: () => void;
}) {
  const [remaining, setRemaining] = useState(totalSeconds);

  useEffect(() => {
    setRemaining(totalSeconds);
  }, [totalSeconds]);

  useEffect(() => {
    if (!running || remaining <= 0) return;
    const id = setInterval(() => {
      setRemaining((prev) => {
        if (prev <= 1) {
          clearInterval(id);
          onExpire?.();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(id);
  }, [running, remaining, onExpire]);

  const urgent = remaining <= Math.max(10, Math.round(totalSeconds * 0.2));
  const pct = Math.max(0, Math.min(100, (remaining / Math.max(1, totalSeconds)) * 100));

  return (
    <div className="flex items-center gap-2.5" aria-live="polite">
      <div className="hidden sm:block h-1.5 w-20 overflow-hidden rounded-full bg-[#1F262C]">
        <div
          className={cn(
            "h-full transition-all duration-300",
            urgent ? "bg-rose-400" : "bg-[#C8FF3E]",
          )}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span
        className={cn(
          "inline-flex items-center gap-1 rounded-md border px-2 py-1 font-mono text-xs tabular-nums",
          urgent
            ? "border-rose-500/40 bg-rose-500/10 text-rose-300"
            : "border-[#2C353D] bg-[#161B20] text-[#F2F5F7]",
        )}
      >
        <Clock className="h-3.5 w-3.5" />
        {remaining}s
      </span>
    </div>
  );
}
