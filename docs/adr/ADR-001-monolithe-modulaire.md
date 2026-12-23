# ADR-001 - Monolithe modulaire et découpage en modules

| Statut | Date | Niveau | Décision de cadrage |
|---|---|---|---|
| Acceptée | 2026-12-23 | N0 | Reprise de LearnHub (vision, section 10.1) |

## Contexte

ProjectHub couvre des domaines distincts (comptes, espaces, projets, planification, lignée, exécutants, intégrations, exécutions, orchestration, pilotage) qui apparaissent niveau par niveau. Le projet est développé par une personne aidée d'agents de code : il faut des frontières nettes pour que chaque agent travaille dans un périmètre clair, sans le coût d'exploitation de services séparés.

## Décision

**Un seul code Python (FastAPI), découpé en modules métier**, déployé sous forme de quatre processus qui partagent ce code : `web`, `mcp`, `worker`, `scheduler` (voir `docs/conception/ProjectHub-architecture.md`, sections 2 et 3).

Modules prévus et niveau d'apparition :

| Module | Niveau |
|---|---|
| `identity`, `workspace` | N0 |
| `portfolio` | N1 |
| `planning`, `lineage` | N2 |
| `executors` | N3 |
| `integrations` | N4, N7 |
| `delivery`, `notifications` | N5 |
| `agent_gateway` | N6 |
| `orchestration` | N8 |
| `analytics` | N9 |

Règles, vérifiées en CI par import-linter (`backend/pyproject.toml`) :

1. Un module n'importe d'un autre module que son `api.py`.
2. Chaque module a quatre couches : `interface`, `infrastructure`, `application`, `domain` ; une couche n'importe que les couches en dessous.
3. Le noyau partagé (`projecthub.shared`) n'importe aucun module métier.
4. Chaque module possède son schéma PostgreSQL ; aucune requête ne lit les tables d'un autre module.

## Conséquences

- Un agent peut recevoir une tâche limitée à un module, avec des règles qu'un outil vérifie à sa place.
- Une seule base de code, une seule migration, un seul déploiement à exploiter.
- Les règles d'import sont ajoutées à `pyproject.toml` à chaque nouveau module : c'est une étape de la définition de « niveau terminé ».
- Un découpage en services reste possible plus tard, module par module, puisque les frontières existent déjà.

## Alternatives étudiées

| Option | Pour | Contre |
|---|---|---|
| Monolithe sans frontières | Démarrage le plus rapide | Couplage qui grandit, agents sans périmètre clair |
| **Monolithe modulaire** (retenu) | Frontières vérifiées, une seule chose à exploiter | Discipline à tenir, règles à maintenir |
| Microservices | Isolation forte | Coût d'exploitation, contrats réseau, transactions distribuées : disproportionné |

## Comparaison aux références

- Plane : monolithe Django découpé en applications, avec un service Node séparé pour le temps réel.
- OpenProject : monolithe Rails organisé en modules (plugins internes).

Versions lues : à compléter lors de la comparaison détaillée.

## Liens

- `docs/conception/ProjectHub-architecture.md`, sections 2, 3 et 4
- `AGENTS.md`, section 4
