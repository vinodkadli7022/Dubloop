"use client";

import Link from "next/link";
import { CATEGORY_META } from "@/config/env";

const MARQUEE_CATEGORIES = [
  "space",
  "sports",
  "history",
  "technology",
  "nature",
  "culture",
  "geography",
  "science",
  "language",
] as const;

export function TopicMarquee() {
  const items = [...MARQUEE_CATEGORIES, ...MARQUEE_CATEGORIES];

  return (
    <section
      aria-label="Game worlds"
      className="relative overflow-hidden border-b border-[#2A3040]/60 bg-[#0F1219] py-4"
    >
      {/* Left/right soft edge fades */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-y-0 left-0 z-10 w-12 sm:w-24 bg-gradient-to-r from-[#0B0D12] to-transparent"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-y-0 right-0 z-10 w-12 sm:w-24 bg-gradient-to-l from-[#0B0D12] to-transparent"
      />

      <div className="animate-dl-marquee gap-3">
        {items.map((cat, idx) => {
          const meta = CATEGORY_META[cat]!;
          const isClone = idx >= MARQUEE_CATEGORIES.length;
          return (
            <Link
              key={`${cat}-${idx}`}
              href={`/discover?category=${cat}`}
              tabIndex={isClone ? -1 : 0}
              aria-hidden={isClone || undefined}
              className="group flex shrink-0 items-center gap-3 rounded-xl border border-[#2A3040]/80 bg-[#151923] pr-4 p-1.5 transition-colors hover:border-[#374056] hover:bg-[#1C202B]"
            >
              <div className="h-10 w-16 overflow-hidden rounded-lg bg-[#0B0D12] shrink-0">
                <img
                  src={meta.cover}
                  alt={isClone ? "" : meta.label}
                  className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-110"
                  loading="lazy"
                  decoding="async"
                />
              </div>
              <div className="leading-tight">
                <p className="font-display text-sm font-bold text-[#F8FAFC] group-hover:text-[#C8FF3D] transition-colors">
                  {meta.label}
                </p>
                <p className="text-[11px] text-[#AAB2C5] whitespace-nowrap">{meta.tagline}</p>
              </div>
            </Link>
          );
        })}
      </div>
    </section>
  );
}
