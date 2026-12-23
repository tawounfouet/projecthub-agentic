import { Link } from "react-router";
import { Layers, Settings } from "lucide-react";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/common/EmptyState";
import { PageHeader } from "@/components/common/PageHeader";
import { roleLabel } from "@/lib/roles";
import { useCurrentWorkspace } from "./current";

/** Accueil d'un espace. Les portefeuilles et projets (E04) arrivent au niveau N1. */
export default function WorkspaceHome() {
  const workspace = useCurrentWorkspace();
  return (
    <>
      <PageHeader
        title={workspace.name}
        description={
          <>
            Votre rôle : <span className="badge-primary">{roleLabel(workspace.role)}</span>
          </>
        }
        actions={
          <Button variant="outline" asChild>
            <Link to={`/w/${workspace.slug}/settings`}>
              <Settings aria-hidden="true" />
              Paramètres
            </Link>
          </Button>
        }
      />
      <EmptyState
        icon={<Layers className="h-6 w-6" aria-hidden="true" />}
        title="Les portefeuilles et les projets arrivent au niveau N1"
        description="En attendant, invitez votre équipe et répartissez les rôles depuis les paramètres de l'espace."
      />
    </>
  );
}
