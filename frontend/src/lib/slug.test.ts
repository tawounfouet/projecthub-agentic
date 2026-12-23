import { describe, expect, it } from "vitest";
import { isValidSlug, slugify } from "./slug";

describe("slugify", () => {
  it("propose un identifiant à partir du nom, comme le backend", () => {
    expect(slugify("WebTech Solutions")).toBe("webtech-solutions");
    expect(slugify("  Équipe Données & IA !")).toBe("equipe-donnees-ia");
    expect(slugify("a".repeat(60))).toHaveLength(48);
  });
});

describe("isValidSlug", () => {
  it.each(["webtech", "seqens-data", "n0-socle"])("accepte %s", (slug) =>
    expect(isValidSlug(slug)).toBe(true),
  );
  it.each(["", "ab", "-debut", "fin-", "Majuscule", "avec espace", "a".repeat(49)])("refuse %s", (slug) =>
    expect(isValidSlug(slug)).toBe(false),
  );
});
