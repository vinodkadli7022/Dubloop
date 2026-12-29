// Defaults to the Next.js same-origin proxy (/api/v1 -> BACKEND_API_URL) so HTTP-only
// auth and CSRF cookies stay strictly first-party across Vercel and Render.
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "/api/v1";

export const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/$/, "") || "http://localhost:3000";

export const CATEGORY_META: Record<
  string,
  { label: string; accent: string; surface: string; tagline: string }
> = {
  science: {
    label: "Science",
    accent: "#5EEAD4",
    surface: "#0F2424",
    tagline: "Optics, physics & breakthroughs",
  },
  technology: {
    label: "Technology",
    accent: "#C8FF3E",
    surface: "#1B2410",
    tagline: "AI, batteries, crypto & systems",
  },
  space: {
    label: "Space",
    accent: "#A78BFA",
    surface: "#1B162C",
    tagline: "Orbits, telescopes & exoplanets",
  },
  history: {
    label: "History",
    accent: "#FBBF24",
    surface: "#241E0F",
    tagline: "Ancient engineering & turning points",
  },
  geography: {
    label: "Geography",
    accent: "#38BDF8",
    surface: "#0E202C",
    tagline: "Tectonics, oceans & borders",
  },
  nature: {
    label: "Nature",
    accent: "#34D399",
    surface: "#0F251C",
    tagline: "Ecosystems, biology & deep sea",
  },
  sports: {
    label: "Sports",
    accent: "#FB923C",
    surface: "#26180F",
    tagline: "Rules, analytics & strategy",
  },
  language: {
    label: "Language",
    accent: "#F472B6",
    surface: "#26121D",
    tagline: "Etymology, roots & wordplay",
  },
  logic: {
    label: "Logic",
    accent: "#818CF8",
    surface: "#14182B",
    tagline: "Math puzzles & deduction",
  },
  culture: {
    label: "Culture",
    accent: "#FDE047",
    surface: "#24210D",
    tagline: "Design, cinema & ideas",
  },
  general: {
    label: "General",
    accent: "#94A3B8",
    surface: "#161B20",
    tagline: "Cross-domain curiosities",
  },
};

export const GAME_TYPE_LABELS: Record<string, string> = {
  multiple_choice: "Trivia",
  true_false: "True / False",
  word_scramble: "Word Sprint",
  matching: "Concept Match",
};

export const DIFFICULTY_STYLES: Record<string, string> = {
  easy: "text-emerald-300 border-emerald-500/30 bg-emerald-500/10",
  medium: "text-amber-300 border-amber-500/30 bg-amber-500/10",
  hard: "text-rose-300 border-rose-500/30 bg-rose-500/10",
};
