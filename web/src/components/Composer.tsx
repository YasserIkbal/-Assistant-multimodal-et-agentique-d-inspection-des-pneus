"use client";

import { ImagePlus, SendHorizontal, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";

const MAX = 5 * 1024 * 1024;

export function Composer({
  value,
  onChange,
  file,
  onFile,
  onSend,
  busy,
  pickRef,
}: {
  value: string;
  onChange: (v: string) => void;
  file: File | null;
  onFile: (f: File | null) => void;
  onSend: () => void;
  busy: boolean;
  pickRef: React.RefObject<HTMLInputElement | null>;
}) {
  const [err, setErr] = useState<string | null>(null);
  const [drag, setDrag] = useState(false);
  const [preview, setPreview] = useState<string | null>(null);
  const area = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (!file) return setPreview(null);
    const u = URL.createObjectURL(file);
    setPreview(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);

  useEffect(() => {
    const el = area.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 180) + "px";
  }, [value]);

  function take(f: File | undefined | null) {
    if (!f) return;
    if (!f.type.startsWith("image/")) return setErr("Seules les images sont acceptées (PNG, JPEG).");
    if (f.size > MAX) return setErr("Image trop lourde : 5 Mo maximum.");
    setErr(null);
    onFile(f);
  }

  const can = !busy && value.trim().length > 0;

  return (
    <div
      className={`rounded-2xl border bg-paper p-3 ${drag ? "border-rubber border-dashed" : "border-line"}`}
      onDragOver={(e) => {
        e.preventDefault();
        setDrag(true);
      }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDrag(false);
        take(e.dataTransfer.files[0]);
      }}
    >
      {file && preview && (
        <div className="mb-2 flex items-center gap-3">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={preview} alt="" className="size-14 rounded-lg object-cover" />
          <span className="truncate text-sm">{file.name}</span>
          <button type="button" onClick={() => onFile(null)} className="ml-auto grid size-8 place-items-center rounded-md border border-line" aria-label="Retirer la photo">
            <X className="size-4" />
          </button>
        </div>
      )}
      <div className="flex items-end gap-2">
        <input ref={pickRef} type="file" accept="image/*" hidden onChange={(e) => { take(e.target.files?.[0]); e.target.value = ""; }} />
        <button type="button" onClick={() => pickRef.current?.click()} className="grid size-11 shrink-0 place-items-center rounded-lg border border-line hover:border-rubber" aria-label="Joindre une photo de pneu">
          <ImagePlus className="size-5" />
        </button>
        <textarea
          ref={area}
          rows={1}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onPaste={(e) => take(Array.from(e.clipboardData.files).find((f) => f.type.startsWith("image/")))}
          onKeyDown={(e) => {
            if (e.key === "Enter" && (e.ctrlKey || e.metaKey) && can) onSend();
          }}
          placeholder="Posez une question ou joignez une photo de flanc…"
          aria-label="Votre question"
          className="max-h-44 min-h-11 flex-1 resize-none rounded-lg bg-transparent px-2 py-2.5 outline-none"
        />
        <button type="button" disabled={!can} onClick={onSend} className="grid size-11 shrink-0 place-items-center rounded-lg bg-rubber text-paper disabled:opacity-40" aria-label="Envoyer">
          <SendHorizontal className="size-5" />
        </button>
      </div>
      {err && <p role="alert" className="mt-2 text-sm text-brake">{err}</p>}
      <p className="mt-2 px-1 text-xs text-muted">
        Aide documentaire : aucun avis de sécurité, aucune décision automatique. Données et utilisateurs fictifs.
      </p>
    </div>
  );
}
