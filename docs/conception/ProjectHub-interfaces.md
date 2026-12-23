# ProjectHub - Interfaces et contrats

> Ce que chaque partie de ProjectHub promet aux autres : l'API REST, les interfaces publiques des modules, les événements de domaine, les webhooks entrants et le serveur MCP.
> Document vivant, construit avec la méthode WebTech Forge : les contrats sont écrits **avant** le code, puis confrontés aux références (Plane, API GitHub, GitLab et Azure DevOps).
> Documents liés : ProjectHub-vision.md, ProjectHub-tracabilite.md, ProjectHub-feuille-de-route.md, ProjectHub-architecture.md, ProjectHub-modelisation.md, ProjectHub-ecrans.md.

---

## Comment lire ce document

- La **section 1** montre tous les contrats d'un coup d'œil et qui les utilise.
- Les **sections 2 et 3** décrivent l'API REST : conventions communes, puis les routes de N0 à N3.
- La **section 4** décrit les interfaces publiques des modules, à l'intérieur du backend.
- La **section 5** décrit les événements de domaine et leur catalogue de N0 à N3.
- Les **sections 6 et 7** esquissent les contrats qui arrivent plus tard : webhooks entrants (N4) et serveur MCP (N6).
- Les **sections 8 à 10** couvrent les erreurs, le versionnement et l'ordre d'apparition des contrats.

**Règle de vérité** : ce document décrit l'intention. Dès qu'un contrat existe dans le code, la spécification OpenAPI générée par FastAPI (`docs/openapi/`) et les schémas JSON des événements (`docs/events/`) font foi, et ce document est mis à jour dans le même commit.

Les exemples (identifiants, noms, numéros) sont fictifs.

## Sommaire

1. Les contrats et leurs consommateurs
2. Conventions de l'API REST
3. API REST v1, de N0 à N3
4. Interfaces publiques des modules
5. Événements de domaine
6. Webhooks entrants (N4)
7. Serveur MCP (N6)
8. Erreurs
9. Versionnement
10. Ordre d'apparition des contrats
11. ADR concernés
12. Questions ouvertes

---

## 1. Les contrats et leurs consommateurs

```mermaid
flowchart LR
    FE[Frontend React] -- HTTPS, cookie de session --> REST[API REST v1]
    AG[Agents de code] -- jeton d'agent --> MCP[Serveur MCP N6]
    PLAT[GitHub, GitLab, Azure DevOps] -- signature --> WH[Webhooks entrants N4]

    REST --> MOD[Interfaces publiques des modules]
    MCP --> MOD
    WH --> PORTS[Ports des adaptateurs N4]
    PORTS --> MOD

    MOD -- publient --> EV[Événements de domaine]
    EV -- au moins une fois --> CONS[Consommateurs : lineage, notifications, transitions automatiques, analytics]
    EV -. plus tard .-> OUT[Webhooks sortants]
```

| Contrat | Fournisseur | Consommateurs | Forme | Niveau |
|---|---|---|---|---|
| API REST v1 | Processus web | Frontend, puis outils tiers | HTTP + JSON, OpenAPI | N0 |
| Interfaces publiques des modules | Chaque module (`api.py`) | Les autres modules, les interfaces | Fonctions Python typées et objets de transfert | N0 |
| Événements de domaine | Les modules, via le noyau | `lineage`, `notifications`, transitions automatiques, `analytics` | Enveloppe JSON + schéma par type | N2 |
| Webhooks entrants | Plateformes | Module `integrations` | HTTP signé, propre à chaque plateforme | N4 |
| Ports des adaptateurs | Module `integrations` | Adaptateurs GitHub, Azure DevOps, GitLab | Protocoles Python, suite de tests de contrat | N4 |
| Serveur MCP | Processus MCP | Agents de code, orchestrateur | Outils et ressources MCP | N6 |
| Webhooks sortants | Processus worker | Outils tiers | HTTP signé, même enveloppe que les événements | N9 ou plus tard |

## 2. Conventions de l'API REST

