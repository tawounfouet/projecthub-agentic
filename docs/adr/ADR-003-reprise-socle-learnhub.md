# ADR-003 - Reprise du socle LearnHub

| Statut | Date | Niveau | Décision de cadrage |
|---|---|---|---|
| Acceptée (détails à vérifier dans le code de LearnHub) | 2026-12-23 | N0 | Vision, section 10.1 |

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

- [ ] Mécanisme d'authentification (sessions en cookie, lien magique) et ce qui peut être copié tel quel.
- [ ] Structure de `infra/` (Terraform, Ansible) et variables à renommer.
- [ ] Configuration de la CI et des environnements de preview.
- [ ] Gestion des réglages (variables d'environnement, fichiers `.env`).
- [x] Socle frontend (#10) : Vite, React, TypeScript, Tailwind et design system, composants shadcn/ui, TanStack Query, client `openapi-fetch` typé par `openapi-typescript`, ESLint, Prettier et Vitest repris ; couleur principale propre à ProjectHub (indigo).

## Conséquences

- Le niveau N0 de ProjectHub va plus vite : une partie du code et de l'infrastructure est adaptée plutôt qu'écrite.
- Les corrections apportées au socle de l'un des deux projets sont à reporter dans l'autre.

## Liens

- `docs/conception/ProjectHub-vision.md`, section 10.1
- `docs/conception/ProjectHub-architecture.md`, sections 7 et 9
