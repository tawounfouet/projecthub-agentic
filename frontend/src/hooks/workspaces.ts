/**
 * Requêtes et commandes des espaces, membres et invitations (interfaces, section 3.2).
 * Chaque modification d'un espace ou d'un membre envoie `If-Match` avec la version lue.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap, type Schemas } from "@/lib/api";
import { ME_KEY } from "@/session/session";

export type Workspace = Schemas["WorkspaceOut"];
export type Member = Schemas["MemberOut"];
export type Invitation = Schemas["InvitationOut"];
export type ReceivedInvitation = Schemas["ReceivedInvitationOut"];
export type Role = Workspace["role"];

const ifMatch = (version: number) => ({ "If-Match": `"${version}"` });

export const keys = {
  workspace: (ws: string) => ["workspace", ws] as const,
  members: (ws: string) => ["workspace", ws, "members"] as const,
  invitations: (ws: string) => ["workspace", ws, "invitations"] as const,
  received: ["me", "invitations"] as const,
};

export function useWorkspace(ws: string) {
  return useQuery({
    queryKey: keys.workspace(ws),
    queryFn: () => unwrap(api.GET("/v1/workspaces/{ws}", { params: { path: { ws } } })),
  });
}

/** Membres de l'espace (au plus 200 en N0 : un seul appel suffit). */
export function useMembers(ws: string, enabled = true) {
  return useQuery({
    queryKey: keys.members(ws),
    queryFn: async () =>
      (
        await unwrap(
          api.GET("/v1/workspaces/{ws}/members", { params: { path: { ws }, query: { limit: 200 } } }),
        )
      ).data,
    enabled,
    staleTime: 0,
  });
}

export function useInvitations(ws: string, enabled = true) {
  return useQuery({
    queryKey: keys.invitations(ws),
    queryFn: async () =>
      (
        await unwrap(
          api.GET("/v1/workspaces/{ws}/invitations", { params: { path: { ws }, query: { limit: 200 } } }),
        )
      ).data,
    enabled,
    staleTime: 0,
  });
}

export function useReceivedInvitations() {
  return useQuery({
    queryKey: keys.received,
    queryFn: () => unwrap(api.GET("/v1/me/invitations")),
    staleTime: 0,
  });
}

/** Après un changement d'appartenance, `/v1/me` (liste des espaces) n'est plus à jour. */
function useRefreshMe() {
  const queryClient = useQueryClient();
  return () => queryClient.invalidateQueries({ queryKey: ME_KEY });
}

export function useCreateWorkspace() {
  const refreshMe = useRefreshMe();
  return useMutation({
    mutationFn: (body: { name: string; slug?: string }) => unwrap(api.POST("/v1/workspaces", { body })),
    onSuccess: () => refreshMe(),
  });
}

export function useAcceptReceivedInvitation() {
  const queryClient = useQueryClient();
  const refreshMe = useRefreshMe();
  return useMutation({
    mutationFn: (invitationId: string) =>
      unwrap(
        api.POST("/v1/me/invitations/{invitation_id}/accept", {
          params: { path: { invitation_id: invitationId } },
        }),
      ),
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: keys.received });
      void refreshMe();
    },
  });
}

export function useRenameWorkspace(ws: string) {
  const queryClient = useQueryClient();
  const refreshMe = useRefreshMe();
  return useMutation({
    mutationFn: ({ name, version }: { name: string; version: number }) =>
      unwrap(
        api.PATCH("/v1/workspaces/{ws}", {
          params: { path: { ws }, header: ifMatch(version) },
          body: { name },
        }),
      ),
    onSuccess: (workspace) => {
      queryClient.setQueryData(keys.workspace(ws), workspace);
      void refreshMe();
    },
    onError: () => queryClient.invalidateQueries({ queryKey: keys.workspace(ws) }),
  });
}

export function useChangeRole(ws: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, role, version }: { userId: string; role: Role; version: number }) =>
      unwrap(
        api.PATCH("/v1/workspaces/{ws}/members/{user_id}", {
          params: { path: { ws, user_id: userId }, header: ifMatch(version) },
          body: { role },
        }),
      ),
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: keys.members(ws) });
      void queryClient.invalidateQueries({ queryKey: keys.workspace(ws) });
    },
  });
}

export function useRemoveMember(ws: string) {
  const queryClient = useQueryClient();
  const refreshMe = useRefreshMe();
  return useMutation({
    mutationFn: (userId: string) =>
      unwrap(
        api.DELETE("/v1/workspaces/{ws}/members/{user_id}", { params: { path: { ws, user_id: userId } } }),
      ),
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: keys.members(ws) });
      void refreshMe();
    },
  });
}

export function useInvite(ws: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: { email: string; role: Role }) =>
      unwrap(api.POST("/v1/workspaces/{ws}/invitations", { params: { path: { ws } }, body })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: keys.invitations(ws) }),
  });
}

export function useRevokeInvitation(ws: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (invitationId: string) =>
      unwrap(
        api.DELETE("/v1/workspaces/{ws}/invitations/{invitation_id}", {
          params: { path: { ws, invitation_id: invitationId } },
        }),
      ),
    onSettled: () => queryClient.invalidateQueries({ queryKey: keys.invitations(ws) }),
  });
}
