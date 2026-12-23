import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { ChevronRight, FolderKanban, Mail, Plus } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { ErrorState } from "@/components/common/ErrorState";
import { PageHeader } from "@/components/common/PageHeader";
import {
  useAcceptReceivedInvitation,
  useReceivedInvitations,
  type ReceivedInvitation,
} from "@/hooks/workspaces";
import { errorMessage } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { roleLabel } from "@/lib/roles";
import { useCurrentUser } from "@/session/session";
import { CreateWorkspaceForm } from "./workspace/CreateWorkspaceForm";

function ReceivedInvitations() {
  const navigate = useNavigate();
  const received = useReceivedInvitations();
  const accept = useAcceptReceivedInvitation();

  if (received.isError) return <ErrorState error={received.error} onRetry={() => void received.refetch()} />;
  if (!received.data?.length) return null;

  const onAccept = async (invitation: ReceivedInvitation) => {
    try {
      const workspace = await accept.mutateAsync(invitation.id);
      toast.success(`Bienvenue dans « ${workspace.name} ».`);
      navigate(`/w/${workspace.slug}`);
    } catch (error) {
      toast.error(errorMessage(error));
    }
  };

  return (
    <section aria-labelledby="received-title" className="mb-8">
      <h2 id="received-title" className="mb-3 text-lg font-semibold text-foreground">
        Invitations en attente
      </h2>
      <ul className="space-y-2">
        {received.data.map((invitation) => (
          <li key={invitation.id} className="card-flat flex flex-wrap items-center gap-3 p-4">
            <Mail className="h-5 w-5 shrink-0 text-primary" aria-hidden="true" />
            <div className="min-w-0 flex-1">
              <p className="font-medium text-foreground">{invitation.workspace_name}</p>
              <p className="text-sm text-muted-foreground">
                {invitation.invited_by_name} vous invite comme {roleLabel(invitation.role).toLowerCase()} ·
                jusqu'au {formatDate(invitation.expires_at)}
              </p>
            </div>
            <Button
              onClick={() => void onAccept(invitation)}
              disabled={accept.isPending}
              aria-label={`Rejoindre ${invitation.workspace_name}`}
            >
              Rejoindre
            </Button>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** E02 - Choix ou création de l'espace. Sans espace, la création est proposée d'office. */
export default function Workspaces() {
  const me = useCurrentUser();
  const [open, setOpen] = useState(false);
  const firstName = me.display_name.split(" ")[0];
  const hasWorkspaces = me.workspaces.length > 0;

  return (
    <>
      <PageHeader
        title={`Bonjour ${firstName}`}
        documentTitle="Vos espaces"
        description={
          hasWorkspaces
            ? "Choisissez un espace de travail."
            : "Créez votre espace de travail, ou rejoignez celui d'une équipe qui vous a invité."
        }
        actions={
          hasWorkspaces && (
            <Dialog open={open} onOpenChange={setOpen}>
              <DialogTrigger asChild>
                <Button>
                  <Plus aria-hidden="true" />
                  Nouvel espace
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Nouvel espace</DialogTitle>
                  <DialogDescription>
                    Vous en serez le propriétaire, et pourrez y inviter votre équipe.
                  </DialogDescription>
                </DialogHeader>
                <CreateWorkspaceForm onCreated={() => setOpen(false)} />
              </DialogContent>
            </Dialog>
          )
        }
      />
      <ReceivedInvitations />
      {hasWorkspaces ? (
        <section aria-labelledby="workspaces-title">
          <h2 id="workspaces-title" className="mb-3 text-lg font-semibold text-foreground">
            Vos espaces
          </h2>
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {me.workspaces.map((ws) => (
              <li key={ws.id}>
                <Link
                  to={`/w/${ws.slug}`}
                  className="card-elevated flex items-center gap-3 p-4 focus-ring"
                  aria-label={`${ws.name}, ${roleLabel(ws.role)}`}
                >
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground">
                    <FolderKanban className="h-5 w-5" aria-hidden="true" />
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-semibold text-foreground">{ws.name}</span>
                    <span className="badge-primary mt-1">{roleLabel(ws.role)}</span>
                  </span>
                  <ChevronRight className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ) : (
        <section aria-labelledby="create-title" className="card-flat max-w-lg p-6">
          <h2 id="create-title" className="text-lg font-semibold text-foreground">
            Créer un espace
          </h2>
          <p className="mb-4 mt-1 text-sm text-muted-foreground">
            Un espace réunit une équipe, ses projets et ses agents. Vous en serez le propriétaire.
          </p>
          <CreateWorkspaceForm />
        </section>
      )}
    </>
  );
}
