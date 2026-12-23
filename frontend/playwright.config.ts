import { defineConfig, devices } from "@playwright/test";

/**
 * Tests de bout en bout contre l'API réelle : `npm run test:e2e`. Repris de LearnHub (ADR-003).
 *
 * Prérequis : l'API sur http://localhost:8000 avec les e-mails en console
 * (PROJECTHUB_EMAIL_BACKEND=console), sa sortie écrite dans le fichier E2E_API_LOG, où les tests
 * lisent les liens reçus par e-mail. La CI (job « Bout en bout ») prépare tout cela.
 * PW_CHROMIUM_PATH : un Chrome déjà installé, à la place de celui de Playwright.
 */
const executablePath = process.env.PW_CHROMIUM_PATH;

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: "http://localhost:4173",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    locale: "fr-FR",
    timezoneId: "Europe/Paris",
    launchOptions: executablePath ? { executablePath, args: ["--no-proxy-server"] } : undefined,
  },
  projects: [{ name: "chrome", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    // Build de production servi par `vite preview` (qui relaie /v1 vers l'API), sous la CSP de production.
    command: "npm run build && npx vite preview --port 4173 --strictPort",
    url: "http://localhost:4173",
    env: { PH_PREVIEW_CSP: "1" },
    reuseExistingServer: !process.env.CI,
    timeout: 180_000,
  },
});
