// Proxy serveur vers l'API FastAPI.
// - Le navigateur ne voit jamais les jetons : le profil choisi (cookie) est converti en jeton ici.
// - Seules les routes de l'API PneuDoc sont relayées.
import type { NextRequest } from "next/server";
import { TOKEN_ENV } from "@/lib/server-tokens";

export const dynamic = "force-dynamic";

const API = (process.env.PNEUDOC_API_URL ?? "http://localhost:8080").replace(/\/$/, "");
const ALLOWED = new Set(["health", "ask", "analyze", "history", "tickets", "documents", "figures"]);
const TIMEOUT_MS = 120_000;

function tokenFor(userId: string | undefined): string | null {
  const entry = userId ? TOKEN_ENV[userId] : undefined;
  if (!entry) return null;
  return process.env[entry.env] ?? entry.dev;
}

function json(status: number, detail: string) {
  return new Response(JSON.stringify({ detail }), {
    status,
    headers: { "content-type": "application/json", "cache-control": "no-store" },
  });
}

async function relay(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params;
  if (!path?.length || !ALLOWED.has(path[0])) return json(404, "Route inconnue.");

  const headers = new Headers();
  if (path[0] !== "health") {
    const userId = req.cookies.get("pneudoc_user")?.value;
    const token = tokenFor(userId);
    if (!token) return json(401, "Profil inconnu : choisissez un utilisateur.");
    headers.set("authorization", `Bearer ${token}`);
  }
  const type = req.headers.get("content-type");
  if (type) headers.set("content-type", type);

  const target = `${API}/${path.map(encodeURIComponent).join("/")}${req.nextUrl.search}`;
  const hasBody = req.method !== "GET" && req.method !== "HEAD";
  try {
    const upstream = await fetch(target, {
      method: req.method,
      headers,
      body: hasBody ? await req.arrayBuffer() : undefined,
      signal: AbortSignal.timeout(TIMEOUT_MS),
      cache: "no-store",
    });
    const out = new Headers({ "cache-control": "no-store" });
    const ct = upstream.headers.get("content-type");
    if (ct) out.set("content-type", ct);
    return new Response(upstream.body, { status: upstream.status, headers: out });
  } catch {
    return json(502, "API PneuDoc injoignable. Vérifiez que le serveur tourne sur " + API + ".");
  }
}

export { relay as GET, relay as POST };
