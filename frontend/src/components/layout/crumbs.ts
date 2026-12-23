import { useMatches } from "react-router";
import type { Crumb } from "@/components/common/PageHeader";

/** Chaque route peut déclarer `handle: { crumb: { label, to } }` : le fil d'Ariane les assemble. */
export interface RouteHandle {
  crumb?: Crumb;
}

export function useCrumbs(): Crumb[] {
  return useMatches()
    .map((match) => (match.handle as RouteHandle | undefined)?.crumb)
    .filter((crumb): crumb is Crumb => Boolean(crumb));
}
