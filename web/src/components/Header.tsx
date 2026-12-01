"use client";

import { Menu } from "lucide-react";
import type { Health } from "@/lib/types";

function Mark() {
  // Coupe de bande de roulement : arc de pneu + témoin d'usure jaune.
  return (
    <svg viewBox="0 0 40 40" className="size-9" aria-hidden>
      <circle cx="20" cy="20" r="17" fill="none" stroke="#f5f5f1" strokeWidth="5" strokeDasharray="6 3.2" />
      <circle cx="20" cy="20" r="9.5" fill="none" stroke="#f0b323" strokeWidth="3" />
      <circle cx="20" cy="20" r="2.5" fill="#f5f5f1" />
    </svg>
  );
}

export function ModeBadge({ health, offline }: { health: Health | null; offline: boolean }) {
  if (offline)
    return (
      <span className="inline-flex items-center gap-2 rounded-full bg-brake px-3 py-1 text-sm font-medium text-white">
        <span className="size-2 rounded-full bg-white" /> API hors ligne
      </span>
    );
  if (!health)
    return (
      <span className="inline-flex items-center gap-2 text-sm text-white/70">
        <span className="dot-blink size-2 rounded-full bg-wear" /> Connexion à l'API…
      </span>
    );
  const simulated = Object.entries(health.versions)
    .filter(([k]) => k === "llm" || k === "vlm")
    .some(([, v]) => String(v).includes("mock"));
  return simulated ? (
    <span
      className="inline-flex items-center gap-2 rounded-full border border-wear/70 px-3 py-1 text-sm font-medium text-wear"
      title="Démonstration hors ligne : le LLM et le modèle de vision sont des simulateurs. Les réponses ne reflètent pas un vrai modèle."
    >
      <span className="size-2 rounded-full bg-wear" /> Modèles simulés
    </span>
  ) : (
    <span className="inline-flex items-center gap-2 rounded-full border border-white/30 px-3 py-1 text-sm text-white">
      <span className="size-2 rounded-full bg-[#4fd1b5]" /> API connectée
    </span>
  );
}

export function Header({
  health,
  offline,
  onToggleRail,
}: {
  health: Health | null;
  offline: boolean;
  onToggleRail: () => void;
}) {
  return (
    <header className="bg-rubber text-paper">
      <div className="mx-auto flex max-w-[1680px] items-center gap-4 px-4 py-3 sm:px-6">
        <button
          type="button"
          onClick={onToggleRail}
          className="grid size-10 place-items-center rounded-md border border-white/20 xl:hidden"
          aria-label="Afficher le profil et l'équipement"
        >
          <Menu className="size-5" />
        </button>
        <Mark />
        <div className="leading-none">
          <div className="display text-2xl text-paper">PneuDoc</div>
          <div className="mt-1 hidden text-sm text-white/65 sm:block">Lire un pneu, citer la source</div>
        </div>
        <div className="ml-auto">
          <ModeBadge health={health} offline={offline} />
        </div>
      </div>
      <div className="wear-notch h-1.5" />
    </header>
  );
}
