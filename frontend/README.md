# Frontend

Interface React de ProjectHub : Vite, TypeScript, Tailwind CSS, composants shadcn/ui (Radix), TanStack Query, react-hook-form et zod. Le socle, le design system et le client d'API sont repris de LearnHub (ADR-003) ; la couleur principale (indigo) est propre à ProjectHub.

## Démarrer

```bash
npm install
npm run dev     # http://localhost:5173 ; /v1 est relayé vers l'API sur http://localhost:8000
```

Le front et l'API sont servis sur la même origine (relais de Vite en développement, reverse proxy ensuite) : le cookie de session `HttpOnly` et le cookie CSRF lisible fonctionnent sans CORS. Pour une API sur une autre origine : `VITE_API_URL` (voir `.env.example`).

## Organisation

```
src/
  api/          contrat OpenAPI exporté du backend et types générés (npm run api:generate)
  lib/api.ts    client typé : erreurs problem+json, request_id, jeton CSRF, session expirée
  session/      GET /v1/me, routes protégées (RequireAuth) et réservées aux visiteurs (GuestOnly)
  app/          fournisseurs, routes
  components/   ui (shadcn/ui), layout (gabarit commun), common (erreurs, états vides, formulaires)
  pages/        écrans (auth : E01)
```

## Erreurs

Toutes les erreurs de l'API sont en `application/problem+json`. Le client les transforme en `ApiProblemError` (`code`, `status`, `requestId`, `fieldError(champ)`). Un formulaire place les erreurs par champ (`errors: [{ field, message }]`) à côté du champ concerné (`applyApiError`), et affiche les autres en tête, avec la référence de la requête à copier.

## Écrans

| Écran | Routes | Issue |
|---|---|---|
| E01 Connexion et inscription | `/login`, `/signup`, `/forgot-password`, `/magic-link`, `/verify-email`, `/reset-password` | #10 |
| E02 Choix ou création de l'espace, invitations reçues | `/` | #11 |
| Accueil d'un espace | `/w/:ws` | #11 |
| E03 Paramètres de l'espace : général, membres, invitations | `/w/:ws/settings?tab=...` | #11 |
| Lien d'invitation reçu par e-mail | `/invitations/accept?token=...` | #11 |
