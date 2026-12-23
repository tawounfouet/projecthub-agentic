/** Initiales d'un nom, pour un avatar : « Thomas Awounfouet » donne « TA ». */
export function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  const letters = parts.length > 1 ? parts[0][0] + parts[parts.length - 1][0] : (parts[0] ?? "?").slice(0, 2);
  return letters.toUpperCase();
}

const DATE = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long", year: "numeric" });

/** « 19 janvier 2027 ». */
export function formatDate(iso: string): string {
  return DATE.format(new Date(iso));
}