| Sujet | Convention |
|---|---|
| Base | `https://api.<domaine>/v1` ; les ressources d'un espace sont sous `/v1/workspaces/{ws}` (`ws` = slug de l'espace) |
| Format | JSON, noms en `snake_case`, dates ISO 8601 en UTC (`2027-01-12T09:14:00Z`), montants en chaîne décimale |
| Identifiants | UUID ; les projets sont aussi adressables par clé (`/projects/PH`), les work items par clé (`/work-items/PH-142`), y compris par une clé ancienne (alias) |
| Lecture d'une collection | Pagination par curseur : `?limit=50&cursor=...` ; réponse `{ "data": [...], "next_cursor": "..." }` ; `limit` maximum 200 |
| Filtres et tri | Paramètres explicites (`?type=task&status_category=en_cours`) ; tri par `?sort=-updated_at` |
| Concurrence | Chaque ressource modifiable renvoie un `ETag` égal à sa `version` ; `PATCH` exige `If-Match`, sinon `428` ; version dépassée, `412` |
| Idempotence | En-tête `Idempotency-Key` accepté sur tous les `POST`, conservé 24 heures ; même clé et même corps : même réponse ; même clé et autre corps : `409` |
| Authentification | Humains : cookie de session et jeton CSRF (`X-CSRF-Token`) sur les requêtes qui modifient ; agents (N6) : `Authorization: Bearer <jeton d'agent>` |
| Corrélation | `X-Request-Id` accepté ou généré, renvoyé dans la réponse, propagé jusqu'aux événements (`correlation_id`) |
| Limites | En-têtes `RateLimit-Limit`, `RateLimit-Remaining`, `RateLimit-Reset` ; dépassement : `429` |
| Erreurs | `application/problem+json` (RFC 9457) avec un `code` stable (section 8) |
| Création | `201 Created` avec l'objet créé et l'en-tête `Location` |
| Actions métier | Une action qui n'est pas une simple modification de champ est une sous-ressource en `POST` : `/transitions`, `/move`, `/archive`, `/rename-key` |

### 2.1 Concurrence optimiste

```mermaid
sequenceDiagram
    participant A as Onglet A
    participant B as Onglet B
    participant API as API REST

    A->>API: GET /work-items/PH-142
    API-->>A: 200, ETag "7"
    B->>API: GET /work-items/PH-142
    API-->>B: 200, ETag "7"
    A->>API: PATCH (If-Match "7") priorité haute
    API-->>A: 200, ETag "8"
    B->>API: PATCH (If-Match "7") échéance au 15/01
    API-->>B: 412 version_conflict, version courante 8
    B->>API: GET puis PATCH (If-Match "8")
    API-->>B: 200, ETag "9"
```

## 3. API REST v1, de N0 à N3

Toutes les routes ci-dessous, sauf `/v1/auth/*` et `/v1/me`, sont préfixées par `/v1/workspaces/{ws}` quand elles portent sur un espace.

### 3.1 N0 - Comptes

| Méthode | Route | Rôle |
|---|---|---|
| `POST` | `/v1/auth/signup` | Inscription (e-mail, nom, mot de passe) ; répond toujours `202`, que l'adresse soit libre ou non (pas d'énumération) ; envoie un lien de vérification, ou un e-mail « compte existant ». Le mot de passe n'est appliqué qu'à la vérification du lien |
| `POST` | `/v1/auth/verify-email` | Valide un jeton de vérification |
| `POST` | `/v1/auth/login` | Connexion ; pose le cookie de session `ph_session` (`HttpOnly`, `SameSite=Lax`, `Secure` hors dev) et renvoie le jeton CSRF (aussi dans le cookie lisible `ph_csrf`) ; 5 échecs en 15 minutes par adresse et par client : `429` |
| `GET` | `/v1/auth/captcha` | Réglages publics du contrôle anti-robot (Friendly Captcha) : clé du site et point d'accès ; clé nulle si le contrôle n'est pas actif (dev, tests, aperçus) |
| `POST` | `/v1/auth/logout` | Révoque la session courante |
| `POST` | `/v1/auth/magic-link` | Envoie un lien de connexion (comptes vérifiés seulement) ; répond toujours `202` ; au plus 3 demandes en 15 minutes par adresse |
| `POST` | `/v1/auth/magic-link/confirm` | Consomme le lien (15 minutes, usage unique) et ouvre une session, comme `/login` |
| `POST` | `/v1/auth/password-reset` | Demande de réinitialisation ; répond toujours `202` ; au plus 3 demandes en 15 minutes par adresse |
| `POST` | `/v1/auth/password-reset/confirm` | Nouveau mot de passe avec le jeton (1 heure, usage unique) ; ferme toutes les sessions et vaut vérification de l'adresse |
| `GET` | `/v1/me` | Utilisateur courant et ses espaces |
| `PATCH` | `/v1/me` | Nom, langue, fuseau horaire ; exception à la règle `If-Match` : le profil n'a pas de numéro de version, chacun ne modifie que le sien |

En recette et en production, `/signup`, `/magic-link` et `/password-reset` exigent `captcha_token`, le jeton du contrôle anti-robot (sinon `422 validation_failed` sur le champ `captcha_token`). Ces trois formulaires envoient un e-mail à une adresse saisie par un visiteur.

### 3.2 N0 - Espaces de travail

