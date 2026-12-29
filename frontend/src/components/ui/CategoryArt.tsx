import { CATEGORY_META } from "@/config/env";
import { cn } from "@/utils/cn";

/** Original crisp geometric vector category visuals (zero broken external stock URLs). */
export function CategoryArt({
  category,
  title = "",
  className,
}: {
  category: string;
  title?: string;
  className?: string;
}) {
  const key = category.toLowerCase();
  const meta = CATEGORY_META[key] ?? CATEGORY_META.general!;
  const accent = meta.accent;
  const surface = meta.surface;
  let hash = 0;
  for (let i = 0; i < title.length; i++) hash = (hash * 31 + title.charCodeAt(i)) % 997;
  const rot = (hash % 40) - 20;

  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-xl border border-[#242B31]",
        className,
      )}
      style={{ backgroundColor: surface }}
      aria-hidden="true"
    >
      <svg viewBox="0 0 400 200" className="h-full w-full" preserveAspectRatio="xMidYMid slice">
        <defs>
          <pattern id={`grid-${key}-${hash}`} width="28" height="28" patternUnits="userSpaceOnUse">
            <path
              d="M 28 0 L 0 0 0 28"
              fill="none"
              stroke={accent}
              strokeOpacity="0.09"
              strokeWidth="1"
            />
          </pattern>
        </defs>
        <rect width="400" height="200" fill={surface} />
        <rect width="400" height="200" fill={`url(#grid-${key}-${hash})`} />
        <g transform={`translate(290 100) rotate(${rot})`}>
          {key === "science" || key === "space" ? (
            <>
              <circle r="76" fill="none" stroke={accent} strokeOpacity="0.22" strokeWidth="1.5" />
              <ellipse rx="96" ry="30" fill="none" stroke={accent} strokeOpacity="0.45" strokeWidth="1.5" transform="rotate(-18)" />
              <circle r="24" fill={accent} fillOpacity="0.16" stroke={accent} strokeWidth="2" />
              <circle cx="80" cy="-22" r="5" fill={accent} />
            </>
          ) : key === "technology" || key === "logic" ? (
            <>
              <rect x="-56" y="-56" width="112" height="112" rx="18" fill="none" stroke={accent} strokeOpacity="0.28" strokeWidth="1.5" />
              <rect x="-32" y="-32" width="64" height="64" rx="10" fill={accent} fillOpacity="0.14" stroke={accent} strokeWidth="2" />
              <path d="M-95 0 H-56 M56 0 H95 M0 -95 V-56 M0 56 V95" stroke={accent} strokeOpacity="0.5" strokeWidth="1.5" />
              <circle cx="0" cy="0" r="8" fill={accent} />
            </>
          ) : key === "nature" || key === "geography" ? (
            <>
              <path d="M-140 50 Q-60 -50 10 15 T140 -25" fill="none" stroke={accent} strokeOpacity="0.5" strokeWidth="2" />
              <path d="M-140 72 Q-50 -20 30 35 T140 0" fill="none" stroke={accent} strokeOpacity="0.28" strokeWidth="1.5" />
              <circle cx="-18" cy="-8" r="22" fill={accent} fillOpacity="0.14" stroke={accent} strokeWidth="1.5" />
              <circle cx="48" cy="18" r="6" fill={accent} />
            </>
          ) : key === "history" || key === "culture" ? (
            <>
              <polygon points="0,-72 62,36 -62,36" fill={accent} fillOpacity="0.12" stroke={accent} strokeOpacity="0.45" strokeWidth="2" />
              <polygon points="0,-42 36,20 -36,20" fill="none" stroke={accent} strokeOpacity="0.7" strokeWidth="1.5" />
              <line x1="-88" y1="50" x2="88" y2="50" stroke={accent} strokeOpacity="0.35" strokeWidth="1.5" />
            </>
          ) : (
            <>
              <circle r="68" fill="none" stroke={accent} strokeOpacity="0.3" strokeWidth="1.5" strokeDasharray="8 8" />
              <polygon points="0,-48 44,0 0,48 -44,0" fill={accent} fillOpacity="0.15" stroke={accent} strokeWidth="2" />
              <circle r="7" fill={accent} />
            </>
          )}
        </g>
        <text
          x="22"
          y="34"
          fill={accent}
          fillOpacity="0.9"
          fontSize="11"
          fontFamily="var(--font-jetbrains), monospace"
          letterSpacing="2"
        >
          {meta.label.toUpperCase()}
        </text>
      </svg>
    </div>
  );
}
