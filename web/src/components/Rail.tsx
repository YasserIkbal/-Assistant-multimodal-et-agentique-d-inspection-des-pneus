"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { formatDate, prettyKind } from "@/lib/parse";
import { DEMO_USERS } from "@/lib/users";
import type { Health, History, OpenTickets } from "@/lib/types";

export function Rail({
  userId,
  onUser,
  health,
}: {
  userId: string;
  onUser: (id: string) => void;
  health: Health | null;
}) {
  const [eq, setEq] = useState("VH03-AVG");
  const [state, setState] = useState<"idle" | "loading" | "done" | "error">("idle");
  const [hist, setHist] = useState<History | null>(null);
  const [tk, setTk] = useState<OpenTickets | null>(null);
  const [err, setErr] = useState("");

  async function lookup(e: React.FormEvent) {
    e.preventDefault();
    if (!eq.trim()) return;
    setState("loading");
    try {
      const [h, t] = await Promise.all([api.history(eq.trim()), api.tickets(eq.trim())]);
      setHist(h);
      setTk(t);
      setState("done");
    } catch (x) {
      setErr(x instanceof Error ? x.message : "Erreur inconnue.");
      setState("error");
    }
  }

  return (
    <div className="space-y-8">
      <section>
        <h2 className="display text-lg">Profil</h2>
        <div role="radiogroup" aria-label="Profil de démonstration" className="mt-3 space-y-2">
          {DEMO_USERS.map((u) => (
            <button
              key={u.id}
              role="radio"
              aria-checked={userId === u.id}
              onClick={() => onUser(u.id)}
              className={`w-full rounded-lg border px-3 py-2 text-left ${userId === u.id ? "border-rubber bg-rubber text-paper" : "border-line bg-paper hover:border-rubber"}`}
            >
              <div className="font-medium">{u.name}</div>
              <div className={`text-sm ${userId === u.id ? "text-white/75" : "text-muted"}`}>
                {u.sites.length ? u.sites.join(", ") : "Aucun site"} · {u.canWrite ? "peut proposer un ticket" : "lecture seule"}
              </div>
            </button>
          ))}
        </div>
      </section>

      <section>
        <h2 className="display text-lg">Équipement</h2>
        <form onSubmit={lookup} className="mt-3 flex gap-2">
          <input value={eq} onChange={(e) => setEq(e.target.value)} aria-label="Identifiant d'équipement" className="min-w-0 flex-1 rounded-lg border border-line bg-paper px-3 py-2 font-mono" />
          <button className="rounded-lg bg-rubber px-3 py-2 font-medium text-paper">Consulter</button>
        </form>
        {state === "loading" && <p className="mt-3 text-muted">Chargement…</p>}
        {state === "error" && <p role="alert" className="mt-3 rounded-lg bg-brake-soft px-3 py-2 text-brake">{err}</p>}
        {state === "done" && hist && tk && (
          <div className="mt-4 space-y-4 text-sm">
            <div>
              <h3 className="font-semibold">Historique</h3>
              {hist.interventions.length === 0 ? (
                <p className="text-muted">Aucune intervention.</p>
              ) : (
                <ul className="mt-1 space-y-1.5">
                  {hist.interventions.map((i, k) => (
                    <li key={k}><span className="font-medium">{formatDate(i.date)}</span> · {prettyKind(i.kind)}<br /><span className="text-muted">{i.note}</span></li>
                  ))}
                </ul>
              )}
            </div>
            <div>
              <h3 className="font-semibold">Tickets ouverts</h3>
              {tk.tickets.length === 0 ? (
                <p className="text-muted">Aucun ticket ouvert.</p>
              ) : (
                <ul className="mt-1 space-y-1.5">
                  {tk.tickets.map((t) => (
                    <li key={t.ticket_id}><span className="font-mono">{t.ticket_id}</span> · {t.title}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}
      </section>

      {health && (
        <section className="text-sm text-muted">
          <h2 className="display text-lg text-ink">API</h2>
          <p className="mt-2">{health.documents} documents · {health.elements} éléments indexés</p>
          <p className="mt-1 font-mono text-xs">{Object.entries(health.versions).filter(([, v]) => typeof v !== "object").map(([k, v]) => `${k}=${String(v)}`).join("  ")}</p>
        </section>
      )}
    </div>
  );
}