| Méthode | Route | Rôle | Rôle minimum |
|---|---|---|---|
| `GET` | `/v1/workspaces` | Espaces de l'utilisateur | |
| `POST` | `/v1/workspaces` | Crée un espace ; le créateur devient `owner` | |
| `GET` | `/v1/workspaces/{ws}` | Détail | `guest` |
| `PATCH` | `/v1/workspaces/{ws}` | Nom | `admin` |
| `GET` | `/members` | Membres | `member` |
| `PATCH` | `/members/{user_id}` | Change le rôle | `admin` (`owner` pour toucher un `owner`) |
| `DELETE` | `/members/{user_id}` | Retire un membre, ou quitte l'espace quand `user_id` est le sien ; refusé pour le dernier `owner` | `admin` (aucun pour se retirer soi-même) |
| `GET` | `/invitations` | Invitations en attente | `admin` |
| `POST` | `/invitations` | Invite par e-mail avec un rôle | `admin` |
| `DELETE` | `/invitations/{id}` | Révoque | `admin` |
| `POST` | `/v1/invitations/{token}/accept` | Accepte (utilisateur connecté) | |
| `GET` | `/v1/me/invitations` | Invitations en attente reçues par l'utilisateur connecté, tous espaces confondus (écran E02) | |
| `POST` | `/v1/me/invitations/{id}/accept` | Accepte une invitation reçue, sans le lien de l'e-mail (l'adresse du compte est confirmée) ; adressée à quelqu'un d'autre : `404` | |

