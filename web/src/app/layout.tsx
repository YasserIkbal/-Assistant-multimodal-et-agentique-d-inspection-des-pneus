import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PneuDoc · lecture des pneus avec sources",
  description:
    "Aide documentaire pour l'inspection des pneus : questions, lecture de photo, historique d'équipement et brouillons de tickets validés par un humain. Données fictives.",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#1a1c1e" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
