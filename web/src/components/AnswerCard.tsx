"use client";

import { Ban, CircleCheck, CircleHelp, FileText, LoaderCircle, Paperclip, TriangleAlert } from "lucide-react";
import type { Turn } from "@/lib/types";
import { prettyDoc, readSidewall } from "@/lib/parse";
import { SidewallPlate } from "./SidewallPlate";

const STATUS: Record<string, { label: string; tone: string; Icon: typeof CircleCheck }> = {
  answered: { label: "Réponse sourcée", tone: "bg-gauge-soft text-gauge", Icon: CircleCheck },
  needs_clarification: { label: "Précision nécessaire", tone: "bg-wear-soft text-rubber", Icon: CircleHelp },
  abstain: { label: "Hors du corpus", tone: "bg-line text-ink", Icon: Ban },
  awaiting_approval: { label: "Brouillon à valider", tone: "bg-wear-soft text-rubber", Icon: TriangleAlert },
  ticket_created: { label: "Ticket créé", tone: "bg-gauge-soft text-gauge", Icon: CircleCheck },
  blocked: { label: "Accès refusé", tone: "bg-brake-soft text-brake", Icon: Ban },
};

export function AnswerCard({
  turn,
  selected,
  onOpenSource,
  onApprove,
  onCancel,
  onAttach,
}: {
  turn: Turn;
  selected: boolean;
  onOpenSource: (turnId: string, index: number) => void;
  onApprove: (turnId: string) => void;
  onCancel: (turnId: string) => void;
  onAttach: () => void;
}) {
  const r = turn.result;
  const side = r ? readSidewall(r) : null;
  const st = r ? (STATUS[r.status] ?? STATUS.answered) : null;

  return (
    <article className="space-y-4" aria-busy={turn.state === "loading"}>
      <div className="flex justify-end">
        <div className="max-w-[min(100%,40rem)] rounded-2xl rounded-br-sm bg-rubber px-4 py-3 text-paper">
          {turn.photo && (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={turn.photo.url} alt={`Photo jointe : ${turn.photo.name}`} className="mb-3 max-h-48 rounded-lg" />
          )}
          <p className="whitespace-pre-wrap">{turn.question}</p>
        </div>
      </div>

      {turn.state === "loading" && (
        <p className="flex items-center gap-2 text-muted" role="status">
          <LoaderCircle className="size-4 animate-spin" /> Recherche dans les documents…
        </p>
      )}

      {turn.state === "error" && (
        <div role="alert" className="rounded-xl border border-brake/40 bg-brake-soft px-4 py-3 text-brake">
          {turn.error}
        </div>
      )}

      {r && st && (
        <div className={`space-y-4 rounded-2xl border bg-paper p-5 sm:p-6 ${selected ? "border-rubber" : "border-line"}`}>
          <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-medium ${st.tone}`}>
            <st.Icon className="size-4" /> {st.label}
          </span>

          {side && <SidewallPlate s={side} />}

          <p className="max-w-[68ch] text-[1.0625rem] leading-relaxed">{r.answer}</p>

          {r.observations.length > 0 && (
            <div>
              <h3 className="font-semibold">Ce que montre la photo</h3>
              <ul className="mt-1 list-disc space-y-1 pl-5 text-muted">
                {r.observations.map((o, i) => (
                  <li key={i}>{o}</li>
                ))}
              </ul>
            </div>
          )}

          {r.uncertainties.length > 0 && (
            <div className="rounded-xl bg-wear-soft px-4 py-3">
              <h3 className="font-semibold">À vérifier</h3>
              <ul className="mt-1 list-disc space-y-1 pl-5">
                {r.uncertainties.map((o, i) => (
                  <li key={i}>{o}</li>
                ))}
              </ul>
            </div>
          )}

          {r.status === "needs_clarification" && r.clarification_question && (
            <div className="rounded-xl border border-wear bg-wear-soft px-4 py-3">
              <p className="font-medium">{r.clarification_question}</p>
              <button
                type="button"
                onClick={onAttach}
                className="mt-2 inline-flex items-center gap-2 rounded-md border border-rubber px-3 py-1.5 text-sm font-medium hover:bg-rubber hover:text-paper"
              >
                <Paperclip className="size-4" /> Joindre une autre photo
              </button>
            </div>
          )}

          {r.proposed_action && !turn.cancelled && r.status === "awaiting_approval" && (
            <section className="rounded-xl border-2 border-rubber p-4" aria-label="Brouillon de ticket">
              <h3 className="font-semibold">Brouillon de ticket pour {r.proposed_action.equipment_id}</h3>
              <p className="mt-1 font-medium">{r.proposed_action.title}</p>
              <pre className="mt-2 whitespace-pre-wrap rounded-lg bg-chalk p-3 font-mono text-sm leading-relaxed">
                {r.proposed_action.description}
              </pre>
              <p className="mt-2 text-sm text-muted">
                Empreinte du contenu : <span className="font-mono">{r.proposed_action.content_hash.slice(0, 12)}</span>.
                Rien n'est créé tant que vous n'approuvez pas.
              </p>
              {turn.actionError && (
                <p role="alert" className="mt-2 text-sm text-brake">
                  {turn.actionError}
                </p>
              )}
              <div className="mt-3 flex flex-wrap gap-3">
                <button
                  type="button"
                  disabled={!!turn.busy}
                  onClick={() => onApprove(turn.id)}
                  className="rounded-md bg-rubber px-4 py-2 font-medium text-paper disabled:opacity-60"
                >
                  {turn.busy === "approve" ? "Création…" : "Approuver et créer le ticket"}
                </button>
                <button
                  type="button"
                  disabled={!!turn.busy}
                  onClick={() => onCancel(turn.id)}
                  className="rounded-md border border-rubber px-4 py-2 font-medium disabled:opacity-60"
                >
                  Annuler
                </button>
              </div>
            </section>
          )}

          {turn.cancelled && <p className="text-muted">Brouillon annulé. Aucun ticket n'a été créé.</p>}

          {r.status === "ticket_created" && r.ticket && (
            <p className="rounded-xl bg-gauge-soft px-4 py-3 text-gauge">
              Ticket <span className="font-mono font-semibold">{r.ticket.ticket_id}</span>{" "}
              {r.ticket.duplicate ? "déjà existant : aucun doublon créé." : "créé après votre approbation."}
            </p>
          )}

          {r.citations.length > 0 && (
            <div>
              <h3 className="font-semibold">Sources</h3>
              <ul className="mt-2 flex flex-wrap gap-2">
                {r.citations.map((c, i) => (
                  <li key={c.element_id}>
                    <button
                      type="button"
                      onClick={() => onOpenSource(turn.id, i)}
                      className="inline-flex items-center gap-1.5 rounded-md border border-line bg-chalk px-2.5 py-1.5 text-sm hover:border-rubber"
                    >
                      <FileText className="size-4" /> {prettyDoc(c.document_id)}, p. {c.page}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <details className="text-sm text-muted">
            <summary className="cursor-pointer">Détails techniques</summary>
            <pre className="mt-2 overflow-x-auto rounded-lg bg-chalk p-3 font-mono text-xs">
              {JSON.stringify({ versions: r.versions, budgets: r.budgets }, null, 2)}
            </pre>
          </details>
        </div>
      )}
    </article>
  );
}
