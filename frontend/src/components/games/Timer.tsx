"use client";

import { useEffect, useRef, useState } from "react";
import { Clock } from "lucide-react";
import { cn } from "@/utils/cn";

/**
 * Wall-clock deadline timer immune to background-tab interval throttling.
 * Triggers onExpire at most once via an effect (never inside a state updater).
 */
export function Timer({
  totalSeconds,
  running,
  label = "limit",
  onExpire,
}: {
  totalSeconds: number;
  running: boolean;
  label?: string;
  onExpire?: () => void;
}) {
  const safeTotal = Math.max(10, Math.round(totalSeconds));
  const [remaining, setRemaining] = useState(safeTotal);
  const [expired, setExpired] = useState(false);
  const deadlineRef = useRef<number>(Date.now() + safeTotal * 1000);
  const firedRef = useRef<boolean>(false);

  useEffect(() => {
    deadlineRef.current = Date.now() + safeTotal * 1000;
    firedRef.current = false;
    setExpired(false);
    setRemaining(safeTotal);
  }, [safeTotal]);

  useEffect(() => {
    if (!running || firedRef.current) return;

    const sync = () => {
      const secs = Math.max(0, Math.ceil((deadlineRef.current - Date.now()) / 1000));
      setRemaining(secs);
      if (secs <= 0 && !firedRef.current) {
        firedRef.current = true;
        setExpired(true);
      }
    };

    sync();
    const id = setInterval(sync, 500);
    const onVis = () => {
      if (document.visibilityState === "visible") sync();
    };
    document.addEventListener("visibilitychange", onVis);
    return () => {
      clearInterval(id);
      document.removeEventListener("visibilitychange", onVis);
    };
  }, [running, safeTotal]);

  useEffect(() => {
    if (expired && onExpire) {
      onExpire();
    }
  }, [expired, onExpire]);

  const urgent = remaining <= Math.max(10, Math.round(safeTotal * 0.2));
  const pct = Math.max(0, Math.min(100, (remaining / safeTotal) * 100));

  return (
    <div
      className="flex items-center gap-2.5"
      aria-live="polite"
      aria-label={`${remaining} seconds remaining of ${safeTotal} second time ${label}`}
      title={`Absolute time ${label}: ${safeTotal}s`}
    >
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
          "inline-flex items-center gap-1 rounded-md border px-2.5 py-1 font-mono text-xs tabular-nums",
          urgent
            ? "border-rose-500/40 bg-rose-500/10 text-rose-300"
            : "border-[#2C353D] bg-[#161B20] text-[#F2F5F7]",
        )}
      >
        <Clock className="h-3.5 w-3.5" />
        {remaining}s
        <span className="hidden sm:inline text-[#8A96A1]">/ {safeTotal}s {label}</span>
      </span>
    </div>
  );
}
