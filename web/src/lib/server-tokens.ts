// SERVEUR UNIQUEMENT : ne jamais importer depuis un composant client (le bundle navigateur exposerait les jetons).
// Jetons de développement par défaut (identiques à data/users.json) et variable d'environnement de remplacement.
export const TOKEN_ENV: Record<string, { env: string; dev: string }> = {
  tech_casa: { env: "PNEUDOC_TOKEN_TECH_CASA", dev: "demo-token-tech-casa" },
  resp_casa: { env: "PNEUDOC_TOKEN_RESP_CASA", dev: "demo-token-resp-casa" },
  tech_rabat: { env: "PNEUDOC_TOKEN_TECH_RABAT", dev: "demo-token-tech-rabat" },
  guest: { env: "PNEUDOC_TOKEN_GUEST", dev: "demo-token-guest" },
};
