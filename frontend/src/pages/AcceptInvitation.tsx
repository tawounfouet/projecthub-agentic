import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { useQueryClient } from "@tanstack/react-query";
import { Loader2, MailX } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/common/EmptyState";
import { RequestId } from "@/components/common/ErrorState";
import { PageHeader } from "@/components/common/PageHeader";
import { keys } from "@/hooks/workspaces";
import { ApiProblemError, api, errorMessage, unwrap } from "@/lib/api";
import { ME_KEY, useCurrentUser, useLogout } from "@/session/session";

/**
 * Lien d'invitation reçu par e-mail (`/invitations/accept?token=...`). La page est protégée : un
 * visiteur passe d'abord par la connexion, puis revient ici. Le jeton n'est envoyé qu'une fois.
 */
export default function AcceptInvitation() {
  const [params] = useSearchParams();
  const token = params.get("token");
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const me = useCurrentUser();
  const logout = useLogout(`/invitations/accept?token=${encodeURIComponent(token ?? "")}`);
  const [error, setError] = useState<unknown>(null);
  const started = useRef(false);

  useEffect(() => {
    if (!token || started.current) return;
    started.current = true;
    unwrap(api.POST("/v1/invitations/{token}/accept", { params: { path: { token } } }))
      .then(async (workspace) => {
        await queryClient.invalidateQueries({ queryKey: ME_KEY });
        void queryClient.invalidateQueries({ queryKey: keys.received });
        toast.success(`Bienvenue dans « ${workspace.name} ».`);
        navigate(`/w/${workspace.slug}`, { replace: true });
      })
      .catch(setError);
  }, [token, navigate, queryClient]);

  if (!token || error) {
    const otherAddress = error instanceof ApiProblemError && error.status === 403;
    return (
      <>
        <PageHeader title="Invitation" />
        <EmptyState
          icon={<MailX className="h-6 w-6" aria-hidden="true" />}
          title={
            otherAddress
              ? "Cette invitation est pour une autre adresse"
              : "Impossible d'accepter cette invitation"
          }
          description={
            <>
              <p>
                {!token
                  ? "Ce lien est incomplet : ouvrez celui de l'e-mail d'invitation."
                  : otherAddress
                    ? `Vous êtes connecté avec ${me.email}. Déconnectez-vous, puis ouvrez à nouveau le lien avec le compte de l'adresse invitée.`
                    : errorMessage(error)}
              </p>
              {error instanceof ApiProblemError && error.requestId && (
                <p className="mt-2">
                  <RequestId id={error.requestId} />
                </p>
              )}
            </>
          }
          action={
            otherAddress ? (
              <Button onClick={() => logout.mutate()}>Se déconnecter</Button>
            ) : (
              <Button asChild>
                <Link to="/">Vos espaces</Link>
              </Button>
            )
          }
        />
      </>
    );
  }
  return (
    <p role="status" className="flex items-center gap-2 text-muted-foreground">
      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
      Acceptation de l'invitation…
    </p>
  );
}
