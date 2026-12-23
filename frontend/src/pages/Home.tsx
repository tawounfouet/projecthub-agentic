import { FolderKanban } from "lucide-react";
import { EmptyState } from "@/components/common/EmptyState";
import { PageHeader } from "@/components/common/PageHeader";
import { roleLabel } from "@/lib/roles";
import { useCurrentUser } from "@/session/session";

/** Accueil provisoire de N0 : vos espaces. Le choix et la création d'un espace (E02) arrivent avec #11. */
export default function Home() {
  const me = useCurrentUser();
  const firstName = me.display_name.split(" ")[0];
  return (
    <>
      <PageHeader
        title={`Bonjour ${firstName}`}
        documentTitle="Accueil"
        description="Vos espaces de travail."
      />
      {me.workspaces.length === 0 ? (
        <EmptyState
          icon={<FolderKanban className="h-6 w-6" aria-hidden="true" />}
          title="Aucun espace pour l'instant"
          description="Un espace réunit une équipe, ses projets et ses agents. Créer un espace, ou rejoindre celui d'une équipe par invitation, arrive très bientôt (écran E02)."
        />
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {me.workspaces.map((ws) => (
            <li key={ws.id} className="card-flat p-4">
              <p className="font-semibold text-foreground">{ws.name}</p>
              <p className="mt-0.5 font-mono text-xs text-muted-foreground">{ws.slug}</p>
              <span className="badge-primary mt-3">{roleLabel(ws.role)}</span>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
