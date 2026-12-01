// Profils de démonstration (fictifs). Les jetons ne sont utilisés que côté serveur (route proxy).
export type DemoUser = {
  id: string;
  name: string;
  role: string;
  sites: string[];
  canWrite: boolean;
};

export const DEMO_USERS: DemoUser[] = [
  { id: "tech_casa", name: "Technicien Casablanca", role: "Technicien", sites: ["Casablanca"], canWrite: true },
  { id: "resp_casa", name: "Responsable flotte", role: "Responsable", sites: ["Casablanca", "Rabat"], canWrite: true },
  { id: "tech_rabat", name: "Technicien Rabat", role: "Technicien", sites: ["Rabat"], canWrite: true },
  { id: "guest", name: "Invité", role: "Lecture publique", sites: [], canWrite: false },
];
