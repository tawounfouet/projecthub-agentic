# AGENTS.md - Instructions pour les agents de code

Ce fichier s'adresse à tous les agents qui travaillent sur ce dépôt (Claude Code, Codex, OpenCode, Antigravity, GitHub Copilot) et aux humains qui les encadrent. Lis-le en entier avant de commencer une tâche.

## 1. Le projet en bref

ProjectHub est une plateforme de gestion de projets logiciels où une tâche peut être confiée à un humain ou à un agent IA, et où chaque livraison garde sa lignée complète, du besoin au code en production. La conception complète est dans `docs/conception/`. En cas de doute sur une règle métier, ces documents font foi ; s'ils ne répondent pas, pose la question au lieu d'inventer.

Niveau en cours : **N0 - Socle** (voir `docs/conception/ProjectHub-feuille-de-route.md`, section 3).

## 2. Méthode WebTech Forge

Chaque primitive suit la même boucle :

1. **Modéliser** à partir du besoin et des documents de conception.
2. **Implémenter** la version minimale.
3. **Tester les invariants** listés dans la feuille de route pour le niveau.
4. **Comparer** avec les références (Plane, OpenProject, API GitHub, GitLab, Azure DevOps).
5. **Écrire l'ADR** dans `docs/adr/` quand une décision est prise.

Un niveau est terminé quand sa démo est faite, ses invariants testés en CI, ses ADR écrits et les documents à jour.

## 3. Commandes

Depuis `backend/` :

| Action | Commande |
|---|---|
| Installer | `uv sync` |
| Base de données (dev) | `docker compose up -d postgres` depuis la racine, ou PostgreSQL local (voir README) |
| Migrations | `uv run alembic upgrade head` ; nouvelle migration : `uv run alembic revision --autogenerate --rev-id <n> -m "..."`, puis relire le fichier généré ; `uv run alembic check` vérifie que modèles et migrations sont alignés (aussi en CI) |
| Tests | `uv run pytest` (avec `PROJECTHUB_REQUIRE_DB=1` pour exiger PostgreSQL) |
| Lint | `uv run ruff check .` |
| Format | `uv run ruff format .` |
| Règles d'architecture | `uv run lint-imports` |
| Lancer l'API | `uv run uvicorn projecthub.entrypoints.web:app --reload` |

Depuis `frontend/` :

| Action | Commande |
|---|---|
| Installer | `npm install` (ou `npm ci` en CI) |
| Lancer | `npm run dev` (relaie `/v1` vers l'API locale) |
| Tests | `npm test` ; bout en bout : `npm run test:e2e` (voir `frontend/README.md`) |
| Lint, typage, format | `npm run lint`, `npm run typecheck`, `npm run format` |
| Types de l'API | `npm run api:generate` après tout changement de route ou de schéma du backend |

Avant de proposer une PR, les quatre vérifications (tests, lint, format, architecture) doivent passer, et côté frontend : lint, typage, tests, build et contrat d'API à jour.

## 4. Règles d'architecture (vérifiées en CI)

- **Monolithe modulaire** : un package par module dans `backend/src/projecthub/` (`identity`, `workspace`, puis `portfolio`, `planning`, ...).
- **Un module n'importe d'un autre module que son `api.py`.** Jamais son `domain`, `application`, `infrastructure` ou `interface`.
- **À l'intérieur d'un module, quatre couches** : `interface` -> `infrastructure` -> `application` -> `domain`. Une couche n'importe que les couches en dessous. `domain` n'importe ni FastAPI, ni SQLAlchemy, ni aucun autre module.
- **`projecthub.shared`** (noyau partagé) n'importe aucun module métier.
- **Pas d'accès aux tables d'un autre module** : un schéma PostgreSQL par module.
- **Toute table qui appartient à un espace utilise le mixin `WorkspaceScoped`** (`projecthub.shared.tenancy`) : le filtre par espace est ajouté automatiquement à chaque requête ORM. Ne jamais l'écrire à la main ; une requête légitimement transverse le déclare avec `execution_options(skip_workspace_filter=True)` et le justifie dans la PR.
- **Une commande s'exécute dans une `UnitOfWork`** (`projecthub.shared.uow`) : sans `commit()` explicite, tout est annulé.
- **Un changement d'état et son événement sont écrits dans la même transaction** (journal `events.event`, à partir de N2).
- **Les invariants vivent dans `domain`** et se testent sans base de données ; ceux qui dépendent de la concurrence se testent contre un vrai PostgreSQL.

## 5. Conventions de code

- Python 3.13, annotations de type partout, `ruff` pour le lint et le format.
- **Langue** : identifiants, noms de tables, valeurs stockées, noms d'événements (`work_item.status_changed`) et noms d'outils MCP (`list_my_tasks`) en **anglais**. Documentation, messages d'erreur affichés et interface en **français**.
- **Typographie** : ne jamais utiliser le tiret cadratin (U+2014) dans aucun texte (code, commentaires, documentation, messages de commit, PR). Utiliser le trait d'union `-`.
- Erreurs de l'API au format `application/problem+json` avec un `code` stable (catalogue dans `docs/conception/ProjectHub-interfaces.md`, section 8). Lever les erreurs de `projecthub.shared.errors`, jamais `HTTPException` directement dans le domaine.
- Identifiants : UUID v7 via `projecthub.shared.ids.new_id()`. Heure : via `projecthub.shared.clock`, jamais `datetime.now()` directement dans le domaine.

## 6. Git : branches, commits, PR

Détail dans `docs/conventions/git.md`. L'essentiel :

- Une branche par tâche : `<type>/<référence>-<description-courte>`, par exemple `feat/12-healthcheck` ou `feat/PH-142-export-csv`.
- Messages au format Conventional Commits, suivis de **trailers** :

```
feat(workspace): refuser le retrait du dernier propriétaire

Refs: #12
Agent: claude-code
Model: claude-opus-5-5
Co-authored-by: Thomas Awounfouet <adresse>
```

- `Refs` est obligatoire : numéro d'issue GitHub (`#12`), work item Azure Boards (`AB#123`), puis clé ProjectHub (`PH-142`) quand ProjectHub gérera son propre backlog.
- `Agent` et `Model` sont obligatoires quand un agent a écrit le commit. C'est ce qui alimentera la lignée de ProjectHub.
- Les PR suivent le modèle `.github/pull_request_template.md` et sont relues par un humain avant fusion.

## 7. Ce qu'il ne faut pas faire

- Pousser directement sur `main`.
- Modifier une migration déjà fusionnée : en créer une nouvelle.
- Contourner une règle d'architecture pour « aller plus vite » : signale-le plutôt dans la PR.
- Ajouter une dépendance sans le justifier dans la PR.
- Mettre un secret, un jeton ou une donnée personnelle réelle dans le code, les tests ou les fixtures.
