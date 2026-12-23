# ADR-002 - Multi-utilisateurs dès N0 et isolation par espace de travail

| Statut | Date | Niveau | Décision de cadrage |
|---|---|---|---|
| Acceptée | 2026-12-19 | N0 | D4 |

## Contexte

L'usage de la v1 est solo, mais ProjectHub accueillera ensuite des collaborateurs, des clients et des agents. Ajouter le multi-utilisateurs après coup obligerait à reprendre toutes les tables et toutes les requêtes. La faille la plus probable d'un outil multi-utilisateurs est l'oubli d'un filtre par espace.

## Décision

1. **Modèle multi-utilisateurs dès N0** : espaces de travail, appartenances avec rôles (`owner`, `admin`, `member`, `guest`), invitations.
2. **`workspace_id` sur toute table qui appartient à un espace**, en tête des index composites.
3. **En N0 : filtre applicatif seul**, appliqué de façon centralisée par la couche d'accès aux données à partir du contexte de la requête (utilisateur ou jeton d'agent), jamais à la main dans chaque requête.
4. **Plus tard : Row-Level Security PostgreSQL** comme seconde barrière (`SET app.workspace_id` en début de transaction), sans changement de schéma.

## Conséquences

- Un test d'isolation couvre chaque route : un utilisateur ne voit jamais les données d'un espace dont il n'est pas membre, et reçoit `404 not_found` (on ne révèle pas l'existence de la ressource).
- Toute nouvelle table d'un espace doit avoir `workspace_id` : point de revue systématique des PR qui ajoutent une migration.
- La RLS pourra être activée table par table quand le nombre d'utilisateurs le justifiera.

## Alternatives étudiées

| Option | Pour | Contre |
|---|---|---|
| **Filtre applicatif centralisé** (retenu en N0) | Simple, testable, portable | Un oubli hors de la couche centrale reste possible |
| Filtre applicatif + RLS dès N0 | Défense en profondeur | Complexité de mise en place (rôles, variables de session, migrations) dès le premier niveau |
| Une base ou un schéma par espace | Isolation physique | Migrations multipliées, requêtes transverses impossibles |

## Comparaison aux références

- Plane : `workspace` en tête de la plupart des modèles, filtrage applicatif.
- GitHub, GitLab, Azure DevOps : organisation ou groupe comme frontière d'isolation.

## Liens

- `docs/conception/ProjectHub-architecture.md`, section 6.2
- `docs/conception/ProjectHub-modelisation.md`, sections 1.1 et 4
