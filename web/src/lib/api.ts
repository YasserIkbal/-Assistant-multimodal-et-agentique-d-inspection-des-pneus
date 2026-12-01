import type { History, Health, OpenTickets, StructuredAnswer } from "./types";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

const BASE = "/api/pneudoc";

function humanize(status: number, detail: string): string {
  if (status === 401) return "Session invalide : choisissez de nouveau un profil.";
  if (status === 403) return "Votre profil n'a pas accès à cette ressource.";
  if (status === 404) return detail || "Ressource introuvable.";
  if (status === 413) return "Image trop volumineuse (5 Mo maximum).";
  if (status === 422) return "Identifiant d'équipement invalide. Exemple attendu : VH03-AVG.";
  if (status === 429) return "Trop de requêtes ou quota quotidien atteint. Réessayez plus tard.";
  if (status === 502) return detail;
  return detail || `Erreur inattendue (${status}).`;
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}/${path}`, { ...init, cache: "no-store" });
  } catch {
    throw new ApiError(0, "Connexion impossible. Vérifiez votre réseau.");
  }
  if (!res.ok) {
    let detail = "";
    try {
      const body = await res.json();
      detail = typeof body?.detail === "string" ? body.detail : "";
    } catch {}
    throw new ApiError(res.status, humanize(res.status, detail));
  }
  return (await res.json()) as T;
}

const jsonPost = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  health: () => call<Health>("health"),
  ask: (question: string) => call<StructuredAnswer>("ask", jsonPost({ question })),
  analyze: (file: File, question: string) => {
    const form = new FormData();
    form.set("file", file);
    form.set("question", question);
    return call<StructuredAnswer>("analyze", { method: "POST", body: form });
  },
  approve: (pending_id: string, content_hash: string) =>
    call<StructuredAnswer>("tickets/approve", jsonPost({ pending_id, content_hash })),
  cancel: (pending_id: string) => call<unknown>("tickets/cancel", jsonPost({ pending_id })),
  history: (id: string) => call<History>(`history/${id}`),
  tickets: (id: string) => call<OpenTickets>(`tickets/${id}`),
};

export const documentUrl = (documentId: string, page: number) =>
  `${BASE}/documents/${encodeURIComponent(documentId)}#page=${page}&toolbar=0&navpanes=0`;
export const figureUrl = (elementId: string) => `${BASE}/figures/${encodeURIComponent(elementId)}`;
