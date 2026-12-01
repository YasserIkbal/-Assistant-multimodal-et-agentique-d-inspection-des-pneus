import type { Sidewall } from "@/lib/parse";

const fmt = (n: number) => n.toLocaleString("fr-FR", { maximumFractionDigits: 1 });

function AgeGauge({ s }: { s: Sidewall }) {
  if (s.age == null) return null;
  const max = Math.max(s.replace ?? 10, s.age * 1.15, 1);
  const pct = (v: number) => `${Math.min(100, (v / max) * 100)}%`;
  const review = s.review;
  const replace = s.replace;
  const zone = replace != null && s.age >= replace ? "remplacement" : review != null && s.age >= review ? "revue" : "ok";
  const label =
    zone === "ok"
      ? "sous l'âge de revue"
      : zone === "revue"
        ? "âge de revue atteint"
        : "âge de remplacement atteint";
  const color = zone === "ok" ? "bg-[#4fd1b5]" : zone === "revue" ? "bg-wear" : "bg-[#ff7b6b]";
  return (
    <div className="mt-6">
      <div className="flex items-baseline justify-between text-sm text-white/70">
        <span>Âge du pneu</span>
        <span className="display text-xl text-paper">
          {fmt(s.age)} ans <span className="font-sans text-sm font-normal text-white/70">· {label}</span>
        </span>
      </div>
      <div
        role="img"
        aria-label={`Âge ${fmt(s.age)} ans, ${label}${review != null ? `, revue à ${fmt(review)} ans` : ""}${replace != null ? `, remplacement à ${fmt(replace)} ans` : ""}`}
        className="relative mt-3 h-3 rounded-full bg-rubber-2"
      >
        <div className={`h-3 rounded-full ${color} plate-in`} style={{ width: pct(s.age) }} />
        {review != null && (
          <span className="absolute -top-1 h-5 w-0.5 bg-wear" style={{ left: pct(review) }} aria-hidden />
        )}
        {replace != null && (
          <span className="absolute -top-1 h-5 w-0.5 bg-[#ff7b6b]" style={{ left: pct(replace) }} aria-hidden />
        )}
      </div>
      <div className="relative mt-2 h-9 text-xs text-white/70" aria-hidden>
        {review != null && (
          <span className="absolute -translate-x-1/2 text-center" style={{ left: pct(review) }}>
            Revue
            <br />
            {fmt(review)} ans
          </span>
        )}
        {replace != null && (
          <span className="absolute right-0 text-right">
            Remplacement
            <br />
            {fmt(replace)} ans
          </span>
        )}
      </div>
    </div>
  );
}

/** Lecture de flanc présentée comme un marquage moulé : taille, code DOT, âge. */
export function SidewallPlate({ s }: { s: Sidewall }) {
  return (
    <section
      aria-label="Marquage lu sur le flanc"
      className="sidewall plate-in relative overflow-hidden rounded-[22px] px-6 pb-5 pt-6 text-paper sm:px-8"
    >
      <div className="text-sm text-white/65">Marquage lu sur la photo</div>
      <div className="molded display mt-2 text-[clamp(1.9rem,5vw,3rem)] leading-none">{s.size ?? "Taille non lue"}</div>

      <div className="mt-6 flex flex-wrap items-center gap-x-5 gap-y-2">
        {s.dot ? (
          <>
            <span className="molded font-mono text-2xl font-medium tracking-[0.12em]">{s.dot}</span>
            <span className="rounded-md border border-white/25 px-2.5 py-1 text-sm">Semaine {s.week}</span>
            <span className="rounded-md border border-white/25 px-2.5 py-1 text-sm">Année {s.year}</span>
          </>
        ) : (
          <span className="rounded-md border border-dashed border-wear/80 px-3 py-1.5 font-mono text-lg tracking-[0.12em] text-wear">
            DOT partiel ou illisible
          </span>
        )}
      </div>

      {s.dot ? (
        <AgeGauge s={s} />
      ) : (
        <p className="mt-5 text-sm text-white/75">Âge inconnu : aucune conclusion sur l'âge n'est tirée.</p>
      )}
    </section>
  );
}
