import { describe, expect, it } from "vitest";
import { safeNext } from "./session";

describe("safeNext", () => {
  it("accepte un chemin interne", () => {
    expect(safeNext("/w/atelier?tab=membres")).toBe("/w/atelier?tab=membres");
  });

  it.each([null, "", "https://exemple.fr", "//exemple.fr", "/\\exemple.fr", "javascript:alert(1)"])(
    "refuse %s et revient à l'accueil",
    (next) => {
      expect(safeNext(next)).toBe("/");
    },
  );
});
