import { CATEGORY_META } from "@/config/env";
import { cn } from "@/utils/cn";

type ArtTheme =
  | "telescope"
  | "battery"
  | "ocean"
  | "roman"
  | "crypto"
  | "cricket"
  | "volcano"
  | "language"
  | "space"
  | "tech"
  | "nature"
  | "history"
  | "general";

function detectTheme(category: string, title: string): ArtTheme {
  const t = title.toLowerCase();
  if (/webb|telescope|exoplanet|optics|infrared|nebula|photon/.test(t)) return "telescope";
  if (/battery|batteries|lithium|\bev\b|electric|grid|energy/.test(t)) return "battery";
  if (/vent|ocean|deep-sea|hydrothermal|coral|whale|sea/.test(t)) return "ocean";
  if (/roman|concrete|pantheon|harbor|ancient|empire/.test(t)) return "roman";
  if (/zero-knowledge|crypto|proof|cipher|byzantine|hash|security/.test(t)) return "crypto";
  if (/cricket|dls|wicket|over|match|sport|football|soccer/.test(t)) return "cricket";
  if (/ring of fire|tectonic|volcan|subduction|quake|earthquake/.test(t)) return "volcano";
  if (/loanword|etymology|word|scramble|language|arabic|sanskrit|grammar/.test(t)) return "language";
  const k = category.toLowerCase();
  if (k === "space" || k === "science") return "space";
  if (k === "technology" || k === "logic") return "tech";
  if (k === "nature" || k === "geography") return "nature";
  if (k === "history" || k === "culture") return "history";
  return "general";
}

