import { Bot, Home, ListChecks, Settings, Target, type LucideIcon } from "lucide-react";

export interface NavItem {
  label: string;
  to: string;
  icon: LucideIcon;
  /** Pas encore disponible : l'entrée reste visible, désactivée, avec la raison en info-bulle
   * (écrans, principe 8 : une action indisponible est désactivée, pas masquée). */
  comingWith?: string;
}

// Barre latérale (écrans, section 2) : Accueil, Mes tâches, Besoins, Exécutants, Paramètres.
export const MAIN_NAV: NavItem[] = [
  { label: "Accueil", to: "/", icon: Home },
  { label: "Mes tâches", to: "/my-tasks", icon: ListChecks, comingWith: "Arrive au niveau N3" },
  { label: "Besoins", to: "/needs", icon: Target, comingWith: "Arrive au niveau N2" },
  { label: "Exécutants", to: "/executors", icon: Bot, comingWith: "Arrive au niveau N3" },
];

export const SECONDARY_NAV: NavItem[] = [
  { label: "Paramètres de l'espace", to: "/settings", icon: Settings, comingWith: "Arrive avec l'écran E03" },
];
