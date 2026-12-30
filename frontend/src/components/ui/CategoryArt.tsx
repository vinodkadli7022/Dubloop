"use client";

import { useState } from "react";
import { CATEGORY_META } from "@/config/env";
import { getCoverAltText, getCoverImagePath } from "@/utils/artwork";
import { cn } from "@/utils/cn";

/**
 * Reusable cover artwork frame backed by optimized static illustrations in /public/covers/
 * with a clean dark-editorial SVG fallback if an image fails to load.
 */
export function CategoryArt({
  category,
  title = "",
  className,
  priority = false,
  showLabel = false,
  imgClassName,
}: {
  category: string;
  title?: string;
  className?: string;
  priority?: boolean;
  showLabel?: boolean;
  imgClassName?: string;
}) {
  const [imgFailed, setImgFailed] = useState(false);
  const key = category.toLowerCase();
  const meta = CATEGORY_META[key] ?? CATEGORY_META.general!;
  const src = getCoverImagePath(category, title);
  const alt = getCoverAltText(category, title);

  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-xl bg-[#151923]",
        className,
      )}
    >
      {!imgFailed ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={src}
          alt={alt}
          loading={priority ? "eager" : "lazy"}
          decoding="async"
          onError={() => setImgFailed(true)}
          className={cn(
            "h-full w-full object-cover transition-transform duration-300 ease-out",
            imgClassName,
          )}
        />
      ) : (
        <div
          className="flex h-full w-full items-center justify-center"
          style={{
            background: `linear-gradient(135deg, ${meta.surface} 0%, #0B0D12 100%)`,
          }}
          aria-hidden="true"
        >
          <div
            className="h-24 w-24 rounded-full opacity-25 blur-2xl"
            style={{ backgroundColor: meta.accent }}
          />
        </div>
      )}

      {/* Subtle bottom scrim for crisp card contrast */}
      <div
        className="pointer-events-none absolute inset-0 bg-gradient-to-t from-[#0B0D12]/80 via-[#0B0D12]/10 to-transparent"
        aria-hidden="true"
      />

      {showLabel && (
        <span
          className="pointer-events-none absolute top-3 left-3 rounded-md border border-white/10 bg-[#0B0D12]/70 px-2 py-0.5 text-[11px] font-semibold tracking-wide backdrop-blur-sm"
          style={{ color: meta.accent }}
        >
          {meta.label}
        </span>
      )}
    </div>
  );
}
