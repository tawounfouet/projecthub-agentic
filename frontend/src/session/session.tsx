/**
 * Session de l'utilisateur : `GET /v1/me` est la source de vérité (cookie HttpOnly côté serveur).
 *
 * - `useMe()` renvoie l'utilisateur et ses espaces, ou `null` s'il n'est pas connecté.
 * - `RequireAuth` protège les écrans de l'application ; `GuestOnly` les écrans de connexion.
 */
import { useEffect, type ReactNode } from "react";
import { Navigate, Outlet, useLocation, useNavigate, useSearchParams } from "react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { ApiProblemError, api, onUnauthenticated, unwrap, type Schemas } from "@/lib/api";
import { ErrorState } from "@/components/common/ErrorState";

export type Me = Schemas["MeResponse"];
export const ME_KEY = ["me"] as const;

export function useMe() {
  return useQuery({
    queryKey: ME_KEY,
    queryFn: async (): Promise<Me | null> => {
      try {
        return await unwrap(api.GET("/v1/me"));
      } catch (error) {
        if (error instanceof ApiProblemError && error.status === 401) return null;
        throw error;
      }
    },
    staleTime: 60_000,
    retry: false,
  });
}

/** Une session qui expire en cours de route ramène à l'écran de connexion. */
export function SessionWatcher({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  useEffect(() => onUnauthenticated(() => queryClient.setQueryData(ME_KEY, null)), [queryClient]);
  return <>{children}</>;
}

/** N'accepte qu'un chemin interne (`/...`), jamais une autre origine (`//site`, `https://...`). */
export function safeNext(next: string | null | undefined, fallback = "/"): string {
  if (!next || !next.startsWith("/") || next.startsWith("//") || next.startsWith("/\\")) return fallback;
  return next;
}

export function FullPageSpinner({ label = "Chargement…" }: { label?: string }) {
  return (
    <div role="status" className="flex min-h-screen items-center justify-center gap-2 text-muted-foreground">
      <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
      {label}
    </div>
  );
}

export function RequireAuth() {
  const me = useMe();
  const location = useLocation();
  if (me.isPending) return <FullPageSpinner />;
  if (me.isError) {
    return (
      <div className="mx-auto max-w-lg px-4 py-16">
        <ErrorState error={me.error} onRetry={() => void me.refetch()} />
      </div>
    );
  }
  if (!me.data) {
    const next = location.pathname + location.search;
    return <Navigate to={next === "/" ? "/login" : `/login?next=${encodeURIComponent(next)}`} replace />;
  }
  return <Outlet />;
}

export function GuestOnly() {
  const me = useMe();
  const [params] = useSearchParams();
  if (me.isPending) return <FullPageSpinner />;
  if (me.data) return <Navigate to={safeNext(params.get("next"))} replace />;
  return <Outlet />;
}

/** Utilisateur connecté (à n'utiliser que sous `RequireAuth`). */
export function useCurrentUser(): Me {
  const me = useMe();
  if (!me.data) throw new Error("useCurrentUser() hors d'une route protégée");
  return me.data;
}

/** Déconnexion, puis retour à la connexion (`next` : page où revenir après la reconnexion). */
export function useLogout(next?: string) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  return useMutation({
    mutationFn: () => unwrap(api.POST("/v1/auth/logout")),
    onSettled: () => {
      queryClient.clear();
      queryClient.setQueryData(ME_KEY, null);
      navigate(next ? `/login?next=${encodeURIComponent(next)}` : "/login", { replace: true });
    },
  });
}
