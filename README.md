# ProjectHub

> L'atelier de production logicielle où humains et agents IA travaillent ensemble, avec une traçabilité complète du besoin jusqu'au code en production.

ProjectHub est une plateforme de gestion de projets logiciels pensée pour le travail agentique : une tâche peut être confiée à un humain, à un agent de code (Claude Code, Codex, OpenCode, Antigravity, GitHub Copilot) ou à un orchestrateur, et chaque livraison garde sa lignée complète (besoin, brief, tâches, exécutions, branches, commits, PR, déploiements, preuves), quelle que soit la plateforme : GitHub, GitLab ou Azure DevOps.

C'est aussi un projet d'apprentissage, construit niveau par niveau avec la méthode **WebTech Forge** (WebTech Solutions) : modéliser seul, implémenter, tester les invariants, comparer aux références, écrire l'ADR.

## État

| Étape | État |
|---|---|
| Conception (vision, traçabilité, feuille de route, architecture, modélisation, interfaces, écrans) | Terminée |
| **N0 - Socle** | **En cours** : comptes, espaces, membres et invitations, de l'API à l'interface ; reste l'infrastructure, la recette et la démo |
| N1 à N9 | À venir (voir la feuille de route) |

## Documentation

| Document | Contenu |
|---|---|
| [Vision](docs/conception/ProjectHub-vision.md) | Pourquoi ProjectHub, principes, périmètre, décisions de cadrage |
| [Traçabilité](docs/conception/ProjectHub-tracabilite.md) | La lignée d'une tâche, du besoin à la production |
| [Feuille de route](docs/conception/ProjectHub-feuille-de-route.md) | Les dix niveaux N0 à N9, leurs invariants, démos et ADR |
| [Architecture](docs/conception/ProjectHub-architecture.md) | Processus, modules, événements, données, déploiement |
| [Modélisation](docs/conception/ProjectHub-modelisation.md) | Tables, contraintes et mécanismes de N0 à N3 |
| [Interfaces](docs/conception/ProjectHub-interfaces.md) | API REST, interfaces des modules, événements, MCP |
| [Écrans](docs/conception/ProjectHub-ecrans.md) | Maquettes basse fidélité de N0 à N3 |
| [ADR](docs/adr/README.md) | Registre des décisions d'architecture |
| [Conventions Git](docs/conventions/git.md) | Branches, commits, trailers, pull requests |
| [AGENTS.md](AGENTS.md) | Instructions pour les agents de code qui travaillent sur ce dépôt |

## Démarrer (backend)

Prérequis : [uv](https://docs.astral.sh/uv/) (il installe Python 3.13 si besoin).

### 1. PostgreSQL

Avec Docker :

```bash
docker compose up -d postgres
```

Sans Docker, avec un PostgreSQL installé localement (16 ou plus) :

```bash
psql -U postgres -c "CREATE ROLE projecthub LOGIN CREATEDB PASSWORD 'projecthub';"
psql -U postgres -c "CREATE DATABASE projecthub OWNER projecthub;"
```

Dans les deux cas, l'URL par défaut convient : `postgresql+psycopg://projecthub:projecthub@localhost:5432/projecthub`. Pour en changer, copier `backend/.env.example` en `backend/.env`.

Le rôle a besoin du droit `CREATEDB` : les tests d'intégration créent et recréent leur propre base, `projecthub_test`.

### 2. Backend

```bash
cd backend
uv sync                                   # dépendances et environnement virtuel
uv run alembic upgrade head               # migrations
uv run pytest                             # tests (ceux qui exigent PostgreSQL sont ignorés s'il manque)
uv run ruff check . && uv run ruff format --check .
uv run lint-imports                       # règles d'architecture entre modules
uv run uvicorn projecthub.entrypoints.web:app --reload
```

Puis `http://localhost:8000/healthz` (le processus répond), `http://localhost:8000/readyz` (la base répond) et la documentation OpenAPI sur `http://localhost:8000/docs`.

Pour qu'une base absente fasse échouer les tests au lieu de les ignorer, comme en CI : `PROJECTHUB_REQUIRE_DB=1 uv run pytest`.

## Démarrer (frontend)

Prérequis : Node 22 (ou plus récent). L'API doit tourner sur `http://localhost:8000` (voir ci-dessus).

```bash
cd frontend
npm install
npm run dev                               # http://localhost:5173, /v1 relayé vers l'API
```

En développement, les e-mails (lien de confirmation, lien magique, réinitialisation) ne partent pas : ils s'affichent dans la console de l'API, liens compris.

| Action | Commande |
|---|---|
| Tests | `npm test` |
| Lint, typage, format | `npm run lint`, `npm run typecheck`, `npm run format:check` |
| Build | `npm run build` |
| Types de l'API | `npm run api:generate` : exporte le contrat OpenAPI du backend et régénère `src/api/schema.d.ts` (la CI vérifie qu'ils sont à jour) |

## Organisation du dépôt

```
backend/      API FastAPI : monolithe modulaire, un module par domaine (identity, workspace, ...)
frontend/     Interface React : Vite, TypeScript, Tailwind, shadcn/ui (repris de LearnHub)
infra/        Terraform et Ansible (à venir, repris de LearnHub)
docs/         Conception, ADR, conventions
```

## Licence

À définir.
