# ADR-003 - Reprise du socle LearnHub

| Statut | Date | Niveau | Décision de cadrage |
|---|---|---|---|
| Acceptée (vérifiée le 2026-12-23, écarts notés ci-dessous) | 2026-12-23 | N0 | Vision, section 10.1 |

## Contexte

LearnHub (dépôt `tawounfouet/learnhub`) a déjà tranché la plupart des choix de socle : langage, framework, base de données, environnements, infrastructure. Les refaire pour ProjectHub ne serait pas un apprentissage nouveau ; les reprendre permet de concentrer l'effort sur ce qui est propre à ProjectHub (agents, lignée, intégrations).

## Décision

ProjectHub reprend de LearnHub :

| Sujet | Choix repris |
|---|---|
| Backend | Python, FastAPI, gestion des dépendances avec uv |
| Base de données | PostgreSQL : local ou Docker en dev, Neon en recette, auto-géré sur VPS Hetzner en production |
| Frontend | React |
| E-mails transactionnels | Resend |
| Stockage objet | Cloudflare R2 |
| Infrastructure | Terraform (mise en place) et Ansible (déploiement) dans `infra/`, multi-fournisseur |
| Environnements | dev local sans Docker, dev local avec Docker, preview (Vercel), recette, production |
| CAPTCHA | En recette et en production seulement |

Ce que ProjectHub ajoute ou change :

- Quatre processus au lieu d'un (`web`, `mcp`, `worker`, `scheduler`) : la preview Vercel ne fait tourner que le frontend et l'API (voir l'architecture, section 9.1).
- Règles d'architecture vérifiées en CI dès N0 (ADR-001).

## Points à vérifier dans le code de LearnHub

Vérifiés le 2026-12-23 (issues #10 et #12), sur `tawounfouet/learnhub` à jour à cette date.

- [x] **Mécanisme d'authentification** : même principe dans les deux projets (cookie de session `HttpOnly`, seule l'empreinte SHA-256 du jeton en base, jeton CSRF dans `X-CSRF-Token` sur les requêtes qui modifient, Argon2 pour les mots de passe, lien magique). ProjectHub a écrit le sien (#4 à #6) avant la vérification, sans copier : le jeton CSRF y est stocké (empreinte) plutôt que dérivé de la session, et le mot de passe est posé à la vérification de l'adresse (pas de pré-détournement de compte). Pas de reprise à faire en N0 ; à reprendre plus tard si besoin : liste des mots de passe courants, double authentification des administrateurs.
- [x] **Structure de `infra/`** (#12) : reprise entière (Terraform multi-fournisseur, Ansible, Makefile), noms renommés (`learnhub` en `projecthub`, `LH_` en `PROJECTHUB_`). Rôle `app` adapté : réglages de l'API, routes `/v1`, `/healthz` et `/readyz`, migrations Alembic de ProjectHub, pas de worker.
- [x] **CI et environnements** (#10, #12) : workflows *Infra*, *Déploiement* et *Aperçu* repris ; job frontend et tests de bout en bout Playwright (démo de N0 dans Chrome, sous la CSP de production) ; image de l'API construite et démarrée en CI.
- [x] **Réglages** : variables d'environnement à préfixe (`PROJECTHUB_`), fichier `.env`, et `PROJECTHUB_ENV_FILE` pour lire l'environnement de l'API sur une VM (comme `LH_ENV_FILE`).
- [x] **Socle frontend** (#10) : Vite, React, TypeScript, Tailwind et design system, composants shadcn/ui, TanStack Query, client `openapi-fetch` typé par `openapi-typescript`, ESLint, Prettier, Vitest et Playwright repris ; couleur principale propre à ProjectHub (indigo).

## Écarts avec LearnHub

| Sujet | LearnHub | ProjectHub en N0 | Suite |
|---|---|---|---|
| Préfixe de l'API | `/api/v1` | `/v1`, plus `/healthz` et `/readyz` | Choisi par les interfaces de ProjectHub, section 2 |
| Processus | API et worker de la file des e-mails | API seule (e-mails envoyés après la réponse) | `worker` et `scheduler` en N4 |
| Compartiments R2 | médias, sauvegardes | sauvegardes (production) | Preuves des exécutions en N5 |
| CAPTCHA (Friendly Captcha) | Exigé en recette et en production, à l'inscription | Repris (#12), exigé aussi pour le lien magique et le mot de passe oublié, qui envoient eux aussi un e-mail à une adresse saisie par un visiteur | |
| Aperçus de pull request (Vercel et branche Neon) | Oui | Repris (#12) : `vercel.json` et `api/index.py`, réglages d'aperçu propres à ProjectHub (`PROJECTHUB_DATABASE_NULL_POOL`, `PROJECTHUB_EMAIL_REDIRECT_TO`, `PROJECTHUB_EMAIL_INLINE`) | Pas de données de démonstration |
| Workflow *Variantes* (VM de test hebdomadaires) | Oui | Non | Plus tard, quand une variante sera utilisée |
| Supervision (Sentry, OpenTelemetry), paiements, back-office, médias | Oui | Non | Selon les besoins de ProjectHub |
| Épinglage de l'image Python par digest | Oui | Tag `python:3.13-slim` | Avant la production |

## Conséquences

- Le niveau N0 de ProjectHub va plus vite : une partie du code et de l'infrastructure est adaptée plutôt qu'écrite.
- Les corrections apportées au socle de l'un des deux projets sont à reporter dans l'autre.

## Liens

- `docs/conception/ProjectHub-vision.md`, section 10.1
- `docs/conception/ProjectHub-architecture.md`, sections 7 et 9
