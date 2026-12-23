# ProjectHub

> L'atelier de production logicielle où humains et agents IA travaillent ensemble, avec une traçabilité complète du besoin jusqu'au code en production.

ProjectHub est une plateforme de gestion de projets logiciels pensée pour le travail agentique : une tâche peut être confiée à un humain, à un agent de code (Claude Code, Codex, OpenCode, Antigravity, GitHub Copilot) ou à un orchestrateur, et chaque livraison garde sa lignée complète (besoin, brief, tâches, exécutions, branches, commits, PR, déploiements, preuves), quelle que soit la plateforme : GitHub, GitLab ou Azure DevOps.

C'est aussi un projet d'apprentissage, construit niveau par niveau avec la méthode **WebTech Forge** (WebTech Solutions) : modéliser seul, implémenter, tester les invariants, comparer aux références, écrire l'ADR.

## État

| Étape | État |
|---|---|
| Conception (vision, traçabilité, feuille de route, architecture, modélisation, interfaces, écrans) | Terminée |
| **N0 - Socle** | **En cours** : squelette du backend, conventions, CI |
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

```bash
cd backend
uv sync                                   # dépendances et environnement virtuel
uv run pytest                             # tests
uv run ruff check . && uv run ruff format --check .
uv run lint-imports                       # règles d'architecture entre modules
uv run uvicorn projecthub.entrypoints.web:app --reload
```

Puis `http://localhost:8000/healthz` et la documentation OpenAPI sur `http://localhost:8000/docs`.

## Organisation du dépôt

```
backend/      API FastAPI : monolithe modulaire, un module par domaine (identity, workspace, ...)
frontend/     Interface React (à venir dans N0)
infra/        Terraform et Ansible (à venir, repris de LearnHub)
docs/         Conception, ADR, conventions
```

## Licence

À définir.
