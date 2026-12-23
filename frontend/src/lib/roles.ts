/**
 * Rôles d'un espace et droits qui en découlent (interfaces, section 3.2). L'API reste juge : ces
 * règles servent à désactiver d'avance une action impossible, avec la raison (écrans, principe 8).
 */
export type Role = "owner" | "admin" | "member" | "guest";

export const ROLES: Role[] = ["owner", "admin", "member", "guest"];
export const INVITABLE_ROLES: Role[] = ["admin", "member", "guest"];

export const ROLE_LABELS: Record<Role, string> = {
  owner: "Propriétaire",
  admin: "Administrateur",
  member: "Membre",
  guest: "Invité",
};

export const ROLE_HINTS: Record<Role, string> = {
  owner: "Tous les droits, dont la propriété de l'espace",
  admin: "Gère les membres, les invitations et les paramètres",
  member: "Travaille dans l'espace et voit ses membres",
  guest: "Voit l'espace, sans la liste des membres",
};

const RANK: Record<Role, number> = { guest: 0, member: 1, admin: 2, owner: 3 };

export function roleLabel(role: string): string {
  return ROLE_LABELS[role as Role] ?? role;
}

export function atLeast(role: Role, minimum: Role): boolean {
  return RANK[role] >= RANK[minimum];
}

export const LAST_OWNER_REASON =
  "Dernier propriétaire de l'espace : nommez d'abord un autre membre propriétaire.";

interface MemberRef {
  user_id: string;
  role: Role;
}

export interface MemberActions {
  /** Rôles proposés dans la liste (vide si le rôle ne peut pas être changé). */
  roleOptions: Role[];
  /** Raison affichée quand le changement de rôle est impossible. */
  roleDisabledReason?: string;
  canRemove: boolean;
  removeDisabledReason?: string;
  /** Ligne de l'utilisateur lui-même : l'action est « Quitter l'espace ». */
  isSelf: boolean;
}

export function memberActions(
  actor: { userId: string; role: Role },
  target: MemberRef,
  members: MemberRef[],
): MemberActions {
  const isSelf = actor.userId === target.user_id;
  const lastOwner = target.role === "owner" && members.filter((m) => m.role === "owner").length <= 1;
  const isAdmin = atLeast(actor.role, "admin");
  const isOwner = actor.role === "owner";

  let roleOptions: Role[] = [];
  let roleDisabledReason: string | undefined;
  if (!isAdmin) roleDisabledReason = "Réservé aux administrateurs de l'espace.";
  else if (target.role === "owner" && !isOwner)
    roleDisabledReason = "Seul un propriétaire peut changer ce rôle.";
  else if (lastOwner) roleDisabledReason = LAST_OWNER_REASON;
  else roleOptions = isOwner ? ROLES : INVITABLE_ROLES;

  let canRemove = true;
  let removeDisabledReason: string | undefined;
  if (lastOwner) {
    canRemove = false;
    removeDisabledReason = LAST_OWNER_REASON;
  } else if (!isSelf && !isAdmin) {
    canRemove = false;
    removeDisabledReason = "Réservé aux administrateurs de l'espace.";
  } else if (!isSelf && target.role === "owner" && !isOwner) {
    canRemove = false;
    removeDisabledReason = "Seul un propriétaire peut retirer un propriétaire.";
  }
  return { roleOptions, roleDisabledReason, canRemove, removeDisabledReason, isSelf };
}
