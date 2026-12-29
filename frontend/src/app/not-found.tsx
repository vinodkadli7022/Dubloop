import Link from "next/link";

export default function NotFound() {
  return (
    <div className="min-h-[70vh] flex items-center justify-center p-6">
      <div className="max-w-md w-full text-center space-y-4">
        <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#C8FF3E]">404</p>
        <h1 className="font-display text-3xl font-bold tracking-tight">Page not found</h1>
        <p className="text-sm text-[#98A3AD]">
          The game or studio view you requested is unavailable or unpublished.
        </p>
        <div className="flex items-center justify-center gap-3 pt-2">
          <Link
            href="/play"
            className="rounded-lg bg-[#C8FF3E] px-4 py-2.5 text-sm font-semibold text-[#0B0D0E] hover:bg-[#D5FF66]"
          >
            Open Game Feed
          </Link>
          <Link
            href="/"
            className="rounded-lg border border-[#323C45] px-4 py-2.5 text-sm font-medium text-[#F2F5F7] hover:bg-[#181D22]"
          >
            Back Home
          </Link>
        </div>
      </div>
    </div>
  );
}
