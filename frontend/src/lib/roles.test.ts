import { describe, expect, it } from "vitest";
import { LAST_OWNER_REASON, memberActions } from "./roles";

const owner = { user_id: "o", role: "owner" as const };
const admin = { user_id: "a", role: "admin" as const };
const member = { user_id: "m", role: "member" as const };
const team = [owner, admin, member];

describe("memberActions", () => {
  it("désactive, avec la raison, toute action sur le dernier propriétaire", () => {
    const actions = memberActions({ userId: "o", role: "owner" }, owner, team);
    expect(actions.roleOptions).toEqual([]);
    expect(actions.roleDisabledReason).toBe(LAST_OWNER_REASON);
    expect(actions.canRemove).toBe(false);
    expect(actions.removeDisabledReason).toBe(LAST_OWNER_REASON);
  });

  it("laisse un propriétaire partir quand il en reste un autre", () => {
    const owners = [owner, { user_id: "o2", role: "owner" as const }];
    const actions = memberActions({ userId: "o", role: "owner" }, owner, owners);
    expect(actions.canRemove).toBe(true);
    expect(actions.roleOptions).toContain("admin");
  });

  it("un admin gère les membres mais ne touche pas à la propriété", () => {
    const onMember = memberActions({ userId: "a", role: "admin" }, member, team);
    expect(onMember.roleOptions).toEqual(["admin", "member", "guest"]);
    expect(onMember.canRemove).toBe(true);

    const onOwner = memberActions({ userId: "a", role: "admin" }, owner, [
      ...team,
      { user_id: "o2", role: "owner" },
    ]);
    expect(onOwner.roleOptions).toEqual([]);
    expect(onOwner.canRemove).toBe(false);
  });

  it("un membre ne gère personne, mais peut quitter l'espace", () => {
    const onAdmin = memberActions({ userId: "m", role: "member" }, admin, team);
    expect(onAdmin.roleDisabledReason).toMatch(/administrateurs/);
    expect(onAdmin.canRemove).toBe(false);

    const self = memberActions({ userId: "m", role: "member" }, member, team);
    expect(self.isSelf).toBe(true);
    expect(self.canRemove).toBe(true);
  });

  it("seul un propriétaire peut nommer un propriétaire", () => {
    expect(memberActions({ userId: "o", role: "owner" }, member, team).roleOptions).toContain("owner");
    expect(memberActions({ userId: "a", role: "admin" }, member, team).roleOptions).not.toContain("owner");
  });
});