/** Original topic-aware editorial vector covers (no broken external stock URLs or license ambiguity). */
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
  const theme = detectTheme(key, title);

  let hash = 0;
  for (let i = 0; i < title.length; i++) hash = (hash * 31 + title.charCodeAt(i)) % 997;

  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-xl border border-[#242B31]",
        className,
      )}
      style={{
        background: `linear-gradient(135deg, ${surface} 0%, #0E1216 100%)`,
      }}
      aria-hidden="true"
    >
      <svg viewBox="0 0 400 200" className="h-full w-full" preserveAspectRatio="xMidYMid slice">
        <defs>
          <pattern id={`grid-${key}-${hash}`} width="28" height="28" patternUnits="userSpaceOnUse">
            <path d="M 28 0 L 0 0 0 28" fill="none" stroke={accent} strokeOpacity="0.08" strokeWidth="1" />
          </pattern>
        </defs>
        <rect width="400" height="200" fill={`url(#grid-${key}-${hash})`} />

        {/* Subtle ambient corner glow */}
        <circle cx="310" cy="95" r="110" fill={accent} fillOpacity="0.06" />

        {theme === "telescope" && (
          <g transform="translate(278 100)">
            {/* Hexagonal gold-mirror cluster inspired by space telescopes */}
            {[
              [0, 0],
              [0, -34],
              [0, 34],
              [-30, -17],
              [-30, 17],
              [30, -17],
              [30, 17],
            ].map(([cx, cy], idx) => (
              <polygon
                key={idx}
                points={`${cx},${cy! - 16} ${cx! + 14},${cy! - 8} ${cx! + 14},${cy! + 8} ${cx},${cy! + 16} ${cx! - 14},${cy! + 8} ${cx! - 14},${cy! - 8}`}
                fill={idx === 0 ? accent : surface}
                fillOpacity={idx === 0 ? "0.28" : "0.65"}
                stroke={accent}
                strokeOpacity={idx === 0 ? "0.95" : "0.55"}
                strokeWidth="1.6"
              />
            ))}
            <circle cx="-115" cy="-42" r="2.2" fill={accent} fillOpacity="0.7" />
            <circle cx="-82" cy="48" r="1.8" fill="#F2F5F7" fillOpacity="0.45" />
            <circle cx="78" cy="-46" r="2" fill={accent} fillOpacity="0.6" />
          </g>
        )}

        {theme === "battery" && (
          <g transform="translate(278 100)">
            <rect x="-78" y="-38" width="144" height="76" rx="12" fill={surface} fillOpacity="0.7" stroke={accent} strokeWidth="2" />
            <rect x="66" y="-16" width="12" height="32" rx="4" fill={accent} fillOpacity="0.55" />
            <rect x="-64" y="-24" width="32" height="48" rx="5" fill={accent} fillOpacity="0.75" />
            <rect x="-24" y="-24" width="32" height="48" rx="5" fill={accent} fillOpacity="0.45" />
            <rect x="16" y="-24" width="32" height="48" rx="5" fill={accent} fillOpacity="0.22" />
            <path d="M-2 -34 L-14 2 H-2 L-8 34 L12 -6 H0 Z" fill="#0B0D0E" stroke={accent} strokeWidth="1.4" />
          </g>
        )}

        {theme === "ocean" && (
          <g transform="translate(0 0)">
            <path d="M0 155 Q90 120 185 152 T400 138 V200 H0 Z" fill={accent} fillOpacity="0.14" />
            <path d="M250 158 L266 105 L284 105 L302 158 Z" fill={surface} stroke={accent} strokeWidth="1.8" />
            <path d="M312 152 L322 118 L334 118 L346 152 Z" fill={surface} stroke={accent} strokeOpacity="0.7" strokeWidth="1.5" />
            {[
              [275, 84, 7],
              [266, 62, 11],
              [282, 42, 6],
              [328, 92, 5],
              [324, 70, 9],
            ].map(([cx, cy, r], i) => (
              <circle key={i} cx={cx} cy={cy} r={r} fill="none" stroke={accent} strokeOpacity={0.7 - i * 0.1} strokeWidth="1.5" />
            ))}
          </g>
        )}

        {theme === "roman" && (
          <g transform="translate(275 110)">
            <line x1="-110" y1="44" x2="110" y2="44" stroke={accent} strokeOpacity="0.55" strokeWidth="2" />
            {[-72, -24, 24, 72].map((x) => (
              <path key={x} d={`M${x - 18} 44 V-4 A18 18 0 0 1 ${x + 18} -4 V44`} fill={accent} fillOpacity="0.12" stroke={accent} strokeOpacity="0.65" strokeWidth="1.8" />
            ))}
            <rect x="-102" y="-36" width="204" height="12" rx="3" fill={surface} stroke={accent} strokeOpacity="0.5" strokeWidth="1.5" />
          </g>
        )}

        {theme === "crypto" && (
          <g transform="translate(285 100)">
            <path d="M-24 -12 V-28 A24 24 0 0 1 24 -28 V-12" fill="none" stroke={accent} strokeWidth="3" />
            <rect x="-36" y="-12" width="72" height="58" rx="10" fill={surface} stroke={accent} strokeWidth="2" />
            <circle cx="0" cy="14" r="7" fill={accent} />
            <rect x="-2.5" y="18" width="5" height="14" rx="2" fill={accent} />
            <path d="M-92 -22 H-54 M-82 22 H-50 M52 -16 H94 M52 16 H84" stroke={accent} strokeOpacity="0.4" strokeWidth="1.5" strokeDasharray="4 4" />
          </g>
        )}

        {theme === "cricket" && (
          <g transform="translate(280 100)">
            <path d="M-110 42 Q-20 -70 72 18" fill="none" stroke={accent} strokeOpacity="0.65" strokeWidth="2" strokeDasharray="6 5" />
            <circle cx="72" cy="18" r="10" fill={accent} fillOpacity="0.25" stroke={accent} strokeWidth="2" />
            <line x1="-22" y1="-8" x2="-22" y2="54" stroke={accent} strokeOpacity="0.7" strokeWidth="3" />
            <line x1="-4" y1="-8" x2="-4" y2="54" stroke={accent} strokeOpacity="0.7" strokeWidth="3" />
            <line x1="14" y1="-8" x2="14" y2="54" stroke={accent} strokeOpacity="0.7" strokeWidth="3" />
            <line x1="-26" y1="-10" x2="18" y2="-10" stroke={accent} strokeWidth="3" />
          </g>
        )}

        {theme === "volcano" && (
          <g transform="translate(275 110)">
            <path d="M-130 50 L-44 -34 L-18 -24 L6 -44 L44 50 Z" fill={accent} fillOpacity="0.14" stroke={accent} strokeOpacity="0.65" strokeWidth="2" />
            <path d="M-24 -28 Q-8 -60 12 -52 Q32 -44 38 -64" fill="none" stroke={accent} strokeOpacity="0.7" strokeWidth="1.8" />
            <path d="M-140 50 Q-60 22 25 58 T140 42" fill="none" stroke={accent} strokeOpacity="0.45" strokeWidth="1.6" />
          </g>
        )}

        {theme === "language" && (
          <g transform="translate(278 100)">
            {[-48, 0, 48].map((x, idx) => (
              <g key={x} transform={`translate(${x} ${idx === 1 ? -12 : 8}) rotate(${(idx - 1) * 8})`}>
                <rect x="-20" y="-22" width="40" height="44" rx="8" fill={surface} stroke={accent} strokeOpacity={idx === 1 ? "0.95" : "0.55"} strokeWidth="1.8" />
                <text x="0" y="7" textAnchor="middle" fill={accent} fontSize="20" fontFamily="monospace" fontWeight="700">
                  {["A", "Z", "Ω"][idx]}
                </text>
              </g>
            ))}
          </g>
        )}

        {(theme === "space" || theme === "tech" || theme === "nature" || theme === "history" || theme === "general") && (
          <g transform={`translate(285 100) rotate(${(hash % 24) - 12})`}>
            {theme === "space" ? (
              <>
                <circle r="68" fill="none" stroke={accent} strokeOpacity="0.22" strokeWidth="1.5" />
                <ellipse rx="90" ry="26" fill="none" stroke={accent} strokeOpacity="0.55" strokeWidth="1.6" transform="rotate(-16)" />
                <circle r="22" fill={accent} fillOpacity="0.2" stroke={accent} strokeWidth="2" />
                <circle cx="76" cy="-18" r="5" fill={accent} />
              </>
            ) : theme === "tech" ? (
              <>
                <rect x="-50" y="-50" width="100" height="100" rx="16" fill="none" stroke={accent} strokeOpacity="0.3" strokeWidth="1.5" />
                <rect x="-28" y="-28" width="56" height="56" rx="10" fill={accent} fillOpacity="0.16" stroke={accent} strokeWidth="2" />
                <path d="M-86 0 H-50 M50 0 H86 M0 -86 V-50 M0 50 V86" stroke={accent} strokeOpacity="0.5" strokeWidth="1.6" />
                <circle r="7" fill={accent} />
              </>
            ) : theme === "nature" ? (
              <>
                <path d="M-125 42 Q-50 -48 16 14 T125 -22" fill="none" stroke={accent} strokeOpacity="0.55" strokeWidth="2" />
                <path d="M-125 62 Q-45 -18 32 32 T125 0" fill="none" stroke={accent} strokeOpacity="0.3" strokeWidth="1.5" />
                <circle cx="-12" cy="-6" r="18" fill={accent} fillOpacity="0.18" stroke={accent} strokeWidth="1.6" />
              </>
            ) : theme === "history" ? (
              <>
                <polygon points="0,-62 56,34 -56,34" fill={accent} fillOpacity="0.14" stroke={accent} strokeOpacity="0.55" strokeWidth="2" />
                <polygon points="0,-34 32,20 -32,20" fill="none" stroke={accent} strokeOpacity="0.7" strokeWidth="1.5" />
              </>
            ) : (
              <>
                <circle r="60" fill="none" stroke={accent} strokeOpacity="0.3" strokeWidth="1.5" strokeDasharray="8 8" />
                <polygon points="0,-42 40,0 0,42 -40,0" fill={accent} fillOpacity="0.18" stroke={accent} strokeWidth="2" />
                <circle r="6" fill={accent} />
              </>
            )}
          </g>
        )}
      </svg>

      <span
        className="pointer-events-none absolute top-3.5 left-4 font-mono text-[11px] font-semibold uppercase tracking-[0.16em]"
        style={{ color: accent }}
      >
        {meta.label}
      </span>
    </div>
  );
}
