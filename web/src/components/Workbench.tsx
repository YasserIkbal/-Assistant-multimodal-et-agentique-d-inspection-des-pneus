"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, api } from "@/lib/api";
import { DEMO_USERS } from "@/lib/users";
import type { Health, Turn } from "@/lib/types";
import { AnswerCard } from "./AnswerCard";
import { Composer } from "./Composer";
import { Header } from "./Header";
import { Rail } from "./Rail";
import { SourcePanel } from "./SourcePanel";

const EXAMPLES = [
  "Comment lire le code DOT d'un pneu ?",
  "Quel est l'âge maximal d'un pneu poids lourd ?",
  "À quelle fréquence contrôler la pression des pneus tourisme ?",
];
const PHOTOS = [
  { file: "pneu-a-lisible.png", label: "Pneu A, lisible" },
  { file: "pneu-b-lisible.png", label: "Pneu B, lisible" },
  { file: "pneu-a-partiel.png", label: "Pneu A, DOT partiel" },
  { file: "pneu-a-illisible.png", label: "Pneu A, illisible" },
];

const msg = (e: unknown) => (e instanceof Error ? e.message : "Erreur inconnue.");

export function Workbench() {
  const [userId, setUserId] = useState("tech_casa");
  const [health, setHealth] = useState<Health | null>(null);
  const [offline, setOffline] = useState(false);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [railOpen, setRailOpen] = useState(false);
  const [src, setSrc] = useState<{ turnId: string; index: number } | null>(null);
  const pick = useRef<HTMLInputElement>(null);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const saved = localStorage.getItem("pneudoc_user");
    const id = DEMO_USERS.some((u) => u.id === saved) ? saved! : "tech_casa";
    document.cookie = `pneudoc_user=${id}; path=/; SameSite=Lax`;
    setUserId(id);
  }, []);

  useEffect(() => {
    api.health().then((h) => { setHealth(h); setOffline(false); }).catch(() => setOffline(true));
  }, [userId]);

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns.length, turns.at(-1)?.state]);

  function changeUser(id: string) {
    localStorage.setItem("pneudoc_user", id);
    document.cookie = `pneudoc_user=${id}; path=/; SameSite=Lax`;
    setUserId(id);
    setTurns([]);
    setSrc(null);
  }

  const patch = useCallback((id: string, p: Partial<Turn>) => setTurns((t) => t.map((x) => (x.id === id ? { ...x, ...p } : x))), []);

  async function send(q = text, f = file) {
    if (!q.trim()) return;
    const id = crypto.randomUUID();
    setTurns((t) => [...t, { id, question: q.trim(), state: "loading", photo: f ? { url: URL.createObjectURL(f), name: f.name } : undefined }]);
    setText("");
    setFile(null);
    try {
      const result = f ? await api.analyze(f, q.trim()) : await api.ask(q.trim());
      patch(id, { state: "done", result });
    } catch (e) {
      patch(id, { state: "error", error: msg(e) });
    }
  }

  async function approve(id: string) {
    const t = turns.find((x) => x.id === id);
    const a = t?.result?.proposed_action;
    if (!a) return;
    patch(id, { busy: "approve", actionError: undefined });
    try {
      const result = await api.approve(a.pending_id, a.content_hash);
      patch(id, { busy: undefined, result });
    } catch (e) {
      patch(id, { busy: undefined, actionError: msg(e) });
    }
  }

  async function cancel(id: string) {
    const a = turns.find((x) => x.id === id)?.result?.proposed_action;
    if (!a) return;
    patch(id, { busy: "cancel", actionError: undefined });
    try {
      await api.cancel(a.pending_id);
      patch(id, { busy: undefined, cancelled: true });
    } catch (e) {
      patch(id, { busy: undefined, actionError: msg(e) });
    }
  }

  async function demoPhoto(name: string) {
    const blob = await (await fetch(`/demo/${name}`)).blob();
    setFile(new File([blob], name, { type: blob.type || "image/png" }));
    setText("Analyse ce pneu pour VH03-AVG");
  }

  const srcTurn = src ? turns.find((t) => t.id === src.turnId) : undefined;
  const busy = turns.some((t) => t.state === "loading");

  return (
    <div className="flex min-h-dvh flex-col">
      <Header health={health} offline={offline} onToggleRail={() => setRailOpen((o) => !o)} />
      <div className="mx-auto grid w-full max-w-[1680px] flex-1 xl:grid-cols-[300px_minmax(0,1fr)_auto]">
        <div className={`${railOpen ? "block" : "hidden"} border-b border-line bg-chalk p-5 xl:block xl:border-b-0 xl:border-r`}>
          <Rail userId={userId} onUser={changeUser} health={health} />
        </div>

        <main className="flex min-w-0 flex-col">
          <div className="mx-auto w-full max-w-3xl flex-1 space-y-8 px-4 py-6 sm:px-6">
            {turns.length === 0 ? (
              <section>
                <h1 className="display text-[clamp(2rem,5vw,3.25rem)] leading-[1.05]">Lisez le flanc.<br />Citez la source.</h1>
                <p className="mt-4 max-w-[60ch] text-muted">Posez une question sur l'inspection des pneus ou joignez une photo de flanc : chaque réponse renvoie au passage du document qui la justifie.</p>
                <h2 className="mt-8 font-semibold">Photos de démonstration</h2>
                <ul className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {PHOTOS.map((p) => (
                    <li key={p.file}>
                      <button onClick={() => demoPhoto(p.file)} className="w-full overflow-hidden rounded-xl border border-line bg-paper text-left hover:border-rubber">
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img src={`/demo/${p.file}`} alt="" className="aspect-[4/3] w-full object-cover" />
                        <span className="block px-2.5 py-2 text-sm">{p.label}</span>
                      </button>
                    </li>
                  ))}
                </ul>
                <h2 className="mt-8 font-semibold">Questions d'exemple</h2>
                <ul className="mt-3 space-y-2">
                  {EXAMPLES.map((q) => (
                    <li key={q}><button onClick={() => send(q, null)} className="rounded-lg border border-line bg-paper px-3 py-2 text-left hover:border-rubber">{q}</button></li>
                  ))}
                </ul>
              </section>
            ) : (
              turns.map((t) => (
                <AnswerCard
                  key={t.id}
                  turn={t}
                  selected={src?.turnId === t.id}
                  onOpenSource={(turnId, index) => setSrc({ turnId, index })}
                  onApprove={approve}
                  onCancel={cancel}
                  onAttach={() => pick.current?.click()}
                />
              ))
            )}
            <div ref={end} />
          </div>
          <div className="sticky bottom-0 border-t border-line bg-chalk/95 px-4 py-3 backdrop-blur sm:px-6">
            <div className="mx-auto max-w-3xl">
              <Composer value={text} onChange={setText} file={file} onFile={setFile} onSend={() => send()} busy={busy} pickRef={pick} />
            </div>
          </div>
        </main>

        {src && srcTurn?.result && (
          <div className="xl:w-[440px]">
            <SourcePanel citations={srcTurn.result.citations} index={src.index} onIndex={(i) => setSrc({ ...src, index: i })} onClose={() => setSrc(null)} />
          </div>
        )}
      </div>
    </div>
  );
}
