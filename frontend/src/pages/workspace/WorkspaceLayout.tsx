import { Link, Outlet, useParams } from "react-router";
import { SearchX } from "lucide-react";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { useWorkspace } from "@/hooks/workspaces";
import { ApiProblemError } from "@/lib/api";

/** Pages d'un espace (`/w/:ws/...`) : l'espace et le rôle de l'utilisateur sont chargés une fois.
 * Un espace inconnu et un espace dont on n'est pas membre donnent la même page (404 de l'API). */
export default function WorkspaceLayout() {
  const { ws = "" } = useParams();
  const workspace = useWorkspace(ws);

  if (workspace.isPending) {
    return (
      <div role="status" aria-label="Chargement de l'espace" className="space-y-3">
        <div className="skeleton h-8 w-64" />
        <div className="skeleton h-5 w-96 max-w-full" />
        <div className="skeleton mt-6 h-40 w-full" />
      </div>
    );
  }
  if (workspace.isError) {
    if (workspace.error instanceof ApiProblemError && workspace.error.status === 404) {
      return (
        <EmptyState
          icon={<SearchX className="h-6 w-6" aria-hidden="true" />}
          title="Espace introuvable"
          description="Cet espace n'existe pas, ou vous n'en êtes pas membre."
          action={
            <Button asChild>
              <Link to="/">Vos espaces</Link>
            </Button>
          }
        />
      );
    }
    return <ErrorState error={workspace.error} onRetry={() => void workspace.refetch()} />;
  }
  return <Outlet context={workspace.data} />;
}