Invitations : valables 7 jours, une seule en attente par adresse et par espace (une invitation expirée est close quand on réinvite l'adresse) ; au plus 50 envois par heure et par espace. Le lien envoyé (`/invitations/accept?token=...` côté application) n'est accepté que par l'utilisateur connecté dont l'adresse est celle de l'invitation (`403 forbidden` sinon) ; un utilisateur déjà membre garde son rôle. Expirée, révoquée ou déjà acceptée : `409 invitation_unavailable`.

Un espace inconnu et un espace dont l'utilisateur n'est pas membre donnent la même réponse, `404 not_found` : l'API ne révèle pas quels espaces existent. Un membre dont le rôle est insuffisant reçoit `403 forbidden`. Le `PATCH` d'un espace ou d'un membre exige `If-Match` avec la `version` lue (champ `version` de chaque membre dans `/members`).

### 3.3 N1 - Portefeuilles et projets

| Méthode | Route | Rôle |
|---|---|---|
| `GET`, `POST` | `/portfolios` | Liste, création |
| `PATCH` | `/portfolios/{id}` | Nom, description, position |
| `POST` | `/portfolios/{id}/archive` | Archive (refusé s'il contient des projets actifs) |
| `GET` | `/project-templates` | Types de projet disponibles |
| `GET`, `POST` | `/projects` | Liste (filtres `portfolio_id`, `status`), création à partir d'un type |
| `GET`, `PATCH` | `/projects/{key}` | Détail, modification (`If-Match`) |
| `POST` | `/projects/{key}/rename-key` | Nouvelle clé ; l'ancienne devient un alias |
| `POST` | `/projects/{key}/archive` | Passe le projet en lecture seule |
| `GET`, `POST` | `/projects/{key}/members` | Membres du projet |
| `GET`, `POST` | `/projects/{key}/repositories` | Dépôts reliés (saisie manuelle avant N4) |
| `DELETE` | `/projects/{key}/repositories/{id}` | Retire un dépôt |

### 3.4 N2 - Besoins, work items, workflow et lignée

**Besoins, briefs, décisions**

| Méthode | Route | Rôle |
|---|---|---|
| `GET`, `POST` | `/needs` | Liste (filtres `project`, `status`), création |
| `GET`, `PATCH` | `/needs/{id}` | Détail, modification |
| `GET`, `POST` | `/needs/{id}/briefs` | Versions ; `POST` crée la version suivante (les versions sont immuables) |
| `GET` | `/needs/{id}/briefs/{version}` | Une version |
| `GET`, `POST` | `/projects/{key}/decisions` | ADR du projet |
| `PATCH` | `/decisions/{id}` | Statut, remplacement |

**Work items**

| Méthode | Route | Rôle |
|---|---|---|
| `GET` | `/projects/{key}/work-items` | Liste ; filtres `type`, `status_id`, `status_category`, `parent`, `label`, `q` ; `?include=children_count` |
| `POST` | `/projects/{key}/work-items` | Création (numéro attribué par le serveur) |
| `GET` | `/work-items/{key}` | Détail avec critères, étiquettes, parent, origines |
| `PATCH` | `/work-items/{key}` | Titre, description, priorité, estimation, échéance, parent (`If-Match`) |
| `POST` | `/work-items/{key}/transitions` | Change de statut (transition déclarée uniquement) |
| `POST` | `/work-items/{key}/move` | Déplace dans le kanban : `{ "status_id", "after", "before" }` |
| `GET`, `POST` | `/work-items/{key}/relations` | Liens `bloque`, `relates`, `duplique` |
| `DELETE` | `/work-items/{key}/relations/{id}` | Retire un lien |
| `GET`, `POST` | `/work-items/{key}/origins` | Besoins ou décisions qui motivent le work item |
| `GET`, `POST` | `/work-items/{key}/criteria` | Critères d'acceptation |
| `PATCH`, `DELETE` | `/work-items/{key}/criteria/{id}` | Coche, modifie, retire un critère |
| `PUT` | `/work-items/{key}/labels` | Remplace les étiquettes |
| `GET` | `/work-items/{key}/timeline` | Chronologie : événements du journal concernant le work item |
| `GET` | `/work-items/{key}/lineage` | Lignée : `?direction=upstream|downstream|both&depth=3` |

**Workflow, étiquettes, vues**

| Méthode | Route | Rôle |
|---|---|---|
| `GET` | `/projects/{key}/workflow` | Statuts et transitions |
| `PUT` | `/projects/{key}/workflow` | Remplace statuts et transitions (`admin`) ; refusé si un statut utilisé disparaît sans statut de remplacement |
| `GET`, `POST` | `/labels` | Étiquettes de l'espace ou d'un projet |
| `GET`, `POST` | `/views` | Vues enregistrées |
| `PATCH`, `DELETE` | `/views/{id}` | Modification, suppression |

**Exemple : créer une tâche**

```http
POST /v1/workspaces/webtech/projects/PH/work-items
Idempotency-Key: 6f1c2a90-3b1e-4f7a-9d2e-1b8c0a7e5d44
Content-Type: application/json

{
  "type": "task",
  "title": "Export CSV des tâches",
  "parent": "PH-141",
  "priority": 3,
  "due_date": "2027-01-20",
  "criteria": [
    "L'export contient toutes les colonnes visibles de la vue",
    "Les caractères accentués sont correctement encodés"
  ],
  "origins": [{ "need_id": "0193f6c2-7a1d-7c3e-9a10-4b5e6f708192" }]
}
```

```http
HTTP/1.1 201 Created
Location: /v1/workspaces/webtech/work-items/PH-142
ETag: "1"

{
  "id": "0193f6d0-1e2f-7a3b-8c4d-5e6f7a8b9c0d",
  "key": "PH-142",
  "type": "task",
  "title": "Export CSV des tâches",
  "parent": { "key": "PH-141", "title": "Exporter les vues" },
  "status": { "id": "...", "name": "Créé", "category": "a_faire" },
  "priority": 3,
  "due_date": "2027-01-20",
  "version": 1,
  "created_at": "2027-01-12T09:14:00Z"
}
```

**Exemple : transition refusée**

```http
POST /v1/workspaces/webtech/work-items/PH-142/transitions
Content-Type: application/json

{ "to_status_id": "0193f6d0-...-deploy-prod" }
```

```http
HTTP/1.1 409 Conflict
Content-Type: application/problem+json

{
  "type": "https://projecthub.dev/errors/invalid_transition",
  "title": "Transition non autorisée",
  "status": 409,
  "code": "invalid_transition",
  "detail": "Le workflow du projet PH n'autorise pas le passage de « Créé » à « Déployé en prod ».",
  "allowed_to": [
    { "id": "...", "name": "Assigné" },
    { "id": "...", "name": "Abandonné" }
  ],
  "request_id": "req_01HZX..."
}
```

En N5, la même route peut répondre `409 missing_evidence` avec la liste des preuves manquantes.

### 3.5 N3 - Exécutants et assignations

| Méthode | Route | Rôle |
|---|---|---|
| `GET` | `/executors` | Liste ; filtres `kind`, `speciality`, `active` |
| `POST` | `/executors` | Crée un agent ou un orchestrateur (les humains sont créés avec leur appartenance) |
| `GET`, `PATCH` | `/executors/{id}` | Détail, modification du profil |
| `POST` | `/executors/{id}/deactivate` | Désactive ; ses assignations principales en cours restent à réattribuer |
| `GET` | `/executors/{id}/workload` | Tâches assignées et en cours |
| `GET` | `/models` | Catalogue des modèles |
| `GET`, `POST` | `/specialities` | Spécialités de base et propres à l'espace |
| `GET` | `/work-items/{key}/assignments` | Historique des assignations |
| `POST` | `/work-items/{key}/assignments` | Assigne : `{ "executor_id", "role", "reason" }` ; un nouveau principal termine le précédent dans la même transaction |
| `POST` | `/work-items/{key}/assignments/{id}/end` | Termine une assignation |
| `PUT` | `/work-items/{key}/requirements` | Spécialités requises |

## 4. Interfaces publiques des modules

Chaque module expose un fichier `api.py` : c'est le seul code qu'un autre module a le droit d'importer (règle vérifiée par import-linter). Les fonctions prennent et rendent des **objets de transfert** immuables (dataclasses gelées ou modèles Pydantic), jamais des entités du domaine ni des modèles SQLAlchemy.

### 4.1 Unité de travail

Les commandes s'exécutent dans une **unité de travail** fournie par le noyau partagé : une transaction PostgreSQL qui enregistre l'état et publie les événements (dans `events.event`) en un seul `COMMIT`.

```python
from projecthub.shared.uow import UnitOfWork

async def create_work_item(uow: UnitOfWork, cmd: CreateWorkItem) -> WorkItemDTO:
    async with uow:
        number = await uow.counters.next(cmd.project_id)      # verrouille le compteur
        item = WorkItem.create(number=number, **cmd.fields())  # invariants du domaine
        await uow.work_items.add(item)
        uow.publish(item.pull_events())                        # même transaction
        await uow.commit()
    return WorkItemDTO.from_entity(item)
```

### 4.2 Fonctions exposées

| Module | Fonction | Utilisée par |
|---|---|---|
| `identity` | `get_user(user_id) -> UserDTO` | `workspace`, `executors` |
| `workspace` | `get_membership(workspace_id, user_id) -> MembershipDTO | None` | Toutes les interfaces (autorisations) |
| `workspace` | `require_role(ctx, minimum_role) -> None` | Toutes les interfaces |
| `portfolio` | `resolve_project_key(workspace_id, key) -> ProjectRef` | `planning`, interfaces |
| `portfolio` | `get_project(project_id) -> ProjectDTO` | `planning`, `executors` |
| `portfolio` | `assert_writable(project_id) -> None` | `planning` (projet archivé) |
| `planning` | `resolve_work_item_key(workspace_id, "PH-142") -> WorkItemRef` | `executors`, `integrations`, `agent_gateway` |
| `planning` | `get_work_item(work_item_id) -> WorkItemDTO` | `executors`, `delivery`, `agent_gateway` |
| `planning` | `request_transition(work_item_id, target, cause) -> TransitionResult` | `integrations` (N4), `delivery` (N5) |
| `planning` | `list_blockers(work_item_id) -> list[WorkItemRef]` | `orchestration` (N8) |
| `executors` | `executor_for_user(workspace_id, user_id) -> ExecutorRef` | Interfaces, `delivery` |
| `executors` | `get_executor(executor_id) -> ExecutorDTO` | `delivery`, `agent_gateway` |
| `executors` | `active_principal(work_item_id) -> ExecutorRef | None` | `delivery`, `agent_gateway` |
| `lineage` | `traverse(node, direction, depth) -> LineageGraph` | Interfaces, `analytics` |

`request_transition` prend une cible (`target`) qui peut être un statut précis ou une catégorie canonique (`en_revue`) : un adaptateur ne connaît pas les statuts propres à chaque projet, il demande « passer en revue », et `planning` choisit le statut du workflow qui correspond.

### 4.3 Abonnement aux événements

```python
from projecthub.shared.events import subscribe

@subscribe(consumer="lineage", event_types=["work_item.created", "relation.added", "work_item.assigned"])
async def project_lineage(event: EventEnvelope, uow: UnitOfWork) -> None:
    ...  # idempotent : un même event.id peut arriver deux fois
```

## 5. Événements de domaine

### 5.1 Enveloppe

Tous les événements partagent la même enveloppe, qui correspond à une ligne de `events.event` (voir ProjectHub-modelisation.md, section 7) :

```json
{
  "id": "0193f6d0-2b3c-7d4e-8f50-61728394a5b6",
  "event_type": "work_item.status_changed",
  "schema_version": 1,
  "workspace_id": "0193f6c0-...",
  "aggregate_type": "work_item",
  "aggregate_id": "0193f6d0-1e2f-7a3b-8c4d-5e6f7a8b9c0d",
  "aggregate_version": 8,
  "actor": { "type": "user", "id": "0193f6b1-..." },
  "occurred_at": "2027-01-12T10:02:11Z",
  "correlation_id": "0193f6d0-...",
  "causation_id": null,
  "payload": {
    "key": "PH-142",
    "from": { "status_id": "...", "name": "Créé", "category": "a_faire" },
    "to": { "status_id": "...", "name": "Assigné", "category": "a_faire" },
    "cause": "manuel"
  }
}
```

### 5.2 Règles

1. **Nom** : `<aggregate>.<past_participle>`, en anglais et en minuscules : `work_item.created`, `member.role_changed` (décision du 23 décembre 2026 : noms d'événements et d'outils MCP en anglais, comme les identifiants techniques).
2. **Contenu** : les identifiants, et pour une modification l'état avant et après des seuls champs changés. Pas d'objet complet, aucun secret, pas de mot de passe ni de jeton.
3. **Livraison** : au moins une fois ; chaque consommateur est idempotent (il reconnaît un `id` déjà traité).
4. **Ordre** : garanti par agrégat grâce à `aggregate_version`, pas entre agrégats.
5. **Schéma** : un schéma JSON par type et par version dans `docs/events/<event_type>.v<n>.json`, vérifié en CI à la publication.
6. **Évolution** : ajouter un champ facultatif ne change pas la version ; retirer ou renommer un champ crée une version suivante, et les deux versions coexistent le temps que les consommateurs suivent.

### 5.3 Catalogue de N0 à N3

| Niveau | Événement | Agrégat | Contenu principal | Consommateurs |
|---|---|---|---|---|
| N0 | `user.signed_up` | user | `user_id`, `email` | notifications |
| N0 | `user.email_verified` | user | `user_id` | |
| N0 | `workspace.created` | workspace | `workspace_id`, `name`, `slug` | lineage |
| N0 | `member.added` | workspace | `user_id`, `role`, `via_invitation` | executors (exécutant humain), lineage |
| N0 | `member.role_changed` | workspace | `user_id`, `from`, `to` | |
| N0 | `member.removed` | workspace | `user_id` | executors |
| N0 | `invitation.sent` | workspace | `invitation_id`, `email`, `role` | notifications |
| N0 | `invitation.accepted` | workspace | `invitation_id`, `user_id` | |
| N0 | `invitation.revoked` | workspace | `invitation_id` | |
| N1 | `portfolio.created` | portfolio | `portfolio_id`, `name`, `kind` | lineage |
| N1 | `portfolio.archived` | portfolio | `portfolio_id` | |
| N1 | `project.created` | project | `project_id`, `portfolio_id`, `key`, `template_id` | planning (workflow, compteur), lineage |
| N1 | `project.updated` | project | champs changés, avant et après | lineage (libellé) |
| N1 | `project.key_renamed` | project | `from`, `to` | lineage (libellés) |
| N1 | `project.archived` | project | `project_id` | |
| N1 | `repository.linked` | project | `repository_id`, `provider`, `full_name` | lineage |
| N1 | `repository.unlinked` | project | `repository_id` | lineage |
| N2 | `need.created` | need | `need_id`, `project_id`, `title`, `source` | lineage |
| N2 | `need.status_changed` | need | `from`, `to` | |
| N2 | `brief.version_created` | need | `brief_id`, `version` | lineage (`formalise`) |
| N2 | `decision.recorded` | decision | `decision_id`, `number`, `status` | lineage |
| N2 | `work_item.created` | work_item | `key`, `type`, `title`, `parent_id`, `status` | lineage (`decoupe_en`) |
| N2 | `work_item.updated` | work_item | champs changés, avant et après | lineage (libellé) |
| N2 | `work_item.status_changed` | work_item | `from`, `to`, `cause` (`manuel`, `evenement_code`, `regle`) | lineage, notifications (N5), analytics (N9) |
| N2 | `work_item.moved` | work_item | `status_id`, `rank` | (aucun : ordre d'affichage) |
| N2 | `work_item.parent_changed` | work_item | `from`, `to` | lineage |
| N2 | `work_item.origin_added` | work_item | `need_id` ou `decision_id` | lineage (`motive`) |
| N2 | `relation.added` | work_item | `relation_id`, `type`, `to_id` | lineage (`bloque`) |
| N2 | `relation.removed` | work_item | `relation_id` | lineage (lien retiré) |
| N2 | `criterion.added`, `criterion.checked` | work_item | `criterion_id`, `is_met` | |
| N2 | `workflow.updated` | workflow | statuts et transitions avant et après | |
| N3 | `executor.created` | executor | `executor_id`, `kind`, `tool`, `responsible_executor_id` | lineage (`pour_le_compte_de`) |
| N3 | `executor.deactivated` | executor | `executor_id` | notifications (N5) |
| N3 | `agent.profile_updated` | executor | champs changés, avant et après | |
| N3 | `work_item.assigned` | work_item | `assignment_id`, `executor_id`, `role`, `reason` | lineage (`assigne_a`), notifications (N5) |
| N3 | `assignment.ended` | work_item | `assignment_id`, `ended_at` | lineage |
| N3 | `requirement.added` | work_item | `speciality_id` | |

Les assignations sont publiées sur l'agrégat `work_item` (et non `assignment`) pour que la chronologie d'une tâche les contienne dans l'ordre, avec la même numérotation de versions que ses autres changements.

## 6. Webhooks entrants (N4)

Esquisse, à détailler au niveau N4.

| Sujet | Contrat |
|---|---|
| Route | `POST /v1/webhooks/{provider}/{connection_id}` |
| Réponse | `202 Accepted` dès l'événement stocké en bronze ; `401` si la signature est invalide (rien n'est stocké) |
| Idempotence | Identifiant de livraison fourni par la plateforme quand il existe, sinon empreinte du contenu |
| GitHub | Signature HMAC de l'en-tête `X-Hub-Signature-256` ; événements suivis : `installation`, `issues`, `create`, `delete`, `push`, `pull_request`, `pull_request_review`, `workflow_run`, `deployment_status` |
| Azure DevOps (N7) | Service hooks ; authentification par secret partagé ; événements de work items, de push, de pull requests et de builds |
| GitLab (N7) | Jeton secret de webhook ; événements d'issues, de push, de merge requests, de pipelines et de déploiements |

Le traitement qui suit (normalisation, résolution des liens, transitions) est décrit dans ProjectHub-tracabilite.md, section 5, et ProjectHub-architecture.md, section 5.3.

## 7. Serveur MCP (N6)

Esquisse, à détailler au niveau N6 (ADR-022 et ADR-023).

| Sujet | Contrat |
|---|---|
| Transport | HTTP diffusé en continu (*streamable HTTP*) sur `https://mcp.<domaine>` ; client local stdio à étudier (question ouverte de l'architecture) |
| Authentification | `Authorization: Bearer <jeton d'agent>` ; le jeton désigne un exécutant et limite les projets et les actions |
| Ressources | `projecthub://conventions` (branches, commits, PR) ; `projecthub://tasks/{key}/context` |
| Langue | Noms d'outils et de paramètres en anglais (décision du 23 décembre 2026) ; descriptions des outils en anglais aussi, pour tous les agents |

| Outil | Entrée | Sortie |
|---|---|---|
| `list_my_tasks` | `status_category` facultatif | Liste de `{ key, title, status, priority, due_date }` |
| `get_task_context` | `key` | Objectif, brief, critères, conventions, preuves attendues, dépôt et branche de base |
| `start_run` | `key`, `model`, `idempotency_key` | `{ run_id }` |
| `update_run` | `run_id`, `summary` | `{ ok }` |
| `finish_run` | `run_id`, `status`, `cost`, `log` | `{ ok }` |
| `attach_evidence` | `run_id` ou `key`, `type`, contenu ou URL | `{ evidence_id, sha256 }` |
| `link_artifact` | `run_id`, `kind` (`branch`, `commit`, `merge_request`), référence | `{ link_id }` |
| `request_validation` | `key`, `gate`, `message` | `{ validation_id }` |

Les outils appellent les mêmes interfaces publiques que l'API REST : aucune règle métier n'est propre au serveur MCP.

## 8. Erreurs

Toutes les erreurs suivent le format `application/problem+json` (RFC 9457), avec en plus un `code` stable, le `request_id` et, selon le cas, des champs de détail (`errors` pour la validation, `allowed_to` pour une transition, `current_version` pour un conflit).

Pour la validation, `errors` est une liste `{ field, message }` : `field` est le nom du champ du corps de la requête (`email`, `password`, `name`...), pour que l'interface affiche le message à côté du bon champ ; `message` est en français. Les erreurs de forme détectées par le framework gardent aussi `loc`, `msg` et `type` d'origine, utiles au débogage.

| Code | HTTP | Quand | Niveau |
|---|---|---|---|
| `validation_failed` | 422 | Corps ou paramètres invalides ; détail par champ dans `errors` | N0 |
| `unauthenticated` | 401 | Pas de session ou de jeton valide | N0 |
| `invalid_credentials` | 401 | Connexion refusée : adresse inconnue, mot de passe faux, compte non vérifié ou désactivé (un seul code, pour ne rien révéler) | N0 |
| `csrf_failed` | 403 | Requête qui modifie sans jeton CSRF valide dans `X-CSRF-Token` | N0 |
| `forbidden` | 403 | Rôle insuffisant, ou action interdite à un agent | N0 |
| `not_found` | 404 | Ressource absente, ou dans un espace dont l'utilisateur n'est pas membre (on ne révèle pas son existence) | N0 |
| `version_required` | 428 | `PATCH` sans `If-Match` | N0 |
| `version_conflict` | 412 | `If-Match` ne correspond plus à la version courante | N0 |
| `idempotency_conflict` | 409 | Même `Idempotency-Key` avec un corps différent | N0 |
| `last_owner` | 409 | Retrait ou rétrogradation du dernier propriétaire | N0 |
| `rate_limited` | 429 | Limite de débit dépassée | N0 |
| `captcha_unavailable` | 503 | Le service anti-robot ne répond pas : la demande est refusée, avec `Retry-After` | N0 |
| `database_unavailable` | 503 | Base de données injoignable (sonde `/readyz`, erreurs de connexion) | N0 |
| `invalid_token` | 400 | Jeton de vérification, de lien magique ou de réinitialisation inconnu, expiré ou déjà utilisé (un seul code pour ne pas aider à deviner) | N0 |
| `invitation_unavailable` | 409 | Invitation expirée, révoquée ou déjà acceptée | N0 |
| `slug_already_used` | 409 | Identifiant d'espace déjà pris | N0 |
| `already_member` | 409 | Invitation d'une adresse qui est déjà celle d'un membre | N0 |
| `invitation_pending` | 409 | Une invitation est déjà en attente pour cette adresse dans l'espace | N0 |
| `key_already_used` | 409 | Clé de projet déjà prise, y compris comme alias | N1 |
| `project_archived` | 409 | Modification d'un projet archivé | N1 |
| `invalid_transition` | 409 | Transition non déclarée dans le workflow | N2 |
| `invalid_hierarchy` | 409 | Parenté non autorisée entre types | N2 |
| `cycle_detected` | 409 | La hiérarchie ou les liens `bloque` formeraient un cycle | N2 |
| `executor_inactive` | 409 | Assignation à un exécutant désactivé | N3 |
| `missing_evidence` | 409 | Preuves exigées absentes pour la transition ; liste dans `missing` | N5 |
| `validation_required` | 409 | Point de validation humaine non franchi | N5 |

## 9. Versionnement

| Contrat | Règle |
|---|---|
| API REST | Version majeure dans l'URL (`/v1`). Dans une version : seulement des ajouts (champ, route, valeur facultative). Une rupture crée `/v2`, et `/v1` reste servie au moins six mois, avec les en-têtes `Deprecation` et `Sunset` |
| Événements | `schema_version` par type ; règles de la section 5.2 |
| Serveur MCP | Ensemble d'outils versionné ; un outil n'est jamais modifié de façon incompatible, il est remplacé par un nouveau nom et l'ancien est annoncé comme déprécié |
| Interfaces des modules | Pas de versionnement : elles vivent dans le même dépôt et changent avec leurs appelants, dans le même commit |

## 10. Ordre d'apparition des contrats

| Niveau | Contrats |
|---|---|
| N0 | Conventions REST, routes `auth`, `me`, espaces, membres, invitations ; format des erreurs ; unité de travail et interfaces de `identity` et `workspace` |
| N1 | Routes portefeuilles, projets, dépôts ; interfaces de `portfolio` |
| N2 | Routes besoins, briefs, décisions, work items, workflow, vues, chronologie, lignée ; **enveloppe et catalogue des événements v1** ; abonnements |
| N3 | Routes exécutants, modèles, spécialités, assignations ; événements des exécutants |
| N4 | Webhooks entrants GitHub ; ports des adaptateurs et suite de tests de contrat ; `request_transition` par catégorie |
| N5 | Routes exécutions, preuves, politiques, validations ; erreurs `missing_evidence` et `validation_required` |
| N6 | Serveur MCP, jetons d'agent ; API publique ouverte aux agents |
| N7 | Webhooks entrants Azure DevOps et GitLab |
| N8 | Routes plans et orchestration |
| N9 | Routes de métriques et de conformité ; webhooks sortants si le besoin est confirmé |

## 11. ADR concernés

| ADR | Sujet | Section |
|---|---|---|
| ADR-005 | Clés de projet et alias : adressage par clé dans l'API | 2, 3.3 |
| ADR-007 | Journal et outbox : enveloppe des événements | 5 |
| ADR-008 | Catégories canoniques : `request_transition` par catégorie | 4.2 |
| ADR-009 | Ordre manuel : route `/move` | 3.4 |
| ADR-016 | Conventions de branches, commits et PR : ressource MCP `conventions` | 7 |
| ADR-022 | Serveur MCP : périmètre et versionnement | 7, 9 |
| ADR-023 | Autorisation des agents | 2, 7 |

## 12. Questions ouvertes

1. Les **valeurs** d'énumération restent en français (catégories `a_faire`, `en_cours`, types de liens `bloque`, `decoupe_en`, provenance `declare`, cause `manuel`) : les passer aussi en anglais avant la première migration, pour que tout ce qui est stocké ou échangé soit dans une seule langue ?
2. Faut-il une route d'actions groupées (déplacer ou réassigner plusieurs work items à la fois) dès N2, ou attendre le besoin ?
3. La chronologie d'un work item doit-elle inclure les événements des objets liés (commits, PR à partir de N4), ou seulement les siens ?
4. Le domaine public de l'API (`projecthub.dev` dans les exemples) reste à choisir.
