export const RECOMMENDATION_REASON_LABELS: Record<string, string> = {
  HIGH_QUALITY: "Quality Verified",
  TRENDING_TOPIC: "Trending",
  FRESH_CONTENT: "Recently Added",
  CATEGORY_PREFERENCE: "Matches Your Interests",
  EXPLORATION: "New Discovery",
  ENGAGEMENT_RATE: "Popular with Players",
  DIVERSITY_BOOST: "Varied Pick",
};

export const QUALITY_SCORE_TOOLTIP =
  "Weighted score across factuality (35%), playability (25%), originality (15%), difficulty alignment (10%), clarity (10%), and topic relevance (5%). Hard safety, schema, playability, and factual gates must all pass before publication.";

const SOURCE_PUBLISHER_LABELS: Record<string, string> = {
  nasa_reference_fixture: "NASA",
  doe_reference_fixture: "U.S. Department of Energy",
  noaa_reference_fixture: "NOAA",
  usgs_reference_fixture: "USGS",
  wikimedia: "Wikimedia",
  hacker_news: "Hacker News",
  rss: "Public News Feed",
  dubloop_curated_fixture: "DubLoop Curated Reference",
  history_reference_fixture: "DubLoop Curated Reference",
  crypto_reference_fixture: "DubLoop Curated Reference",
  sports_reference_fixture: "DubLoop Curated Reference",
  manual_operator_brief: "Editorial Brief",
  manual: "Editorial Topic",
};

export function formatSourcePublisher(sourceName?: string | null): string {
  if (!sourceName) return "Reference Source";
  const key = sourceName.trim().toLowerCase();
  if (SOURCE_PUBLISHER_LABELS[key]) return SOURCE_PUBLISHER_LABELS[key]!;
  return sourceName
    .replace(/_fixture/gi, "")
    .replace(/_reference/gi, "")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

export function formatReasonLabel(code: string): string {
  return RECOMMENDATION_REASON_LABELS[code] || code.replace(/_/g, " ").toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
}

export function getProvenanceDisplay(item: {
  provider?: string | null;
  is_fixture?: boolean;
  model_id?: string | null;
}): { label: string; tone: "cyan" | "amber" | "neutral"; title: string } {
  const prov = (item.provider || "").toLowerCase();
  if (!item.is_fixture && (prov === "groq" || prov === "gemini")) {
    const provName = prov === "groq" ? "Groq" : "Gemini";
    return {
      label: "AI Generated",
      tone: "cyan",
      title: `Generated live via ${provName}${item.model_id ? ` (${item.model_id})` : ""} and evaluated before publication.`,
    };
  }
  return {
    label: "Curated Demo",
    tone: "amber",
    title: "Curated demonstration game evaluated through the same quality gates as AI-generated games.",
  };
}

export function formatQualityLabel(score: number): string {
  const rounded = Number.isInteger(score) ? String(score) : score.toFixed(1);
  return `Quality ${rounded}/100`;
}

export function isValidExternalUrl(url?: string | null): boolean {
  if (!url) return false;
  try {
    const parsed = new URL(url);
    return (
      (parsed.protocol === "https:" || parsed.protocol === "http:") &&
      !parsed.hostname.endsWith(".local")
    );
  } catch {
    return false;
  }
}
