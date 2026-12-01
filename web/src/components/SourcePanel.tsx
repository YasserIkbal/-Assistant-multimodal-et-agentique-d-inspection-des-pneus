"use client";

import { ExternalLink, X } from "lucide-react";
import { useState } from "react";
import { documentUrl, figureUrl } from "@/lib/api";
import { prettyDoc } from "@/lib/parse";
import type { Citation } from "@/lib/types";

function Figure({ id }: { id: string }) {
  const [ok, setOk] = useState(true);
  if (!ok) return null;
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={figureUrl(id)} alt="Figure extraite du document" onError={() => setOk(false)} className="max-h-56 rounded-lg border border-line" />;
}

export function SourcePanel({
  citations,
  index,
  onIndex,
  onClose,
}: {
  citations: Citation[];
  index: number;
  onIndex: (i: number) => void;
  onClose: () => void;
}) {
  const c = citations[index];
  if (!c) return null;
  const url = documentUrl(c.document_id, c.page);
  return (
    <aside aria-label="Source citée" className="fixed inset-0 z-40 flex flex-col bg-paper xl:static xl:z-auto xl:border-l xl:border-line">
      <div className="flex items-center gap-2 border-b border-line p-3">
        <h2 className="display text-lg">Source</h2>
        <a href={url.split("#")[0]} target="_blank" rel="noreferrer" className="ml-auto inline-flex items-center gap-1.5 text-sm underline">
          Ouvrir le PDF <ExternalLink className="size-4" />
        </a>
        <button onClick={onClose} className="grid size-9 place-items-center rounded-md border border-line" aria-label="Fermer la source"><X className="size-4" /></button>
      </div>
      <ul className="flex gap-2 overflow-x-auto border-b border-line p-3">
        {citations.map((x, i) => (
          <li key={x.element_id}>
            <button onClick={() => onIndex(i)} aria-pressed={i === index} className={`whitespace-nowrap rounded-md border px-2.5 py-1 text-sm ${i === index ? "border-rubber bg-rubber text-paper" : "border-line"}`}>
              {prettyDoc(x.document_id)}, p. {x.page}
            </button>
          </li>
        ))}
      </ul>
      <div className="flex-1 space-y-3 overflow-y-auto p-3">
        <Figure key={c.element_id} id={c.element_id} />
        <iframe key={url} src={url} title={`${prettyDoc(c.document_id)}, page ${c.page}`} className="h-[70vh] w-full rounded-lg border border-line" />
      </div>
    </aside>
  );
}
