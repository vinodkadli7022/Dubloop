import { CATEGORY_META } from "@/config/env";

const DISPLAY_TITLE_OVERRIDES: Record<string, string> = {
  "Webb Telescope: Exoplanet Optics": "Beyond the Stars",
  "Solid-State EV Batteries: Fact or Myth": "Future of EV Power",
  "Deep Space & Optics Word Sprint": "Deep Space Words",
  "Deep-Ocean Vents Concept Match": "Secrets of the Abyss",
  "Roman Concrete Chemistry": "Secrets of Ancient Rome",
  "Zero-Knowledge Proofs in 30 Seconds": "Trust Without Secrets",
  "Loanwords & Etymology Scramble": "Word Origins",
  "Cricket DLS Method Breakdown": "Cricket Rain Challenge",
  "Ring of Fire Tectonics Match": "Ring of Fire",
};

/**
 * Maps verbose generated/curated canonical titles to concise, player-friendly display titles.
 * Canonical titles remain preserved in metadata, search, and /engine.
 */
export function getDisplayTitle(canonicalTitle: string): string {
  const exact = DISPLAY_TITLE_OVERRIDES[canonicalTitle];
  if (exact) return exact;
  return canonicalTitle;
}

/**
 * Selects a reusable, topic-specific cover artwork path from /public/covers/.
 * Zero runtime image-generation calls are ever made when loading feeds.
 */
export function getCoverImagePath(category: string, title = ""): string {
  const t = title.toLowerCase();
  if (/webb|telescope|exoplanet|orbit|nebula|photon|star|galaxy|mars|moon|astron/.test(t)) {
    return "/covers/space.webp";
  }
  if (/cricket|dls|wicket|pitch|stadium|sport|football|soccer|tennis|olymp/.test(t)) {
    return "/covers/sports.webp";
  }
  if (/roman|ancient|empire|harbor|dynasty|century|history|medieval|egypt|greek/.test(t)) {
    return "/covers/history.webp";
  }
  if (/vent|ocean|deep-sea|hydrothermal|coral|whale|forest|river|ecosys|biolog/.test(t)) {
    return "/covers/nature.webp";
  }
  if (/ring of fire|tectonic|volcan|subduction|earthquake|continent|mountain|island|geo/.test(t)) {
    return "/covers/geography.webp";
  }
  if (/loanword|etymology|scramble|word|language|sanskrit|arabic|latin|alphabet|grammar/.test(t)) {
    return "/covers/language.webp";
  }
  if (/film|movie|cinema|series|tv|avengers|harry potter|actor|director|music|book|art/.test(t)) {
    return "/covers/culture.webp";
  }
  if (/battery|ev\b|electric|zero-knowledge|crypto|chip|ai\b|software|computer|security|linux|kernel|network/.test(t)) {
    return "/covers/technology.webp";
  }
  const key = category.toLowerCase();
  return CATEGORY_META[key]?.cover ?? "/covers/science.webp";
}

export function getCoverAltText(category: string, title = ""): string {
  const label = CATEGORY_META[category.toLowerCase()]?.label ?? "Game";
  return title ? `${label} cover illustration for ${getDisplayTitle(title)}` : `${label} cover illustration`;
}
