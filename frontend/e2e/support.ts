import { readFileSync } from "node:fs";
import { expect, type Page } from "@playwright/test";

export const PASSWORD = "une phrase de passe solide";

/** Identifiant propre à chaque exécution : les comptes et l'espace ne se mélangent pas d'un essai à l'autre. */
export const RUN = Date.now().toString(36);

export function address(name: string): string {
  return `${name}+${RUN}@exemple.fr`;
}

/**
 * Lien du dernier e-mail envoyé à `to`, lu dans la sortie de l'API (e-mails en console). Attend
 * quelques secondes : l'e-mail part après la réponse.
 */
export async function emailLink(to: string, path: string): Promise<string> {
  const logFile = process.env.E2E_API_LOG;
  if (!logFile) throw new Error("E2E_API_LOG : fichier de sortie de l'API, où lire les e-mails.");
  const pattern = new RegExp(`https?://[^\\s]+/${path}\\?token=[A-Za-z0-9_-]+`);
  let link: string | undefined;
  await expect
    .poll(
      () => {
        const log = readFileSync(logFile, "utf-8");
        const start = log.lastIndexOf(`à ${to} :`);
        link = start >= 0 ? log.slice(start).match(pattern)?.[0] : undefined;
        return link;
      },
      { message: `e-mail « ${path} » pour ${to}`, timeout: 10_000 },
    )
    .toBeTruthy();
  // Les liens pointent vers PROJECTHUB_APP_BASE_URL ; on garde le chemin, servi ici par vite preview.
  const url = new URL(link!);
  return url.pathname + url.search;
}

/** Inscription, confirmation de l'adresse par le lien reçu, puis connexion. */
export async function signUpAndLogIn(page: Page, name: string, email: string) {
  await page.goto("/signup");
  await expect(page.getByRole("heading", { name: "Créer un compte" })).toBeVisible();
  await page.getByLabel("Nom").fill(name);
  await page.getByLabel("Adresse e-mail").fill(email);
  await page.getByLabel("Mot de passe").fill(PASSWORD);
  await page.getByRole("button", { name: "Créer mon compte" }).click();
  await expect(page.getByText("Vérifiez votre boîte de réception")).toBeVisible();

  await page.goto(await emailLink(email, "verify-email"));
  await expect(page.getByText("Adresse confirmée")).toBeVisible();
  await page.getByLabel("Adresse e-mail").fill(email);
  await page.getByLabel("Mot de passe").fill(PASSWORD);
  await page.getByRole("button", { name: "Se connecter" }).click();
  // Connecté : écran de choix des espaces (E02).
  await expect(page.getByRole("heading", { name: `Bonjour ${name.split(" ")[0]}` })).toBeVisible();
}
