import { expect, test } from "@playwright/test";
import { address, emailLink, RUN, signUpAndLogIn } from "./support";

/**
 * Démo de N0 (feuille de route, section 3), entièrement depuis l'interface : inscription, création
 * de l'espace « WebTech Solutions », invitation d'un second compte, connexion de ce compte avec le
 * rôle invité. Puis l'acceptation par le lien de l'e-mail et la règle du dernier propriétaire.
 */
test("démo de N0 : un espace, une invitation, un invité", async ({ browser }) => {
  const thomasEmail = address("thomas");
  const graceEmail = address("grace");
  const yacineEmail = address("yacine");
  const slug = `webtech-${RUN}`;
  const [thomas, grace, yacine] = await Promise.all(
    [0, 1, 2].map(async () => (await browser.newContext()).newPage()),
  );

  await test.step("Thomas s'inscrit et crée « WebTech Solutions »", async () => {
    await signUpAndLogIn(thomas, "Thomas Awounfouet", thomasEmail);
    await expect(thomas.getByRole("heading", { name: "Créer un espace" })).toBeVisible();
    await thomas.getByLabel("Nom de l'espace").fill("WebTech Solutions");
    await expect(thomas.getByLabel("Identifiant")).toHaveValue("webtech-solutions");
    await thomas.getByLabel("Identifiant").fill(slug);
    await thomas.getByRole("button", { name: "Créer l'espace" }).click();
    await expect(thomas).toHaveURL(new RegExp(`/w/${slug}$`));
    await expect(thomas.getByRole("heading", { name: "WebTech Solutions" })).toBeVisible();
  });

  await test.step("Thomas invite Grace comme invitée et Yacine comme membre", async () => {
    await thomas.getByRole("link", { name: "Paramètres de l'espace" }).click();
    await thomas.getByRole("tab", { name: "Invitations" }).click();
    for (const [email, role] of [
      [graceEmail, "Invité"],
      [yacineEmail, "Membre"],
    ]) {
      await thomas.getByLabel("Adresse e-mail").fill(email);
      await thomas.getByLabel("Rôle").click();
      await thomas.getByRole("option", { name: role }).click();
      await thomas.getByRole("button", { name: "Envoyer l'invitation" }).click();
      await expect(thomas.getByText(email, { exact: true })).toBeVisible();
    }
  });

  await test.step("Grace crée son compte et rejoint l'espace comme invitée", async () => {
    await signUpAndLogIn(grace, "Grace Atchombat", graceEmail);
    await expect(grace.getByText("Thomas Awounfouet vous invite comme invité")).toBeVisible();
    await grace.getByRole("button", { name: "Rejoindre WebTech Solutions" }).click();
    await expect(grace).toHaveURL(new RegExp(`/w/${slug}$`));
    await grace.getByRole("link", { name: "Paramètres de l'espace" }).click();
    await expect(grace.getByRole("tab", { name: "Membres" })).toBeDisabled();
    await expect(grace.getByLabel("Nom de l'espace")).toBeDisabled();
  });

  await test.step("Yacine ouvre le lien de l'e-mail : connexion, puis l'espace", async () => {
    const link = await emailLink(yacineEmail, "invitations/accept");
    await yacine.goto(link);
    await expect(yacine).toHaveURL(/\/login\?next=/);
    await expect(yacine.getByText("Connectez-vous avec l'adresse invitée")).toBeVisible();
    await signUpAndLogIn(yacine, "Yacine", yacineEmail);
    await yacine.goto(link);
    await expect(yacine).toHaveURL(new RegExp(`/w/${slug}$`));
  });

  await test.step("Le dernier propriétaire ne peut ni partir ni être rétrogradé", async () => {
    await thomas.getByRole("tab", { name: "Membres" }).click();
    await expect(thomas.getByRole("heading", { name: "Membres (3)" })).toBeVisible();
    const row = thomas.getByRole("row").filter({ hasText: "Thomas Awounfouet" });
    await expect(row.getByRole("button", { name: "Quitter l'espace" })).toBeDisabled();
    await expect(row.getByLabel(/Dernier propriétaire/).first()).toBeVisible();
  });

  await test.step("Grace quitte l'espace d'elle-même", async () => {
    await grace.getByRole("button", { name: "Quitter l'espace" }).click();
    await grace.getByRole("alertdialog").getByRole("button", { name: "Quitter l'espace" }).click();
    await expect(grace.getByRole("heading", { name: "Créer un espace" })).toBeVisible();
    await thomas.reload();
    await expect(thomas.getByRole("heading", { name: "Membres (2)" })).toBeVisible();
  });
});
