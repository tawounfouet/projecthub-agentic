import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Loader2, LogOut, MailPlus, UserMinus, XCircle } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ConfirmDialog } from "@/components/common/ConfirmDialog";
import { ErrorState } from "@/components/common/ErrorState";
import { Field, FormError } from "@/components/common/Form";
import { applyApiError } from "@/components/common/forms";
import { PageHeader } from "@/components/common/PageHeader";
import { WithReason } from "@/components/common/WithReason";
import {
  useChangeRole,
  useInvitations,
  useInvite,
  useMembers,
  useRemoveMember,
  useRenameWorkspace,
  useRevokeInvitation,
  type Member,
  type Workspace,
} from "@/hooks/workspaces";
import { formatDate } from "@/lib/format";
import {
  INVITABLE_ROLES,
  LAST_OWNER_REASON,
  ROLE_HINTS,
  atLeast,
  memberActions,
  roleLabel,
  type Role,
} from "@/lib/roles";
import { useCurrentUser } from "@/session/session";
import { toastApiError } from "./apiErrors";
import { useCurrentWorkspace } from "./current";

const TABS = ["general", "members", "invitations"] as const;
type Tab = (typeof TABS)[number];

// ---------- Général ----------

const nameSchema = z.object({
  name: z.string().trim().min(1, "Indiquez le nom de l'espace.").max(80, "Au plus 80 caractères."),
});

