# ProjectHub - Modélisation des données

> Le modèle de données de ProjectHub : tables, relations, contraintes et mécanismes qui garantissent les invariants. Détaillé de N0 à N3, esquissé pour N4 et N5.
> Document vivant, construit avec la méthode WebTech Forge (WebTech Solutions).
> Documents liés : ProjectHub-vision.md, ProjectHub-tracabilite.md, ProjectHub-feuille-de-route.md, ProjectHub-architecture.md, ProjectHub-interfaces.md, ProjectHub-ecrans.md.

---

## Comment lire ce document

- La **section 1** fixe les décisions et conventions communes à toutes les tables.
- La **section 2** donne la vue d'ensemble des schémas et du nombre de tables.
- Les **sections 3 à 9** décrivent chaque schéma : diagramme, tables, colonnes, contraintes.
- La **section 10** relie chaque invariant de la feuille de route au mécanisme qui le garantit.
- La **section 11** donne les extraits de DDL des mécanismes les plus délicats.
- La **section 12** esquisse les tables de N4 et N5.
- Les **sections 13 et 14** listent les ADR concernés et les questions ouvertes.

**Règle de vérité** : ce document décrit l'intention. Dès que les migrations Alembic existent, elles font foi, et ce document est mis à jour dans le même commit.

## Sommaire

1. Décisions et conventions
2. Vue d'ensemble
3. Schéma `identity` (N0)
4. Schéma `workspace` (N0)
5. Schéma `portfolio` (N1)
6. Schéma `planning` (N2)
7. Schéma `events` : journal et outbox (N2)
8. Schéma `lineage` : la projection (N2)
9. Schéma `executors` (N3)
10. Invariants et mécanismes
11. Extraits de DDL
12. Esquisse de N4 et N5
13. ADR concernés
14. Questions ouvertes

---

## 1. Décisions et conventions

### 1.1 Décisions validées le 19 décembre 2026

| ADR | Décision | Conséquence sur le modèle |
|---|---|---|
| ADR-007 | **État courant + journal**, pas d'event sourcing complet | Les tables métier portent l'état courant ; le journal `events.event` garde tout l'historique et peut être rejoué pour vérifier l'état |
| ADR-002 | **Filtre applicatif par espace de travail en N0**, Row-Level Security prévue plus tard | Toute table d'un espace porte `workspace_id`, indexé ; le filtre est appliqué par la couche d'accès aux données. La RLS pourra s'ajouter sans changer le schéma |

### 1.2 Décision de modélisation : qui possède les relations

**Chaque relation a un module propriétaire, et la lignée en est la projection unifiée.**

| Lien de lignée | Module propriétaire | Où il est stocké |
|---|---|---|
| `formalise` (brief vers besoin) | `planning` | `brief.need_id` |
| `motive` (besoin ou décision vers work item) | `planning` | `work_item_origin` |
| `decoupe_en` (parent vers enfant) | `planning` | `work_item.parent_id` |
| `bloque` | `planning` | `work_item_relation` |
| `assigne_a` | `executors` | `assignment` |
| `pour_le_compte_de` | `executors` | `agent_profile.responsible_executor_id` |
| `execute`, `delegue_a`, `a_produit` | `delivery` (N5) | `run` |
| `implemente`, `contient`, `revise`, `fusionne_dans`, `construit`, `deploie_sur` | `integrations` (N4) | `code_link` et tables du code |
| `atteste` | `delivery` (N5) | `evidence` |

Conséquences :

- les invariants d'une relation (par exemple « pas de cycle dans les liens `bloque` ») sont garantis par son module propriétaire ;
- le module `lineage` ne reçoit que des événements et construit `lineage.node` et `lineage.edge` ;
- la lignée peut être **entièrement reconstruite** en rejouant le journal : c'est un invariant testé.

### 1.3 Décision de modélisation : le journal est aussi l'outbox

L'architecture prévoyait une outbox et un journal. Le modèle les réunit en **une seule table**, `events.event`, possédée par le noyau partagé :

- un cas d'usage écrit l'état et son événement **dans la même transaction** ;
- chaque consommateur (lignée, notifications, transitions automatiques) note ce qu'il a traité dans `events.consumption` ;
- le journal est en ajout seul : aucune mise à jour, aucune suppression.

Le piège à éviter : lire le journal « à partir du dernier numéro de séquence traité ». Les numéros sont attribués à l'insertion, mais les transactions ne se terminent pas dans l'ordre : un événement de numéro 41 peut devenir visible après le 42, et serait sauté. D'où un suivi **par événement** et par consommateur, et non par position (section 11.4).

### 1.4 Conventions

