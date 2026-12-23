import { useOutletContext } from "react-router";
import type { Workspace } from "@/hooks/workspaces";

/** Espace courant, chargé par `WorkspaceLayout` (à utiliser sous `/w/:ws`). */
export function useCurrentWorkspace(): Workspace {
  return useOutletContext<Workspace>();
}
