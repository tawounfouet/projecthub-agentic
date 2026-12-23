export type Role = "owner" | "admin" | "member" | "guest";

export const ROLE_LABELS: Record<Role, string> = {
  owner: "Propriétaire",
  admin: "Administrateur",
  member: "Membre",
  guest: "Invité",
};

export function roleLabel(role: string): string {
  return ROLE_LABELS[role as Role] ?? role;
}
