"use client";

import Link from "next/link";
import { AlertTriangle, RotateCcw } from "lucide-react";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="min-h-[70vh] flex items-center justify-center p-6">
      <div className="max-w-md w-full rounded-2xl border border-[#242B31] bg-[#121619] p-6 text-center space-y-4">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-rose-500/10 text-rose-400">
          <AlertTriangle className="h-6 w-6" />
        </div>
        <h2 className="font-display text-xl font-semibold">Something went wrong</h2>
        <p className="text-sm text-[#98A3AD]">{error.message || "Unexpected rendering error."}</p>
        <div className="flex items-center justify-center gap-3 pt-2">
          <button
            onClick={reset}
            className="inline-flex items-center gap-2 rounded-lg bg-[#C8FF3E] px-4 py-2 text-sm font-semibold text-[#0B0D0E] hover:bg-[#D5FF66]"
          >
            <RotateCcw className="h-4 w-4" />
            Try again
          </button>
          <Link
            href="/"
            className="rounded-lg border border-[#323C45] px-4 py-2 text-sm font-medium text-[#F2F5F7] hover:bg-[#181D22]"
          >
            Go home
          </Link>
        </div>
      </div>
    </div>
  );
}
