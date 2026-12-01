import type { StructuredAnswer } from "./types";

export type Sidewall = {
  size: string | null;
  dot: string | null;
  week: number | null;
  year: number | null;
  age: number | null;
  /** Politique de flotte lue dans la réponse (en années). */
  review: number | null;
  replace: number | null;
  dotUnreadable: boolean;
};

const num = (s?: string) => (s ? parseFloat(s.replace(",", ".")) : null);

/**
 * Extrait le marquage de flanc à partir du texte renvoyé par l'API.
 * Rien n'est calculé ici : on ne fait que lire ce que l'API (et son code déterministe) a déjà produit.
 * Retourne null si la réponse ne contient aucune lecture de photo.
 */
export function readSidewall(r: StructuredAnswer): Sidewall | null {
  const obs = r.observations.join("\n");
  const size = obs.match(/Marquage lu\s*:\s*([^\n;]+)/i)?.[1]?.trim() ?? null;
  const dotMatch = obs.match(/Code DOT lu\s*:\s*(DOT\s+[A-Z0-9 ]+?)\s*\(semaine\s*(\d+)\s*de\s*(\d{4})\)/i);
  const age = num(obs.match(/âge calculé\s*:\s*([\d.,]+)\s*ans/i)?.[1]);
  const unreadable = r.uncertainties.some((u) => /DOT partiel ou illisible/i.test(u));
  if (!size && !dotMatch && !unreadable) return null;
  const policy = `${r.answer}`;
  return {
    size,
    dot: dotMatch?.[1]?.replace(/\s+/g, " ").trim() ?? null,
    week: dotMatch ? parseInt(dotMatch[2], 10) : null,
    year: dotMatch ? parseInt(dotMatch[3], 10) : null,
    age,
    review: num(policy.match(/revue\s*:\s*([\d.,]+)\s*ans/i)?.[1]),
    replace: num(policy.match(/remplacement\s*:\s*([\d.,]+)\s*ans/i)?.[1]),
    dotUnreadable: unreadable && !dotMatch,
  };
}

export const prettyDoc = (id: string) =>
  id
    .replace(/^guide_/, "Guide ")
    .replace(/^procedure_/, "Procédure ")
    .replace(/^bulletin_/, "Bulletin ")
    .replace(/_/g, " ")
    .replace(/\b(\w)/, (m) => m.toUpperCase())
    .replace(/poids lourd/, "poids lourd")
    .replace(/prise de photo/, "prise de photo");

export const KIND_LABEL: Record<string, string> = {
  inspection_visuelle: "Inspection visuelle",
  controle_pression: "Contrôle de pression",
};
export const prettyKind = (k: string) => KIND_LABEL[k] ?? k.replace(/_/g, " ").replace(/^\w/, (m) => m.toUpperCase());

export const formatDate = (iso: string) => {
  const d = new Date(iso + "T00:00:00");
  return isNaN(d.getTime()) ? iso : d.toLocaleDateString("fr-FR", { day: "numeric", month: "short", year: "numeric" });
};
