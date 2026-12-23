import { useMatches } from "react-router";
import { Bot, Home, ListChecks, Settings, Target, type LucideIcon } from "lucide-react";

export interface NavItem {
  label: string;
  to: string;
  icon: LucideIcon;
  /** Indisponible : l'entrée reste visible, désactivée, avec la raison en info-bulle (écrans,
   * principe 8 : une action indisponible est désactivée, pas masquée). */
  disabledReason?: string;
}

/** Identifiant de l'espace courant, lu dans l'adresse (`/w/:ws/...`). */
export function useCurrentWorkspaceSlug(): string | undefined {
  return useMatches().find((match) => match.params.ws)?.params.ws;
}

// Barre latérale (écrans, section 2) : Accueil, Mes tâches, Besoins, Exécutants, Paramètres.
export function mainNav(ws?: string): NavItem[] {
  const base = ws ? `/w/${ws}` : "";
  return [
    { label: "Accueil", to: base || "/", icon: Home },
    { label: "Mes tâches", to: `${base}/my-tasks`, icon: ListChecks, disabledReason: "Arrive au niveau N3" },
    { label: "Besoins", to: `${base}/needs`, icon: Target, disabledReason: "Arrive au niveau N2" },
    { label: "Exécutants", to: `${base}/executors`, icon: Bot, disabledReason: "Arrive au niveau N3" },
  ];
}

export function secondaryNav(ws?: string): NavItem[] {
  return [
    ws
      ? { label: "Paramètres de l'espace", to: `/w/${ws}/settings`, icon: Settings }
      : {
          label: "Paramètres de l'espace",
          to: "/settings",
          icon: Settings,
          disabledReason: "Choisissez d'abord un espace",
        },
  ];
}
