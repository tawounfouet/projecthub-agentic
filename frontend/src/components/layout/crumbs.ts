import { useMatches, type Params } from "react-router";
import type { Crumb } from "@/components/common/PageHeader";
import { useMe } from "@/session/session";

export interface CrumbContext {
  /** Nom d'un espace de l'utilisateur à partir de son identifiant (slug). */
  workspaceName: (slug: string) => string;
}

/** Chaque route peut déclarer `handle: { crumb }` : un élément fixe, ou calculé à partir des
 * paramètres de l'adresse. Le fil d'Ariane les assemble. */
export interface RouteHandle {
  crumb?: Crumb | ((params: Params, ctx: CrumbContext) => Crumb);
}

export function useCrumbs(): Crumb[] {
  const matches = useMatches();
  const me = useMe();
  const ctx: CrumbContext = {
    workspaceName: (slug) => me.data?.workspaces.find((w) => w.slug === slug)?.name ?? slug,
  };
  return matches
    .map((match) => {
      const crumb = (match.handle as RouteHandle | undefined)?.crumb;
      return typeof crumb === "function" ? crumb(match.params, ctx) : crumb;
    })
    .filter((crumb): crumb is Crumb => Boolean(crumb));
}