function GeneralTab({ workspace }: { workspace: Workspace }) {
  const rename = useRenameWorkspace(workspace.slug);
  const canEdit = atLeast(workspace.role, "admin");
  const [formError, setFormError] = useState<unknown>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting, isDirty },
    reset,
  } = useForm<{ name: string }>({ resolver: zodResolver(nameSchema), values: { name: workspace.name } });

  const onSubmit = handleSubmit(async ({ name }) => {
    setFormError(null);
    try {
      const updated = await rename.mutateAsync({ name, version: workspace.version });
      reset({ name: updated.name });
      toast.success("Nom de l'espace enregistré.");
    } catch (error) {
      setFormError(applyApiError(error, setError, ["name"]));
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate className="max-w-lg space-y-4">
      <FormError error={formError} />
      <Field
        id="name"
        label="Nom de l'espace"
        disabled={!canEdit}
        error={errors.name?.message}
        {...register("name")}
      />
      <div>
        <Label htmlFor="slug">Identifiant</Label>
        <p id="slug" className="mt-1.5 font-mono text-sm text-muted-foreground">
          /w/{workspace.slug}
        </p>
        <p className="mt-1 text-xs text-muted-foreground">
          Fixé à la création : les liens déjà partagés restent valables.
        </p>
      </div>
      <WithReason reason={canEdit ? undefined : "Réservé aux administrateurs de l'espace."}>
        <Button type="submit" disabled={!canEdit || !isDirty || isSubmitting}>
          {isSubmitting && <Loader2 className="animate-spin" aria-hidden="true" />}
          Enregistrer
        </Button>
      </WithReason>
    </form>
  );
}

/** Quitter l'espace : possible pour tous les rôles (y compris un invité, qui ne voit pas la liste
 * des membres), sauf pour le dernier propriétaire. */
function LeaveSection({ workspace }: { workspace: Workspace }) {
  const me = useCurrentUser();
  const navigate = useNavigate();
  const remove = useRemoveMember(workspace.slug);
  const [confirming, setConfirming] = useState(false);
  const isOwner = workspace.role === "owner";
  const members = useMembers(workspace.slug, isOwner);
  const lastOwner = isOwner && members.data?.filter((m) => m.role === "owner").length === 1;

  const onLeave = async () => {
    try {
      await remove.mutateAsync(me.id);
      toast.success(`Vous avez quitté « ${workspace.name} ».`);
      navigate("/", { replace: true });
    } catch (error) {
      toastApiError(error);
    }
  };

  return (
    <section aria-labelledby="leave-title" className="mt-10 max-w-lg border-t border-border pt-6">
      <h2 id="leave-title" className="font-semibold text-foreground">
        Quitter l'espace
      </h2>
      <p className="mb-3 mt-1 text-sm text-muted-foreground">
        Vous n'aurez plus accès à cet espace. Pour y revenir, il faudra une nouvelle invitation.
      </p>
      <WithReason reason={lastOwner ? LAST_OWNER_REASON : undefined}>
        <Button
          variant="outline"
          disabled={lastOwner || remove.isPending}
          onClick={() => setConfirming(true)}
        >
          <LogOut aria-hidden="true" />
          Quitter l'espace
        </Button>
      </WithReason>
      <ConfirmDialog
        open={confirming}
        onOpenChange={setConfirming}
        title={`Quitter « ${workspace.name} » ?`}
        description="Vous n'aurez plus accès à cet espace. Pour y revenir, il faudra une nouvelle invitation."
        confirmLabel="Quitter l'espace"
        onConfirm={() => void onLeave()}
      />
    </section>
  );
}

// ---------- Membres ----------

function MemberRow({
  workspace,
  member,
  members,
}: {
  workspace: Workspace;
  member: Member;
  members: Member[];
}) {
  const me = useCurrentUser();
  const navigate = useNavigate();
  const changeRole = useChangeRole(workspace.slug);
  const remove = useRemoveMember(workspace.slug);
  const [confirming, setConfirming] = useState(false);
  const actions = memberActions({ userId: me.id, role: workspace.role }, member, members);

  const onRoleChange = async (role: string) => {
    try {
      await changeRole.mutateAsync({ userId: member.user_id, role: role as Role, version: member.version });
      toast.success(`${member.display_name} est maintenant ${roleLabel(role).toLowerCase()}.`);
    } catch (error) {
      toastApiError(error);
    }
  };

  const onRemove = async () => {
    try {
      await remove.mutateAsync(member.user_id);
      if (actions.isSelf) {
        toast.success(`Vous avez quitté « ${workspace.name} ».`);
        navigate("/", { replace: true });
      } else {
        toast.success(`${member.display_name} a été retiré de l'espace.`);
      }
    } catch (error) {
      toastApiError(error);
    }
  };

  const removeLabel = actions.isSelf ? "Quitter l'espace" : "Retirer";
  return (
    <tr className="border-t border-border">
      <td className="px-4 py-3">
        <p className="font-medium text-foreground">
          {member.display_name}
          {actions.isSelf && <span className="ml-2 text-xs font-normal text-muted-foreground">(vous)</span>}
        </p>
        <p className="text-sm text-muted-foreground sm:hidden">{member.email}</p>
      </td>
      <td className="hidden px-4 py-3 text-sm text-muted-foreground sm:table-cell">{member.email}</td>
      <td className="px-4 py-3">
        {actions.roleOptions.length > 0 ? (
          <Select
            value={member.role}
            onValueChange={(role) => void onRoleChange(role)}
            disabled={changeRole.isPending}
          >
            <SelectTrigger className="h-9 w-44" aria-label={`Rôle de ${member.display_name}`}>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {actions.roleOptions.map((role) => (
                <SelectItem key={role} value={role}>
                  {roleLabel(role)}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        ) : (
          <WithReason reason={actions.roleDisabledReason}>
            <span className="inline-flex h-9 w-44 items-center rounded-md border border-input bg-muted/50 px-3 text-sm text-muted-foreground">
              {roleLabel(member.role)}
            </span>
          </WithReason>
        )}
      </td>
      <td className="px-4 py-3 text-right">
        <WithReason reason={actions.removeDisabledReason}>
          <Button
            variant="ghost"
            size="sm"
            disabled={!actions.canRemove || remove.isPending}
            onClick={() => setConfirming(true)}
            aria-label={actions.isSelf ? removeLabel : `Retirer ${member.display_name}`}
          >
            {actions.isSelf ? <LogOut aria-hidden="true" /> : <UserMinus aria-hidden="true" />}
            {removeLabel}
          </Button>
        </WithReason>
        <ConfirmDialog
          open={confirming}
          onOpenChange={setConfirming}
          title={actions.isSelf ? `Quitter « ${workspace.name} » ?` : `Retirer ${member.display_name} ?`}
          description={
            actions.isSelf
              ? "Vous n'aurez plus accès à cet espace. Pour y revenir, il faudra une nouvelle invitation."
              : `${member.display_name} n'aura plus accès à l'espace. Vous pourrez l'inviter à nouveau.`
          }
          confirmLabel={removeLabel}
          onConfirm={() => void onRemove()}
        />
      </td>
    </tr>
  );
}

function MembersTab({ workspace }: { workspace: Workspace }) {
  const members = useMembers(workspace.slug);
  if (members.isPending)
    return <div role="status" aria-label="Chargement des membres" className="skeleton h-40 w-full" />;
  if (members.isError) return <ErrorState error={members.error} onRetry={() => void members.refetch()} />;
  const owners = members.data.filter((m) => m.role === "owner").length;
  return (
    <section aria-labelledby="members-title">
      <h2 id="members-title" className="mb-3 text-lg font-semibold text-foreground">
        Membres ({members.data.length})
      </h2>
      <div className="card-flat overflow-x-auto">
        <table className="w-full text-left">
          <thead className="text-xs uppercase tracking-wide text-muted-foreground">
            <tr>
              <th scope="col" className="px-4 py-2 font-medium">
                Nom
              </th>
              <th scope="col" className="hidden px-4 py-2 font-medium sm:table-cell">
                E-mail
              </th>
              <th scope="col" className="px-4 py-2 font-medium">
                Rôle
              </th>
              <th scope="col" className="px-4 py-2">
                <span className="sr-only">Actions</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {members.data.map((member) => (
              <MemberRow key={member.user_id} workspace={workspace} member={member} members={members.data} />
            ))}
          </tbody>
        </table>
      </div>
      {owners === 1 && (
        <p className="mt-3 text-sm text-muted-foreground">
          Un espace garde toujours au moins un propriétaire : pour changer le rôle du propriétaire actuel ou
          le retirer, nommez d'abord un autre membre propriétaire.
        </p>
      )}
    </section>
  );
}

// ---------- Invitations ----------

const inviteSchema = z.object({
  email: z.string().trim().min(1, "Indiquez une adresse e-mail.").email("Adresse e-mail invalide."),
  role: z.enum(["admin", "member", "guest"]),
});
type InviteValues = z.infer<typeof inviteSchema>;

function InviteForm({ workspace }: { workspace: Workspace }) {
  const invite = useInvite(workspace.slug);
  const [formError, setFormError] = useState<unknown>(null);
  const {
    register,
    handleSubmit,
    setError,
    setValue,
    watch,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<InviteValues>({
    resolver: zodResolver(inviteSchema),
    defaultValues: { email: "", role: "member" },
  });
  const role = watch("role");

  const onSubmit = handleSubmit(async (values) => {
    setFormError(null);
    try {
      await invite.mutateAsync(values);
      toast.success(`Invitation envoyée à ${values.email}.`);
      reset({ email: "", role: values.role });
    } catch (error) {
      setFormError(applyApiError(error, setError, ["email", "role"]));
    }
  });

  return (
    <form onSubmit={onSubmit} noValidate className="card-flat space-y-4 p-4">
      <h3 className="font-semibold text-foreground">Inviter quelqu'un</h3>
      <FormError error={formError} />
      <div className="grid gap-4 sm:grid-cols-[1fr_14rem]">
        <Field
          id="invite-email"
          label="Adresse e-mail"
          type="email"
          error={errors.email?.message}
          {...register("email")}
        />
        <div>
          <Label htmlFor="invite-role">Rôle</Label>
          <Select value={role} onValueChange={(value) => setValue("role", value as InviteValues["role"])}>
            <SelectTrigger id="invite-role" className="mt-1.5" aria-describedby="invite-role-hint">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {INVITABLE_ROLES.map((r) => (
                <SelectItem key={r} value={r}>
                  {roleLabel(r)}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <p id="invite-role-hint" className="mt-1 text-xs text-muted-foreground">
            {ROLE_HINTS[role]}
          </p>
          {errors.role && <p className="mt-1 text-sm text-destructive-strong">{errors.role.message}</p>}
        </div>
      </div>
      <Button type="submit" disabled={isSubmitting}>
        {isSubmitting ? (
          <Loader2 className="animate-spin" aria-hidden="true" />
        ) : (
          <MailPlus aria-hidden="true" />
        )}
        Envoyer l'invitation
      </Button>
      <p className="text-xs text-muted-foreground">
        Le lien est valable 7 jours, pour cette adresse seulement. Pour faire de quelqu'un un propriétaire,
        invitez-le, puis changez son rôle une fois membre.
      </p>
    </form>
  );
}

function InvitationsTab({ workspace }: { workspace: Workspace }) {
  const invitations = useInvitations(workspace.slug);
  const revoke = useRevokeInvitation(workspace.slug);
  const [revoking, setRevoking] = useState<string | null>(null);
  const target = invitations.data?.find((i) => i.id === revoking);

  const onRevoke = async (id: string, email: string) => {
    try {
      await revoke.mutateAsync(id);
      toast.success(`Invitation de ${email} révoquée : le lien ne fonctionne plus.`);
    } catch (error) {
      toastApiError(error);
    }
  };

  return (
    <div className="space-y-6">
      <InviteForm workspace={workspace} />
      <section aria-labelledby="pending-title">
        <h2 id="pending-title" className="mb-3 text-lg font-semibold text-foreground">
          Invitations en attente
        </h2>
        {invitations.isPending ? (
          <div role="status" aria-label="Chargement des invitations" className="skeleton h-24 w-full" />
        ) : invitations.isError ? (
          <ErrorState error={invitations.error} onRetry={() => void invitations.refetch()} />
        ) : invitations.data.length === 0 ? (
          <p className="text-sm text-muted-foreground">Aucune invitation en attente.</p>
        ) : (
          <ul className="card-flat divide-y divide-border">
            {invitations.data.map((invitation) => (
              <li key={invitation.id} className="flex flex-wrap items-center gap-3 px-4 py-3">
                <div className="min-w-0 flex-1">
                  <p className="font-medium text-foreground">{invitation.email}</p>
                  <p className="text-sm text-muted-foreground">
                    {roleLabel(invitation.role)} · valable jusqu'au {formatDate(invitation.expires_at)}
                  </p>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setRevoking(invitation.id)}
                  aria-label={`Révoquer l'invitation de ${invitation.email}`}
                >
                  <XCircle aria-hidden="true" />
                  Révoquer
                </Button>
              </li>
            ))}
          </ul>
        )}
      </section>
      <ConfirmDialog
        open={Boolean(target)}
        onOpenChange={(open) => !open && setRevoking(null)}
        title="Révoquer l'invitation ?"
        description={`Le lien envoyé à ${target?.email ?? ""} ne fonctionnera plus. Vous pourrez inviter cette adresse à nouveau.`}
        confirmLabel="Révoquer"
        onConfirm={() => target && void onRevoke(target.id, target.email)}
      />
    </div>
  );
}

// ---------- Écran ----------

function TabTrigger({ value, label, reason }: { value: Tab; label: string; reason?: string }) {
  const trigger = (
    <TabsTrigger value={value} disabled={Boolean(reason)}>
      {label}
    </TabsTrigger>
  );
  return reason ? <WithReason reason={reason}>{trigger}</WithReason> : trigger;
}

/** E03 - Paramètres de l'espace : général, membres et invitations. */
export default function WorkspaceSettings() {
  const workspace = useCurrentWorkspace();
  const [params, setParams] = useSearchParams();
  const canSeeMembers = atLeast(workspace.role, "member");
  const isAdmin = atLeast(workspace.role, "admin");
  const requested = params.get("tab") as Tab | null;
  const allowed: Record<Tab, boolean> = { general: true, members: canSeeMembers, invitations: isAdmin };
  const tab: Tab = requested && TABS.includes(requested) && allowed[requested] ? requested : "general";

  return (
    <>
      <PageHeader
        title="Paramètres de l'espace"
        documentTitle={`Paramètres - ${workspace.name}`}
        description={workspace.name}
      />
      <Tabs value={tab} onValueChange={(value) => setParams({ tab: value }, { replace: true })}>
        <TabsList>
          <TabTrigger value="general" label="Général" />
          <TabTrigger
            value="members"
            label="Membres"
            reason={canSeeMembers ? undefined : "Réservé aux membres de l'espace."}
          />
          <TabTrigger
            value="invitations"
            label="Invitations"
            reason={isAdmin ? undefined : "Réservé aux administrateurs de l'espace."}
          />
        </TabsList>
        <TabsContent value="general" className="mt-6">
          <GeneralTab workspace={workspace} />
          <LeaveSection workspace={workspace} />
        </TabsContent>
        {canSeeMembers && (
          <TabsContent value="members" className="mt-6">
            <MembersTab workspace={workspace} />
          </TabsContent>
        )}
        {isAdmin && (
          <TabsContent value="invitations" className="mt-6">
            <InvitationsTab workspace={workspace} />
          </TabsContent>
        )}
      </Tabs>
    </>
  );
}
