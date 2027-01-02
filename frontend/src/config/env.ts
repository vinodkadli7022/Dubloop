// Defaults to the Next.js same-origin proxy (/api/v1 -> BACKEND_API_URL) so HTTP-only
// auth and CSRF cookies stay strictly first-party across Vercel and Render.
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "/api/v1";

const PRODUCTION_SITE_URL = "https://dublooop.vercel.app";

function resolveSiteUrl(): string {
  if (process.env.NEXT_PUBLIC_SITE_URL) {
    return process.env.NEXT_PUBLIC_SITE_URL.replace(/\/$/, "");
  }
  if (process.env.VERCEL_PROJECT_PRODUCTION_URL) {
    return `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL.replace(/^https?:\/\//, "").replace(/\/$/, "")}`;
  }
  if (process.env.VERCEL_URL) {
    return `https://${process.env.VERCEL_URL.replace(/^https?:\/\//, "").replace(/\/$/, "")}`;
  }
  return PRODUCTION_SITE_URL;
}

export const SITE_URL = resolveSiteUrl();

export const CATEGORY_META: Record<
  string,
  { label: string; accent: string; surface: string; tagline: string; cover: string }
> = {
  science: {
    label: "Science",
    accent: "#2DE2B6",
    surface: "#0E2024",
    tagline: "Physics, optics & discoveries",
    cover: "/covers/science.webp",
  },
  technology: {
    label: "Technology",
    accent: "#C8FF3D",
    surface: "#172010",
    tagline: "Systems, AI & energy tech",
    cover: "/covers/technology.webp",
  },
  space: {
    label: "Space",
    accent: "#8975FF",
    surface: "#171429",
    tagline: "Orbits, telescopes & worlds",
    cover: "/covers/space.webp",
  },
  history: {
    label: "History",
    accent: "#FFB454",
    surface: "#241B10",
    tagline: "Empires, craft & turning points",
    cover: "/covers/history.webp",
  },
  geography: {
    label: "Geography",
    accent: "#38BDF8",
    surface: "#0E1D2B",
    tagline: "Tectonics, coastlines & Earth",
    cover: "/covers/geography.webp",
  },
  nature: {
    label: "Nature",
    accent: "#2DE2B6",
    surface: "#0D211D",
    tagline: "Deep oceans & living worlds",
    cover: "/covers/nature.webp",
  },
  sports: {
    label: "Sports",
    accent: "#FFB454",
    surface: "#25180E",
    tagline: "Tactics, rules & match play",
    cover: "/covers/sports.webp",
  },
  language: {
    label: "Language",
    accent: "#BE93FD",
    surface: "#1F152B",
    tagline: "Etymology, roots & wordplay",
    cover: "/covers/language.webp",
  },
  logic: {
    label: "Logic",
    accent: "#8975FF",
    surface: "#14182B",
    tagline: "Patterns & quick deduction",
    cover: "/covers/technology.webp",
  },
  culture: {
    label: "Culture",
    accent: "#FF647C",
    surface: "#24131A",
    tagline: "Cinema, ideas & design",
    cover: "/covers/culture.webp",
  },
  general: {
    label: "General",
    accent: "#AAB2C5",
    surface: "#151923",
    tagline: "Cross-domain curiosities",
    cover: "/covers/science.webp",
  },
};

export const GAME_TYPE_LABELS: Record<string, string> = {
  multiple_choice: "Trivia",
  true_false: "True or False",
  word_scramble: "Word Sprint",
  matching: "Concept Match",
};

export interface GameFormatTheme {
  id: string;
  label: string;
  shortLabel: string;
  accent: string;
  accentSoft: string;
  border: string;
  tagline: string;
  ctaLabel: string;
}

export const GAME_FORMAT_THEMES: Record<string, GameFormatTheme> = {
  multiple_choice: {
    id: "multiple_choice",
    label: "Trivia",
    shortLabel: "Trivia",
    accent: "#C8FF3D",
    accentSoft: "rgba(200, 255, 61, 0.12)",
    border: "rgba(200, 255, 61, 0.35)",
    tagline: "Rapid-fire questions with crisp explanations.",
    ctaLabel: "Play Trivia",
  },
  true_false: {
    id: "true_false",
    label: "True or False",
    shortLabel: "True / False",
    accent: "#2DE2B6",
    accentSoft: "rgba(45, 226, 182, 0.12)",
    border: "rgba(45, 226, 182, 0.35)",
    tagline: "Spot fact from myth in seconds.",
    ctaLabel: "Play True / False",
  },
  word_scramble: {
    id: "word_scramble",
    label: "Word Sprint",
    shortLabel: "Word Sprint",
    accent: "#BE93FD",
    accentSoft: "rgba(190, 147, 253, 0.12)",
    border: "rgba(190, 147, 253, 0.35)",
    tagline: "Tap or type tactile tiles to crack the word.",
    ctaLabel: "Play Word Sprint",
  },
  matching: {
    id: "matching",
    label: "Concept Match",
    shortLabel: "Match",
    accent: "#FFB454",
    accentSoft: "rgba(255, 180, 84, 0.12)",
    border: "rgba(255, 180, 84, 0.35)",
    tagline: "Connect key ideas with their exact meaning.",
    ctaLabel: "Play Match",
  },
};

export function getFormatTheme(gameType: string): GameFormatTheme {
  return GAME_FORMAT_THEMES[gameType] ?? GAME_FORMAT_THEMES.multiple_choice!;
}

export const DIFFICULTY_STYLES: Record<string, string> = {
  easy: "text-[#2DE2B6] border-[#2DE2B6]/30 bg-[#2DE2B6]/10",
  medium: "text-[#FFB454] border-[#FFB454]/30 bg-[#FFB454]/10",
  hard: "text-[#FF647C] border-[#FF647C]/30 bg-[#FF647C]/10",
};