| Sujet | Convention |
|---|---|
| Clés primaires | `id uuid`, UUID v7 générés par l'application (triables par date de création) |
| Schémas | Un schéma PostgreSQL par module ; les tables portent des noms au singulier (`work_item`) |
| Clés étrangères entre modules | Autorisées, mais uniquement vers la clé primaire d'une table d'un autre module, pour l'intégrité. Aucune requête d'un module ne lit les tables d'un autre |
| Énumérations | `text` + contrainte `CHECK`, plus simples à faire évoluer que les types `ENUM` de PostgreSQL |
| Dates | `timestamptz`, stockées en UTC ; `date` pour les échéances |
| Traçabilité des lignes | `created_at`, `updated_at`, et `created_by` quand c'est utile |
| Espace de travail | `workspace_id uuid NOT NULL` sur toute table qui appartient à un espace, en tête des index composites |
| Concurrence optimiste | Colonne `version int` sur toute ligne qu'un `PATCH` modifie (`workspace`, `membership` depuis N0 ; `project`, `work_item`...) : l'API la renvoie en `ETag` et exige `If-Match` |
| Textes longs | Markdown, en `text` |
| Suppression | Pas de suppression physique des objets métier : statut `archived` ou `abandonne`. Les liens retirés sont marqués (`retired_at`), jamais effacés |
| Extensions | `citext` (e-mails insensibles à la casse), `btree_gist` (contraintes d'exclusion) |

## 2. Vue d'ensemble

| Schéma | Module | Niveau | Tables |
|---|---|---|---|
| `identity` | identity | N0 | 3 |
| `workspace` | workspace | N0 | 3 |
| `portfolio` | portfolio | N1 | 6 |
| `planning` | planning | N2 | 15 |
| `events` | noyau partagé | N2 | 2 |
| `lineage` | lineage | N2 | 3 |
| `executors` | executors | N3 | 8 |
| `shared` | noyau partagé | N0 | 1 (`idempotency_key`, pour l'en-tête `Idempotency-Key`) |
| **Total N0 à N3** | | | **41** |

```mermaid
flowchart LR
    ID[identity] --> WS[workspace]
    WS --> PF[portfolio]
    PF --> PL[planning]
    PL --> EX[executors]
    WS --> EX
    EV[events : journal et outbox]
    LN[lineage : projection]
    PL -. événements .-> EV
    EX -. événements .-> EV
    PF -. événements .-> EV
    WS -. événements .-> EV
    EV -. consommé par .-> LN
```

Les flèches pleines indiquent les clés étrangères (vers le module référencé) ; les flèches pointillées, les événements.

## 3. Schéma `identity` (N0)

```mermaid
erDiagram
    USER ||--o{ SESSION : "ouvre"
    USER ||--o{ ONE_TIME_TOKEN : "reçoit"

    USER {
        uuid id PK
        citext email UK
        text display_name
        text password_hash
        timestamptz email_verified_at
        text locale
        text timezone
        bool is_active
        timestamptz last_login_at
        timestamptz created_at
        timestamptz updated_at
    }
    SESSION {
        uuid id PK
        uuid user_id FK
        text token_hash UK
        timestamptz created_at
        timestamptz expires_at
        timestamptz revoked_at
        text ip
        text user_agent
    }
    ONE_TIME_TOKEN {
        uuid id PK
        uuid user_id FK
        text purpose
        text token_hash UK
        timestamptz expires_at
        timestamptz used_at
    }
```

| Table | Rôle | Contraintes notables |
|---|---|---|
| `user` | Compte humain | `email` en `citext` unique ; `password_hash` nullable (connexion par lien magique possible) |
| `session` | Session de navigateur | Seule l'empreinte du jeton est stockée ; session valide si `revoked_at IS NULL AND expires_at > now()` |
| `one_time_token` | Jeton à usage unique | `purpose` IN (`verify_email`, `reset_password`, `magic_link`) ; refusé si `used_at` renseigné ou expiré |

Les agents n'ont pas de compte `user` : ils s'authentifient avec un jeton d'agent (N6, schéma `agent_gateway`).

## 4. Schéma `workspace` (N0)

```mermaid
erDiagram
    WORKSPACE ||--o{ MEMBERSHIP : "compte"
    WORKSPACE ||--o{ INVITATION : "émet"

    WORKSPACE {
        uuid id PK
        text name
        text slug UK
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
        int version
    }
    MEMBERSHIP {
        uuid id PK
        uuid workspace_id FK
        uuid user_id FK
        text role
        timestamptz joined_at
        int version
    }
    INVITATION {
        uuid id PK
        uuid workspace_id FK
        citext email
        text role
        uuid invited_by FK
        text token_hash UK
        timestamptz expires_at
        timestamptz accepted_at
        timestamptz revoked_at
    }
```

| Table | Rôle | Contraintes notables |
|---|---|---|
| `workspace` | Espace de travail | `slug` unique, utilisé dans les URL |
| `membership` | Appartenance d'un utilisateur | Unique (`workspace_id`, `user_id`) ; `role` IN (`owner`, `admin`, `member`, `guest`) ; au moins un `owner` par espace (section 11.1) |
| `invitation` | Invitation par e-mail | Une seule invitation en attente par (`workspace_id`, `email`) : index unique partiel `WHERE accepted_at IS NULL AND revoked_at IS NULL` |

## 5. Schéma `portfolio` (N1)

```mermaid
erDiagram
    PORTFOLIO ||--o{ PROJECT : "regroupe"
    PROJECT_TEMPLATE |o--o{ PROJECT : "initialise"
    PROJECT ||--|{ PROJECT_KEY : "est désigné par"
    PROJECT ||--o{ PROJECT_MEMBER : "a pour membres"
    PROJECT ||--o{ REPOSITORY : "est relié à"

    PORTFOLIO {
        uuid id PK
        uuid workspace_id FK
        text name
        text kind
        text description
        int position
        timestamptz archived_at
    }
    PROJECT_TEMPLATE {
        uuid id PK
        uuid workspace_id FK
        text kind
        text name
        jsonb workflow_template
        jsonb delivery_policy
        bool is_default
    }
    PROJECT {
        uuid id PK
        uuid workspace_id FK
        uuid portfolio_id FK
        uuid template_id FK
        text key
        text name
        text description
        text status
        text client_name
        date start_date
        date target_date
        int version
        timestamptz created_at
        timestamptz updated_at
    }
    PROJECT_KEY {
        uuid id PK
        uuid workspace_id FK
        text key
        uuid project_id FK
        bool is_current
        timestamptz created_at
    }
    PROJECT_MEMBER {
        uuid project_id PK
        uuid user_id PK
        text role
    }
    REPOSITORY {
        uuid id PK
        uuid workspace_id FK
        uuid project_id FK
        text provider
        text full_name
        text url
        text default_branch
    }
```

| Table | Rôle | Contraintes notables |
|---|---|---|
| `portfolio` | Regroupement par nature | `kind` IN (`personnel`, `ecole`, `client`, `rd`, `playground`, `entreprise`) |
| `project_template` | Type de projet : réglages par défaut | `workspace_id` nullable : `NULL` pour les modèles fournis par ProjectHub ; un seul `is_default` par (`workspace_id`, `kind`) |
| `project` | Projet | `status` IN (`active`, `paused`, `archived`) ; `key` reprend la clé courante (copie de lecture rapide) |
| `project_key` | Clé courante et alias | Unique (`workspace_id`, `key`) : une clé, même ancienne, ne peut pas être réutilisée ; un seul `is_current` par projet ; `key` respecte `^[A-Z][A-Z0-9]{1,9}$` |
| `project_member` | Rôle d'un membre sur un projet | `role` IN (`lead`, `contributor`, `viewer`) |
| `repository` | Dépôt Git relié | `provider` IN (`github`, `gitlab`, `azure_devops`, `other`) ; unique (`project_id`, `provider`, `full_name`) ; la connexion réelle arrive en N4 |

Le renommage d'une clé (`PH` devient `PHUB`) insère une nouvelle ligne `project_key` courante et passe l'ancienne en alias : `PH-142` reste résoluble.

## 6. Schéma `planning` (N2)

### 6.1 Diagramme

```mermaid
erDiagram
    NEED ||--o{ BRIEF : "est formalisé par"
    NEED ||--o{ WORK_ITEM_ORIGIN : "motive"
    DECISION ||--o{ WORK_ITEM_ORIGIN : "motive"
    WORK_ITEM ||--o{ WORK_ITEM_ORIGIN : "a pour origine"
    WORK_ITEM |o--o{ WORK_ITEM : "est parent de"
    WORK_ITEM ||--o{ WORK_ITEM_RELATION : "part de"
    WORK_ITEM ||--o{ ACCEPTANCE_CRITERION : "a pour critères"
    WORK_ITEM ||--o{ WORK_ITEM_LABEL : "porte"
    LABEL ||--o{ WORK_ITEM_LABEL : "est porté par"
    WORKFLOW ||--|{ STATUS : "définit"
    WORKFLOW ||--o{ TRANSITION : "autorise"
    STATUS ||--o{ WORK_ITEM : "qualifie"

    NEED {
        uuid id PK
        uuid workspace_id FK
        uuid project_id FK
        text title
        text description
        text source
        uuid requester_user_id FK
        text requester_name
        text status
        uuid created_by FK
        timestamptz created_at
    }
    BRIEF {
        uuid id PK
        uuid workspace_id FK
        uuid need_id FK
        int version
        text context
        text objective
        text constraints
        text success_criteria
        uuid created_by FK
        timestamptz created_at
    }
    DECISION {
        uuid id PK
        uuid workspace_id FK
        uuid project_id FK
        text number
        text title
        text status
        text adr_path
        text url
        uuid superseded_by_id FK
        timestamptz decided_at
    }
    WORK_ITEM {
        uuid id PK
        uuid workspace_id FK
        uuid project_id FK
        int number
        text type
        text title
        text description
        uuid parent_id FK
        uuid status_id FK
        smallint priority
        numeric estimate
        text estimate_unit
        date due_date
        text rank
        int version
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
        timestamptz closed_at
    }
    WORK_ITEM_ORIGIN {
        uuid id PK
        uuid work_item_id FK
        uuid need_id FK
        uuid decision_id FK
    }
    WORK_ITEM_RELATION {
        uuid id PK
        uuid workspace_id FK
        uuid from_id FK
        uuid to_id FK
        text type
        uuid created_by FK
        timestamptz created_at
    }
    ACCEPTANCE_CRITERION {
        uuid id PK
        uuid work_item_id FK
        int position
        text text
        bool is_met
        timestamptz met_at
    }
    LABEL {
        uuid id PK
        uuid workspace_id FK
        uuid project_id FK
        text name
        text color
    }
    WORK_ITEM_LABEL {
        uuid work_item_id PK
        uuid label_id PK
    }
    WORKFLOW {
        uuid id PK
        uuid workspace_id FK
        uuid project_id UK
        text name
    }
    STATUS {
        uuid id PK
        uuid workflow_id FK
        text name
        text category
        int position
        bool is_initial
    }
    TRANSITION {
        uuid id PK
        uuid workflow_id FK
        uuid from_status_id FK
        uuid to_status_id FK
    }
```

Trois tables ne figurent pas dans le diagramme pour le garder lisible : `work_item_counter`, `hierarchy_rule` et `saved_view` (section 6.2).

### 6.2 Tables

| Table | Rôle | Contraintes notables |
|---|---|---|
| `need` | Besoin exprimé | `source` IN (`client`, `idee`, `incident`, `interne`, `autre`) ; `status` IN (`ouvert`, `formalise`, `traite`, `abandonne`) ; `project_id` nullable (un besoin peut précéder le projet) |
| `brief` | Version d'un brief | **Immuable** : une nouvelle version est une nouvelle ligne ; unique (`need_id`, `version`). Chaque version est un nœud de lignée |
| `decision` | Référence à un ADR | `number` unique par projet (`ADR-012`) ; `status` IN (`proposee`, `acceptee`, `remplacee`, `rejetee`) |
| `work_item` | Epic, feature, story, bug ou tâche | `type` IN (`epic`, `feature`, `story`, `bug`, `task`) ; unique (`project_id`, `number`) ; `priority` entre 0 (aucune) et 4 (urgente) ; `rank` en `COLLATE "C"` pour l'ordre manuel |
| `work_item_counter` | Prochain numéro par projet | Clé primaire `project_id` ; verrouillé et incrémenté dans la transaction de création (section 11.2) |
| `work_item_origin` | Ce qui motive un work item | Exactement un de `need_id` ou `decision_id` renseigné (`CHECK`) |
| `work_item_relation` | Liens entre work items | `type` IN (`bloque`, `relates`, `duplique`) ; `from_id <> to_id` ; unique (`from_id`, `to_id`, `type`) ; pas de cycle pour `bloque` (section 11.3) |
| `acceptance_criterion` | Critère d'acceptation | Ordonné par `position` |
| `label`, `work_item_label` | Étiquettes | `project_id` nullable : étiquette commune à l'espace |
| `workflow` | Workflow d'un projet | Un seul par projet (`project_id` unique) |
| `status` | Statut configurable | `category` IN (`a_faire`, `en_cours`, `en_revue`, `en_livraison`, `livre`, `abandonne`) ; unique (`workflow_id`, `name`) ; un seul `is_initial` par workflow |
| `transition` | Passage autorisé | Unique (`workflow_id`, `from_status_id`, `to_status_id`) ; les deux statuts appartiennent au même workflow |
| `hierarchy_rule` | Parentés autorisées | Table de référence globale : (`parent_type`, `child_type`) |
| `saved_view` | Vue enregistrée | `layout` IN (`list`, `kanban`) ; `filters`, `sort` en `jsonb` ; `owner_user_id` nullable (vue partagée) |

### 6.3 Workflow et hiérarchie par défaut

| Statut par défaut | Catégorie |
|---|---|
| Créé (initial) | `a_faire` |
| Assigné | `a_faire` |
| En développement | `en_cours` |
| En revue | `en_revue` |
| Déployé en dev | `en_livraison` |
| Déployé en recette | `en_livraison` |
| Déployé en prod | `livre` |
| Abandonné | `abandonne` |

| Parent | Enfants autorisés |
|---|---|
| `epic` | `feature`, `story` |
| `feature` | `story`, `bug` |
| `story` | `task` |
| `bug` | `task` |
| `task` | aucun |

### 6.4 Pourquoi pas de clé lisible stockée

La clé `PH-142` n'est pas stockée : elle se calcule à partir de la clé courante du projet et du `number`. Si le projet change de clé, toutes ses tâches changent d'affichage, et l'ancienne clé reste résoluble grâce à `portfolio.project_key`.

## 7. Schéma `events` : journal et outbox (N2)

```mermaid
erDiagram
    EVENT ||--o{ CONSUMPTION : "est traité par"

    EVENT {
        bigint seq PK
        uuid id UK
        uuid workspace_id FK
        text event_type
        text aggregate_type
        uuid aggregate_id
        int aggregate_version
        text actor_type
        uuid actor_id
        timestamptz occurred_at
        timestamptz recorded_at
        jsonb payload
        uuid correlation_id
        uuid causation_id
        int schema_version
    }
    CONSUMPTION {
        text consumer PK
        uuid event_id PK
        timestamptz processed_at
        int attempts
        text last_error
    }
```

| Colonne | Rôle |
|---|---|
| `seq` | Ordre d'insertion global (affichage, tri) ; ne sert pas de curseur de lecture (section 1.3) |
| `aggregate_type`, `aggregate_id`, `aggregate_version` | L'objet concerné et sa version après l'événement ; unique (`aggregate_type`, `aggregate_id`, `aggregate_version`) garantit l'ordre par agrégat |
| `actor_type`, `actor_id` | Qui a agi : `user`, `executor` (N3+), `platform`, `system` |
| `correlation_id`, `causation_id` | Corrélation avec la requête ou le webhook d'origine, et l'événement qui a causé celui-ci |
| `schema_version` | Version du schéma JSON du `payload` (voir `docs/events/`) |

`consumption` liste, pour chaque consommateur (`lineage`, `notifications`, `auto_transitions`...), les événements traités ; un événement en échec garde son erreur et son nombre de tentatives.

## 8. Schéma `lineage` : la projection (N2)

```mermaid
erDiagram
    NODE ||--o{ EDGE : "est la source de"
    NODE ||--o{ EDGE : "est la cible de"
    EDGE_TYPE_DEF ||--o{ EDGE : "type"

    NODE {
        uuid id PK
        uuid workspace_id FK
        text node_type
        uuid object_id
        text label
        timestamptz created_at
    }
    EDGE {
        uuid id PK
        uuid workspace_id FK
        text edge_type FK
        uuid source_node_id FK
        uuid target_node_id FK
        text provenance
        text confidence
        timestamptz established_at
        uuid established_by_event_id
        timestamptz retired_at
    }
    EDGE_TYPE_DEF {
        text edge_type PK
        text source_node_types
        text target_node_types
        text upstream_end
    }
```

| Table | Rôle | Contraintes notables |
|---|---|---|
| `node` | Identité commune des objets de la lignée | Unique (`node_type`, `object_id`) ; `label` dénormalisé pour l'affichage (`PH-142 Export CSV`) |
| `edge` | Lien typé entre deux nœuds | `provenance` IN (`declare`, `api_agent`, `plateforme`, `trailer`, `mot_cle`, `convention_branche`, `inference`) ; `confidence` IN (`haute`, `moyenne`, `faible`) ; un seul lien actif par (`edge_type`, `source_node_id`, `target_node_id`) : index unique partiel `WHERE retired_at IS NULL` |
| `edge_type_def` | Catalogue des types de liens | Types de nœuds autorisés aux deux bouts ; `upstream_end` (`source` ou `target`) dit quel bout est en amont, ce qui simplifie les parcours récursifs |

Le sens « amont » rend les requêtes de lignée génériques : pour remonter d'un commit au besoin, on suit chaque lien vers son bout `upstream_end`, quel que soit son type.

## 9. Schéma `executors` (N3)

```mermaid
erDiagram
    EXECUTOR ||--o| HUMAN_PROFILE : "est un humain"
    EXECUTOR ||--o| AGENT_PROFILE : "est un agent"
    MODEL |o--o{ AGENT_PROFILE : "modèle par défaut"
    EXECUTOR ||--o{ EXECUTOR_SPECIALITY : "maîtrise"
    SPECIALITY ||--o{ EXECUTOR_SPECIALITY : "est maîtrisée par"
    SPECIALITY ||--o{ WORK_ITEM_REQUIREMENT : "est requise par"
    EXECUTOR ||--o{ ASSIGNMENT : "reçoit"

    EXECUTOR {
        uuid id PK
        uuid workspace_id FK
        text kind
        text display_name
        bool is_active
        timestamptz created_at
    }
    HUMAN_PROFILE {
        uuid executor_id PK
        uuid workspace_id FK
        uuid user_id FK
    }
    AGENT_PROFILE {
        uuid executor_id PK
        text tool
        text tool_version
        uuid default_model_id FK
        uuid responsible_executor_id FK
        text notes
    }
    MODEL {
        uuid id PK
        uuid workspace_id FK
        text provider
        text name
        text display_name
        bool is_active
    }
    SPECIALITY {
        uuid id PK
        uuid workspace_id FK
        text code
        text name
    }
    EXECUTOR_SPECIALITY {
        uuid executor_id PK
        uuid speciality_id PK
    }
    WORK_ITEM_REQUIREMENT {
        uuid work_item_id PK
        uuid speciality_id PK
    }
    ASSIGNMENT {
        uuid id PK
        uuid workspace_id FK
        uuid work_item_id FK
        uuid executor_id FK
        text role
        uuid assigned_by_user_id FK
        text reason
        timestamptz started_at
        timestamptz ended_at
    }
```

| Table | Rôle | Contraintes notables |
|---|---|---|
| `executor` | Exécutant, quel que soit son type | `kind` IN (`human`, `agent`, `orchestrator`) |
| `human_profile` | Lien vers un compte | Unique (`workspace_id`, `user_id`) |
| `agent_profile` | Agent ou orchestrateur | `tool` IN (`claude_code`, `codex`, `opencode`, `antigravity`, `copilot`, `other`) ; `responsible_executor_id NOT NULL`, et cet exécutant est un humain (section 11.6) |
| `model` | Catalogue des modèles | `workspace_id` nullable (`NULL` : catalogue fourni) ; unique (`provider`, `name`) par espace |
| `speciality` | Spécialités | Liste de base fournie (`conception`, `developpement`, `revue`, `tests`, `documentation`, `design`, `deploiement`), extensible par espace (proposition pour l'ADR-011) |
| `executor_speciality` | Spécialités d'un exécutant | |
| `work_item_requirement` | Spécialité requise par une tâche | Stockée dans `executors` pour que `planning` ne dépende pas de ce module |
| `assignment` | Assignation dans le temps | `role` IN (`principal`, `contributeur`) ; `ended_at > started_at` ; un seul principal actif par tâche et périodes sans chevauchement (section 11.5) |

Un exécutant humain est créé automatiquement pour chaque membre d'un espace, ce qui donne une seule notion d'« exécutant » à tous les modules suivants.

## 10. Invariants et mécanismes

Chaque invariant de la feuille de route est relié au mécanisme qui le garantit, au plus près des données.

| Niveau | Invariant | Mécanisme | Test |
|---|---|---|---|
| N0 | Un utilisateur n'accède jamais aux données d'un autre espace | Filtre par `workspace_id` dans la couche d'accès aux données (ADR-002) | Test d'isolation sur chaque route |
| N0 | Un espace a toujours au moins un propriétaire | Verrou sur les appartenances de l'espace, puis trigger de contrôle différé (section 11.1) | Retrait et rétrogradation du dernier `owner` refusés |
| N0 | E-mail unique, sans tenir compte de la casse | `citext` + index unique | Inscription de `A@x.fr` puis `a@x.fr` refusée |
| N0 | Invitation expirée ou déjà utilisée refusée | Contrôle dans le domaine sur `expires_at`, `accepted_at`, `revoked_at` | |
| N1 | Clé de projet unique dans l'espace, alias compris | Index unique (`workspace_id`, `key`) sur `project_key` | Réutilisation d'une ancienne clé refusée |
| N1 | Clé non modifiable une fois des work items créés (sauf alias) | Le renommage passe par une nouvelle ligne `project_key` | `PH-142` résolu après renommage |
| N1 | Un projet archivé est en lecture seule | Contrôle dans le domaine sur `project.status` | |
| N1 | Un dépôt une seule fois par projet | Index unique (`project_id`, `provider`, `full_name`) | |
| N2 | Numérotation sans doublon et sans trou | Compteur verrouillé par projet, incrémenté dans la transaction (section 11.2) | 50 créations concurrentes donnent 1 à 50 |
| N2 | Hiérarchie acyclique et parentés autorisées | `hierarchy_rule` + parcours récursif des ancêtres sous verrou (section 11.3) | Tentative de cycle refusée |
| N2 | Liens `bloque` sans cycle | Parcours récursif sous verrou avant insertion (section 11.3) | |
| N2 | Tout statut appartient à une catégorie canonique | `category NOT NULL` + `CHECK` | |
| N2 | Seules les transitions déclarées sont acceptées | Contrôle dans le domaine à partir de `transition` | Transition non déclarée refusée |
| N2 | Chaque changement produit exactement un événement | Écriture de l'état et de l'événement dans la même transaction ; unique (`aggregate_type`, `aggregate_id`, `aggregate_version`) | |
| N2 | Le journal ne se modifie jamais | Droits `INSERT` seulement + trigger qui refuse `UPDATE` et `DELETE` (section 11.4) | |
| N2 | Rejouer le journal redonne l'état courant | Projection de test rejouant `events.event` | Comparaison état rejoué et état courant |
| N2 | L'ordre du kanban reste stable | `rank` fractionnaire en `COLLATE "C"` ; seule la carte déplacée change | 1 000 déplacements aléatoires |
| N3 | Un seul exécutant principal actif par tâche | Index unique partiel sur `assignment` | |
| N3 | Périodes d'assignation principale sans chevauchement | Contrainte d'exclusion GiST (section 11.5) | |
| N3 | Tout agent a un humain responsable | `NOT NULL` + trigger sur le type de l'exécutant responsable (section 11.6) | |
| N3 | Un exécutant désactivé ne reçoit pas d'assignation | Contrôle dans le domaine sur `executor.is_active` | |

## 11. Extraits de DDL

Extraits indicatifs : les migrations Alembic feront foi.

### 11.1 Au moins un propriétaire par espace

```sql
CREATE OR REPLACE FUNCTION workspace.check_has_owner() RETURNS trigger AS $$
DECLARE
    ws uuid := COALESCE(OLD.workspace_id, NEW.workspace_id);
BEGIN
    IF EXISTS (SELECT 1 FROM workspace.workspace w WHERE w.id = ws)
       AND NOT EXISTS (
           SELECT 1 FROM workspace.membership m
           WHERE m.workspace_id = ws AND m.role = 'owner'
       ) THEN
        RAISE EXCEPTION 'workspace % must keep at least one owner', ws;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER membership_keeps_owner
    AFTER UPDATE OR DELETE ON workspace.membership
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION workspace.check_has_owner();
```

Le cas d'usage verrouille d'abord les appartenances de l'espace (`SELECT ... FOR UPDATE`), pour que deux retraits simultanés ne passent pas chacun de leur côté.

**Implémentation (migration 0006)** : la fonction verrouille en plus la ligne de l'espace (`SELECT ... FOR UPDATE`) avant de compter les propriétaires. Les contrôles concurrents sur un même espace s'exécutent donc l'un après l'autre, même si un cas d'usage oublie le verrou. Un second trigger, sur l'insertion d'un espace, impose qu'il ait un propriétaire dès sa création. L'erreur levée a le code SQL `check_violation` (contrainte `ck_workspace_has_owner`).

### 11.2 Numérotation sans doublon ni trou

```sql
CREATE TABLE planning.work_item_counter (
    project_id  uuid PRIMARY KEY REFERENCES portfolio.project(id),
    next_number int  NOT NULL DEFAULT 1 CHECK (next_number >= 1)
);

-- dans la transaction de création du work item
UPDATE planning.work_item_counter
SET next_number = next_number + 1
WHERE project_id = :project_id
RETURNING next_number - 1 AS number;
```

La ligne du compteur reste verrouillée jusqu'à la fin de la transaction : les créations concurrentes s'attendent, et si la transaction échoue, l'incrément est annulé avec elle. Pas de doublon, pas de trou. Un `MAX(number) + 1` ou une séquence PostgreSQL ne garantiraient pas les deux à la fois.

### 11.3 Pas de cycle dans la hiérarchie ni dans les liens `bloque`

```sql
-- avant d'ajouter "B bloque C" : C ne doit pas déjà bloquer B, directement ou non
WITH RECURSIVE downstream AS (
    SELECT to_id AS id FROM planning.work_item_relation
    WHERE from_id = :c AND type = 'bloque'
    UNION
    SELECT r.to_id FROM planning.work_item_relation r
    JOIN downstream d ON r.from_id = d.id
    WHERE r.type = 'bloque'
)
SELECT EXISTS (SELECT 1 FROM downstream WHERE id = :b) AS would_create_cycle;
```

Le contrôle se fait dans la transaction d'insertion, après un verrou consultatif sur le projet (`pg_advisory_xact_lock`), pour que deux insertions simultanées ne créent pas un cycle à elles deux. Même principe pour `parent_id`, en remontant les ancêtres.

### 11.4 Journal en ajout seul

```sql
CREATE TABLE events.event (
    seq               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id                uuid        NOT NULL UNIQUE,
    workspace_id      uuid        NOT NULL,
    event_type        text        NOT NULL,
    aggregate_type    text        NOT NULL,
    aggregate_id      uuid        NOT NULL,
    aggregate_version int         NOT NULL,
    actor_type        text        NOT NULL CHECK (actor_type IN ('user', 'executor', 'platform', 'system')),
    actor_id          uuid,
    occurred_at       timestamptz NOT NULL,
    recorded_at       timestamptz NOT NULL DEFAULT now(),
    payload           jsonb       NOT NULL,
    correlation_id    uuid,
    causation_id      uuid,
    schema_version    int         NOT NULL DEFAULT 1,
    UNIQUE (aggregate_type, aggregate_id, aggregate_version)
);

CREATE FUNCTION events.forbid_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'events.event is append-only';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER event_append_only
    BEFORE UPDATE OR DELETE ON events.event
    FOR EACH ROW EXECUTE FUNCTION events.forbid_change();

-- lecture par un consommateur : par événement non traité, jamais par position
SELECT e.*
FROM events.event e
WHERE NOT EXISTS (
    SELECT 1 FROM events.consumption c
    WHERE c.consumer = :consumer AND c.event_id = e.id AND c.processed_at IS NOT NULL
)
ORDER BY e.seq
LIMIT 100
FOR UPDATE OF e SKIP LOCKED;
```

En plus du trigger, le rôle PostgreSQL de l'application n'a que le droit `INSERT` et `SELECT` sur cette table.

### 11.5 Assignation principale unique et sans chevauchement

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE executors.assignment
    ADD CONSTRAINT assignment_period_valid
        CHECK (ended_at IS NULL OR ended_at > started_at),
    ADD CONSTRAINT assignment_principal_no_overlap
        EXCLUDE USING gist (
            work_item_id WITH =,
            tstzrange(started_at, COALESCE(ended_at, 'infinity')) WITH &&
        ) WHERE (role = 'principal');

CREATE UNIQUE INDEX assignment_one_active_principal
    ON executors.assignment (work_item_id)
    WHERE role = 'principal' AND ended_at IS NULL;
```

### 11.6 Un agent répond à un humain

```sql
CREATE FUNCTION executors.check_responsible_is_human() RETURNS trigger AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM executors.executor e
        WHERE e.id = NEW.responsible_executor_id AND e.kind = 'human'
    ) THEN
        RAISE EXCEPTION 'responsible executor must be human';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER agent_profile_responsible_human
    BEFORE INSERT OR UPDATE OF responsible_executor_id ON executors.agent_profile
    FOR EACH ROW EXECUTE FUNCTION executors.check_responsible_is_human();
```

## 12. Esquisse de N4 et N5

Ces tables seront détaillées à leur niveau ; elles sont listées ici pour vérifier que le modèle de N0 à N3 les accueille sans refonte.

### 12.1 Schéma `integrations` (N4, N7) et `bronze`

| Table | Rôle | Colonnes clés |
|---|---|---|
| `connection` | Installation sur une plateforme | `provider`, `installation_id`, `account`, jeton chiffré, `status` |
| `external_ref` | Équivalent d'un objet sur une plateforme | `node_type`, `object_id`, `provider`, `kind`, `external_id`, `url`, `sync_direction`, `synced_at` ; unique (`provider`, `kind`, `external_id`) |
| `bronze.raw_event` | Événement brut reçu | `provider`, `delivery_id` (unique), `event_name`, `headers`, `body`, `received_at`, `processed_at` |
| `branch` | Branche | `repository_id` vers `portfolio.repository`, `name`, `base_branch`, `head_sha`, `deleted_at` |
| `commit` | Commit | `repository_id`, `sha` (unique par dépôt), `message`, `author`, `trailers` (`jsonb`), `committed_at` |
| `merge_request` | PR ou MR | `repository_id`, `number`, `source_branch`, `target_branch`, `state`, `opened_at`, `merged_at`, `merge_sha` |
| `review` | Revue | `merge_request_id`, `reviewer`, `decision`, `submitted_at` |
| `pipeline_run` | Exécution de CI | `repository_id`, `sha`, `tool`, `status`, `started_at`, `finished_at` |
| `deployment` | Déploiement | `repository_id`, `environment`, `sha`, `status`, `deployed_at` |
| `code_link` | Lien entre un objet du code et un work item | `work_item_id`, `node_type`, `object_id`, `link_type`, `provenance`, `confidence`, `retired_at` |

### 12.2 Schéma `delivery` (N5)

| Table | Rôle | Colonnes clés |
|---|---|---|
| `run` | Exécution d'une tâche | `work_item_id`, `executor_id`, `tool`, `model_id`, `parent_run_id` (sous-agents, N8), `status`, `started_at`, `finished_at`, `summary`, `idempotency_key` |
| `run_cost` | Coût d'une exécution | `run_id`, `tokens_in`, `tokens_out`, `amount`, `currency`, `cost_source` (`mesure`, `estime`, `forfait`) |
| `run_log` | Journal d'exécution | `run_id`, `detail_level` (`transcription`, `resume`, `lien`), `storage_key` ou `url` |
| `evidence` | Preuve | `node_type`, `object_id` attesté, `evidence_type`, `storage_key`, `sha256`, `size`, `produced_by_executor_id`, `produced_at`, `supersedes_id` |
| `delivery_policy` | Politique de livraison | `project_id`, `version`, `document` (`jsonb`, issu du YAML), `active_from` |
| `validation` | Décision humaine | `work_item_id`, `gate`, `decided_by_executor_id` (humain), `decision`, `comment`, `decided_at` |

Ces tables s'appuient sur des choix déjà faits : `executor` (N3) pour qui agit, `work_item` (N2) pour ce qui est fait, `events.event` pour l'historique et `lineage.edge` pour les liens.

## 13. ADR concernés

| ADR | Sujet | Section |
|---|---|---|
| ADR-002 | Filtre applicatif par espace en N0, RLS plus tard (validé) | 1.1 |
| ADR-005 | Clés de projet, numérotation et alias | 5, 6.4, 11.2 |
| ADR-006 | Lignée dans PostgreSQL, table d'arêtes (D6) | 8 |
| ADR-007 | État courant + journal (validé) ; journal et outbox réunis | 1.1, 1.3, 7 |
| ADR-008 | Catégories canoniques et statuts configurables | 6.3 |
| ADR-009 | Ordre manuel par indexation fractionnaire | 6.2 |
| ADR-010 | Exécutant polymorphe : table commune et profils par type | 9 |
| ADR-011 | Catalogue des spécialités : base fournie, extensible par espace | 9 |

## 14. Questions ouvertes

1. Faut-il un nœud de lignée par version de brief (proposé ici), ou un seul nœud par besoin avec l'historique des versions ?
2. `project.key` dupliquée depuis `project_key` pour la lecture rapide : la garder, ou toujours passer par une jointure ?
3. Les vues enregistrées partagées doivent-elles avoir leurs propres droits, ou suivre ceux du projet ?
4. Faut-il archiver les vieilles lignes de `events.consumption` une fois tous les consommateurs passés, pour limiter son volume ?
5. Les profils d'agent sont-ils propres à un espace de travail (proposé ici), ou partageables entre espaces ?
