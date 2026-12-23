import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import csp from "../security/csp.json" with { type: "json" };

// L'API est relayée sur la même origine que le front : le cookie de session (SameSite=Lax) et le
// cookie CSRF lisible fonctionnent sans configuration CORS. Repris de LearnHub (ADR-003).
const apiProxy = {
  "/v1": { target: process.env.VITE_API_PROXY ?? "http://localhost:8000" },
  "/healthz": { target: process.env.VITE_API_PROXY ?? "http://localhost:8000" },
};

// CSP de production (security/csp.json, aussi utilisée par Caddy et Nginx), appliquée par
// `vite preview` quand PH_PREVIEW_CSP=1 : les tests de bout en bout tournent sous la même politique
// que la production. Les origines facultatives ({media}, {sentry}) sont retirées.
function contentSecurityPolicy(): string {
  return Object.entries(csp.directives)
    .map(([name, sources]) => [name, ...sources.filter((s) => !s.startsWith("{"))].join(" "))
    .join("; ");
}
const previewHeaders: Record<string, string> =
  process.env.PH_PREVIEW_CSP === "1" ? { "Content-Security-Policy": contentSecurityPolicy() } : {};

export default defineConfig({
  server: {
    // Écoute locale par défaut : définir VITE_HOST=0.0.0.0 pour exposer le serveur au réseau.
    host: process.env.VITE_HOST ?? "localhost",
    port: 5173,
    proxy: apiProxy,
  },
  preview: {
    host: process.env.VITE_HOST ?? "localhost",
    port: 4173,
    proxy: apiProxy,
    headers: previewHeaders,
  },
  plugins: [react()],
  build: {
    // Bibliothèques regroupées dans des fichiers stables, mis en cache d'une version à l'autre.
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            { name: "react", test: /node_modules[\\/](react|react-dom|react-router|scheduler)[\\/]/ },
            { name: "query", test: /node_modules[\\/]@tanstack[\\/]/ },
            { name: "ui", test: /node_modules[\\/](@radix-ui|lucide-react|sonner|next-themes)[\\/]/ },
            { name: "forms", test: /node_modules[\\/](zod|react-hook-form|@hookform)[\\/]/ },
          ],
        },
      },
    },
  },
  resolve: {
    alias: {
      "@": `${import.meta.dirname}/src`,
    },
  },
});
