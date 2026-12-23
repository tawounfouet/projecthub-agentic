# ProjectHub - Architecture

> L'architecture technique de ProjectHub : acteurs, processus, modules, données, événements, sécurité et déploiement.
> Document vivant, construit avec la méthode WebTech Forge (WebTech Solutions).
> Documents liés : ProjectHub-vision.md, ProjectHub-tracabilite.md, ProjectHub-feuille-de-route.md, ProjectHub-modelisation.md, ProjectHub-interfaces.md, ProjectHub-ecrans.md.

---

## Comment lire ce document

- Les **sections 1 à 3** décrivent le système de l'extérieur vers l'intérieur, sur le modèle C4 : contexte, processus, modules.
- Les **sections 4 et 5** décrivent l'intérieur d'un module et la circulation des événements.
- Les **sections 6 à 8** couvrent les données, la sécurité et l'observabilité.
- Les **sections 9 à 11** couvrent le déploiement, l'arborescence du dépôt et l'évolution de l'architecture par niveau.

**Règle de vérité** : ce document décrit l'intention. Dès que le code existe, les règles d'architecture vérifiées en CI et les ADR font foi, et ce document est mis à jour dans le même commit.

## Sommaire

1. Contexte : ProjectHub et son environnement
2. Les processus : un code, quatre processus
3. Les modules du backend
4. L'intérieur d'un module : architecture hexagonale
5. Les événements : bus interne, outbox et journal
6. Les données
7. La sécurité
8. L'observabilité
9. Le déploiement
10. L'arborescence du dépôt
11. L'évolution de l'architecture par niveau
12. Les ADR concernés
13. Questions ouvertes

---

## 1. Contexte : ProjectHub et son environnement

```mermaid
flowchart LR
    H[Humains : Thomas, collaborateurs, clients]
    AG[Agents de code : Claude Code, Codex, OpenCode, Antigravity, Copilot]
    OR[Orchestrateur N8]

    PH((ProjectHub))

    GH[GitHub]
    ADO[Azure DevOps]
    GL[GitLab]
    RS[Resend]
    R2[Cloudflare R2]

    H -- interface web --> PH
    AG -- MCP et API --> PH
    OR -- MCP et API --> PH
    PH <-- webhooks et API --> GH
    PH <-- service hooks et API --> ADO
    PH <-- webhooks et API --> GL
    PH -- e-mails --> RS
    PH -- preuves et pièces jointes --> R2
```

| Acteur ou système | Relation avec ProjectHub | Niveau |
|---|---|---|
| Humains | Utilisent l'interface web : planifient, assignent, relisent, valident | N0 |
| Agents de code | Lisent leurs tâches et rendent compte par le serveur MCP et l'API | N6 |
| Orchestrateur | Découpe le travail, propose un plan, délègue aux agents | N8 |
| GitHub | Issues, branches, commits, PR, Actions, déploiements | N4 |
| Azure DevOps | Work items, Repos, Pipelines, service hooks | N7 |
| GitLab | Issues, merge requests, pipelines, environnements | N7 |
| Resend | E-mails transactionnels (invitations, notifications) | N0 |
| Cloudflare R2 | Stockage objet des preuves et pièces jointes | N5 |

ProjectHub n'héberge pas de code et n'exécute pas de CI : il suit, relie et prouve (voir le périmètre dans ProjectHub-vision.md).

## 2. Les processus : un code, quatre processus

Le backend est **un seul code Python**, déployé sous forme de **quatre processus** qui partagent les mêmes modules et la même base.

```mermaid
flowchart TB
    subgraph Clients
        WEB[Navigateur]
        AGT[Agents de code]
    end

    subgraph ProjectHub
        FE[Frontend React]
        API[Processus web : API REST v1 et webhooks]
        MCP[Processus MCP : serveur MCP]
        WK[Processus worker : tâches de fond]
        SC[Processus planificateur : tâches périodiques]
    end

    subgraph Données
        PG[(PostgreSQL)]
        OBJ[(Cloudflare R2)]
    end

    PLAT[GitHub, Azure DevOps, GitLab]

    WEB --> FE
    FE --> API
    AGT --> MCP
    MCP --> PG
    API --> PG
    WK --> PG
    SC --> PG
    API --> OBJ
    WK --> OBJ
    PLAT -- webhooks --> API
    WK -- API des plateformes --> PLAT
```

| Processus | Rôle | Démarre avec | Apparaît en |
|---|---|---|---|
| **web** | API REST v1 pour le frontend, réception des webhooks, téléversement des preuves | `uvicorn projecthub.entrypoints.web:app` | N0 (webhooks en N4) |
| **mcp** | Serveur MCP pour les agents : outils, ressources, contexte de tâche | `projecthub-mcp` | N6 |
| **worker** | Traitement des événements bronze, outbox, synchronisation vers les plateformes, envoi des e-mails | `projecthub-worker` | N4 |
| **scheduler** | Tâches périodiques : réconciliation, rafraîchissement de la couche gold, purges | `projecthub-scheduler` | N4 |

Pourquoi séparer les processus alors que le code est commun :

- un pic de webhooks ou une réconciliation longue ne ralentit pas l'interface ;
- le serveur MCP a son propre cycle de vie, ses propres limites de débit et ses propres jetons ;
- chaque processus se met à l'échelle et redémarre indépendamment.

Pourquoi garder un seul code : un seul modèle, une seule migration de base, des règles d'architecture vérifiées partout, et pas de contrats réseau internes à maintenir tant qu'un découpage en services n'est pas justifié.

### 2.1 La file de tâches de fond (ADR-015)

| Option | Pour | Contre |
|---|---|---|
| **File dans PostgreSQL** (par exemple Procrastinate, ou `SELECT ... FOR UPDATE SKIP LOCKED`) | Pas de nouvelle brique ; transactionnelle avec les données ; cohérente avec D6 | Débit plus faible qu'un broker dédié |
| Redis avec arq, RQ ou Dramatiq | Rapide, simple | Une brique de plus à exploiter et sauvegarder |
| Celery avec Redis ou RabbitMQ | Très complet | Lourd pour le besoin |

**Proposition** : une file dans PostgreSQL. Les volumes de ProjectHub restent modestes, et une tâche peut être créée dans la même transaction que les données qui la justifient. À confirmer dans l'ADR-015 (N4).

## 3. Les modules du backend

### 3.1 Vue d'ensemble

```mermaid
flowchart TB
    subgraph Interfaces
        REST[API REST v1]
        WH[Webhooks entrants]
        MCPS[Serveur MCP]
        JOBS[Tâches de fond]
    end

    subgraph Modules
        ID[identity]
        WS[workspace]
        PF[portfolio]
        PL[planning]
        LN[lineage]
        EX[executors]
        IN[integrations]
        DL[delivery]
        NT[notifications]
        AGW[agent_gateway]
        ORC[orchestration]
        AN[analytics]
    end

    subgraph Noyau
        SK[Noyau partagé]
        BUS[Bus d'événements et outbox]
        DB[Accès aux données]
        PORTS[Ports des adaptateurs]
    end

    Interfaces --> Modules
    Modules --> Noyau
```

| Module | Responsabilité | Principales primitives | Niveau |
|---|---|---|---|
| `identity` | Comptes et authentification | Utilisateur, session, jeton | N0 |
| `workspace` | Espaces de travail et droits | Espace, appartenance, rôle, invitation | N0 |
| `portfolio` | Classement des projets | Portefeuille, type de projet, projet, dépôt | N1 |
| `planning` | Découpage et suivi du travail | Besoin, brief, décision, work item, statut, transition, vue | N2 |
| `lineage` | Mémoire du système | Nœud, lien, événement du journal, requêtes de lignée | N2 |
| `executors` | Qui fait le travail | Exécutant, profil d'agent, modèle, spécialité, assignation | N3 |
| `integrations` | Branchement aux plateformes | Connexion, référence externe, événement bronze, objets canoniques du code, résolution des liens | N4, N7 |
| `delivery` | Exécutions et preuves | Exécution, coût, journal d'exécution, preuve, politique, validation | N5 |
| `notifications` | Prévenir les humains | E-mail, alerte dans l'interface, préférences | N5 |
| `agent_gateway` | Accès des agents | Jeton d'agent, contexte de tâche, outils MCP | N6 |
| `orchestration` | Travail multi-agents | Plan, sous-exécution, file, lanceur, budget | N8 |
| `analytics` | Pilotage | Vues gold, métriques, conformité | N9 |

### 3.2 Les règles entre modules

1. **Interface publique uniquement.** Chaque module expose un fichier `api.py` (fonctions et objets de transfert). Les autres modules n'importent que ce fichier, jamais son domaine ni son infrastructure.
2. **Pas d'accès aux tables d'un autre module.** Chaque module possède son schéma PostgreSQL ; les jointures entre modules passent par l'interface publique ou par des vues de lecture dédiées (couche gold).
3. **Événements pour les réactions.** Quand un module doit réagir à ce qui se passe ailleurs (le module `lineage` qui enregistre tout, `notifications` qui prévient), il s'abonne aux événements plutôt que d'être appelé.
4. **Dépendances orientées.** Les dépendances directes vont des modules de haut niveau vers les modules de base, jamais l'inverse :

```mermaid
flowchart LR
    ORC[orchestration] --> AGW[agent_gateway]
    AGW --> DL[delivery]
    ORC --> DL
    DL --> EX[executors]
    DL --> PL[planning]
    IN[integrations] --> PL
    EX --> WS[workspace]
    PL --> PF[portfolio]
    PF --> WS
    WS --> ID[identity]
    LN[lineage] -. abonné aux événements .-> PL
    AN[analytics] -. lit les vues .-> LN
```

5. **Règles vérifiées en CI** avec import-linter : un module ne peut importer que l'`api.py` d'un autre, le cœur n'importe aucun adaptateur, et aucun cycle de dépendance n'est accepté.

## 4. L'intérieur d'un module : architecture hexagonale

Chaque module suit la même structure en quatre couches :

```
planning/
├── api.py              # interface publique du module (seul point d'entrée pour les autres)
├── domain/             # entités, objets valeur, invariants, événements de domaine
│   ├── work_item.py
│   ├── workflow.py
│   └── events.py
├── application/        # cas d'usage (commandes et requêtes), ports
│   ├── commands.py
│   ├── queries.py
│   └── ports.py
├── infrastructure/     # adaptateurs : dépôts SQLAlchemy, clients externes
│   ├── models.py
│   └── repositories.py
└── interface/          # routeurs FastAPI, outils MCP, gestionnaires d'événements
    ├── routes.py
    └── handlers.py
```

| Couche | Contient | Dépend de |
|---|---|---|
| `domain` | Règles métier pures, sans framework ni base de données | Rien (noyau partagé seulement) |
| `application` | Cas d'usage : charger, appliquer une règle du domaine, enregistrer, publier les événements | `domain`, ports |
| `infrastructure` | Implémentations des ports : SQLAlchemy, clients HTTP | `application`, `domain` |
| `interface` | Traduction HTTP, MCP ou événement vers un cas d'usage | `application` |

Les invariants de la feuille de route (par exemple « la hiérarchie est acyclique ») vivent dans `domain` et se testent sans base de données ; les invariants qui dépendent de la concurrence (numérotation sans doublon) se testent dans `infrastructure`, contre un vrai PostgreSQL.

### 4.1 Le module `integrations` : ports et adaptateurs

C'est le module où l'architecture hexagonale est la plus visible (voir ProjectHub-tracabilite.md, section 4) :

```
integrations/
├── api.py
├── domain/             # modèle canonique du code : branche, commit, PR, revue, pipeline, déploiement
├── application/
│   ├── ports.py        # WorkTrackingPort, CodeReviewPort, DeliveryPort, InboundEventsPort
│   ├── ingest.py       # bronze vers silver
│   ├── link_resolver.py
│   └── sync.py         # synchronisation sortante selon les sources de vérité (D1)
├── adapters/
│   ├── github/
│   ├── azure_devops/
│   └── gitlab/
└── tests/
    └── contract/       # suite de tests de contrat commune aux trois adaptateurs
```

## 5. Les événements : bus interne, outbox et journal

### 5.1 Le principe

Chaque cas d'usage qui change l'état produit un ou plusieurs **événements de domaine** (`work_item.status_changed`, `run.finished`...). Ces événements servent à trois choses :

1. alimenter le **journal immuable** du module `lineage` ;
2. déclencher les **réactions** des autres modules (lignée, notifications, transitions automatiques) ;
3. plus tard, alimenter les **webhooks sortants** vers d'autres outils.

### 5.2 L'outbox transactionnelle

Le piège classique : l'état est enregistré, puis le processus s'arrête avant que l'événement soit publié. L'état et l'historique divergent. L'outbox l'évite :

```mermaid
sequenceDiagram
    participant UC as Cas d'usage
    participant DB as PostgreSQL
    participant WK as Worker
    participant LN as lineage
    participant NT as notifications

    UC->>DB: BEGIN
    UC->>DB: Met à jour le work item
    UC->>DB: Insère l'événement dans outbox
    UC->>DB: COMMIT
    WK->>DB: Lit les événements non traités (SKIP LOCKED)
    WK->>LN: Enregistre dans le journal et met à jour la lignée
    WK->>NT: Déclenche les notifications
    WK->>DB: Marque l'événement comme traité
```

- L'état et l'événement sont écrits **dans la même transaction** : les deux existent, ou aucun.
- Le worker traite les événements **au moins une fois** : chaque gestionnaire est donc **idempotent** (il reconnaît un événement déjà traité par son identifiant).
- L'ordre est garanti **par agrégat** (par work item, par exécution), pas globalement.

**Décision validée le 19 décembre 2026 (ADR-007) : état courant + journal**, pas d'event sourcing complet. L'état courant est stocké normalement, le journal est complet et rejouable, et un test vérifie que rejouer le journal redonne l'état courant (invariant de N2).

**Précision apportée par la modélisation** : l'outbox et le journal sont une seule et même table, `events.event`, possédée par le noyau partagé ; chaque consommateur suit ce qu'il a traité événement par événement (voir ProjectHub-modelisation.md, sections 1.3 et 7).

### 5.3 Le flux d'un webhook

```mermaid
sequenceDiagram
    participant GH as GitHub
    participant WEB as Processus web
    participant BR as Bronze
    participant WK as Worker
    participant IN as integrations
    participant PL as planning
    participant DL as delivery
    participant LN as lineage

    GH->>WEB: Webhook pull_request opened
    WEB->>WEB: Vérifie la signature
    WEB->>BR: Stocke l'événement brut (idempotence par identifiant de livraison)
    WEB-->>GH: 202 Accepted
    WK->>BR: Prend l'événement
    WK->>IN: Normalise vers le modèle canonique (silver)
    IN->>IN: Résout les liens (branche PH-142, trailers, mots-clés)
    IN->>PL: Demande la transition vers En revue
    PL->>DL: Vérifie la politique de preuves
    DL-->>PL: Preuves présentes
    PL->>PL: Applique la transition, écrit l'événement dans l'outbox
    WK->>LN: Journal et lignée mis à jour
```

Le processus web répond **immédiatement** (202) après le stockage bronze : tout le traitement est asynchrone, ce qui protège des délais d'expiration des plateformes.

### 5.4 Le flux d'un agent par MCP

```mermaid
sequenceDiagram
    participant A as Agent de code
    participant M as Processus MCP
    participant AGW as agent_gateway
    participant DL as delivery
    participant PL as planning

    A->>M: list_my_tasks (jeton d'agent)
    M->>AGW: Vérifie le jeton et ses droits
    AGW->>PL: Tâches assignées à cet exécutant
    M-->>A: PH-150
    A->>M: get_task_context PH-150
    M-->>A: Objectif, brief, critères, conventions, preuves attendues
    A->>M: start_run (clé d'idempotence)
    M->>DL: Ouvre le run
    A->>M: link_artifact (branche, PR)
    A->>M: attach_evidence (rapport de tests)
    A->>M: finish_run (succès, coût, journal)
    M->>DL: Clôt le run, publie run.finished
```

## 6. Les données

### 6.1 Une base, plusieurs schémas

| Schéma | Contenu | Propriétaire |
|---|---|---|
| `identity`, `workspace`, `portfolio`, `planning`, `lineage`, `executors`, `integrations`, `delivery`, `notifications`, `agent_gateway`, `orchestration` | Tables de chaque module (couche silver pour `integrations`) | Le module du même nom |
| `bronze` | Événements bruts des plateformes, réponses d'API | `integrations` |
| `analytics` | Vues matérialisées de la couche gold | `analytics` |
| `jobs` | File de tâches de fond, outbox | Noyau |

Un rôle PostgreSQL par processus, avec les droits minimaux : le processus MCP, par exemple, n'a pas accès au schéma `bronze`.

### 6.2 Multi-utilisateurs (ADR-002, D4)

- Toute table qui porte des données d'un espace de travail a une colonne `workspace_id`.
- Le filtre par espace est appliqué dans la couche d'accès aux données, à partir du contexte de la requête (utilisateur ou jeton d'agent), jamais à la main dans chaque requête.
- **Décision validée le 19 décembre 2026 (ADR-002)** : filtre applicatif seul en N0 ; la **Row-Level Security** de PostgreSQL (avec `SET app.workspace_id` en début de transaction) est prévue plus tard comme seconde barrière, sans changement de schéma.

### 6.3 Identifiants

| Identifiant | Usage | Exemple |
|---|---|---|
| UUID v7 | Clé primaire de toutes les tables (triable par date de création) | `0193f6c2-...` |
| Clé lisible | Work items, par projet | `PH-142` |
| Référence externe | Objet d'une plateforme | `github:tawounfouet/projecthub#44` |

### 6.4 Stockage objet

Les preuves et pièces jointes vont dans R2, sous une clé qui ne révèle rien du contenu : `workspaces/<workspace_id>/evidence/<uuid>`. La base garde le type, la taille, l'empreinte SHA-256 et la clé. Les téléchargements passent par des URL signées à durée courte.

### 6.5 Migrations et sauvegardes

- Migrations Alembic, une par changement, exécutées au déploiement avant le redémarrage des processus.
- Production : sauvegarde quotidienne de PostgreSQL et archivage continu des journaux de transactions, avec un test de restauration mensuel ; versionnement des objets R2.

## 7. La sécurité

| Sujet | Choix |
|---|---|
| Authentification des humains | Reprise de LearnHub (sessions en cookie `HttpOnly`, `Secure`, `SameSite`) ; SSO plus tard |
| Authentification des agents | Jetons d'agent opaques, stockés hachés, avec droits limités (projets, actions), date d'expiration et révocation immédiate (N6) |
| Autorisations | Rôles par espace de travail (propriétaire, administrateur, membre, invité) et par projet ; vérifiées dans la couche application |
| Points de validation | Accordés uniquement par un humain habilité : la vérification porte sur le type d'exécutant, pas seulement sur le rôle |
| Webhooks entrants | Signature vérifiée avant tout stockage ; secret par connexion |
| Connexions aux plateformes | GitHub App plutôt que jeton personnel (ADR-014) ; jetons chiffrés au repos avec une clé hors base ; droits minimaux |
| Journaux d'agents | Filtrage des secrets avant stockage (ADR-020) |
| Agents lancés par ProjectHub (N8) | Environnement isolé, secrets à durée courte, budget plafonné (ADR-027, ADR-028) |
| Données personnelles | Minimisation, durée de conservation par type de donnée, export et suppression d'un compte |

## 8. L'observabilité

- **Journaux structurés** en JSON, avec un identifiant de corrélation propagé du webhook ou de la requête jusqu'aux événements et aux tâches de fond qu'il déclenche.
- **Traces** OpenTelemetry sur les quatre processus, pour suivre un webhook de sa réception à la transition de statut.
- **Métriques techniques** : retard de la file, événements bronze en attente, erreurs par adaptateur, quotas d'API restants par plateforme.
- **Alertes** : webhooks rejetés en série, file qui grossit, réconciliation qui échoue.

La lignée métier (section 3 de ProjectHub-tracabilite.md) et l'observabilité technique sont deux choses distinctes : la première dit ce qui est arrivé au travail, la seconde ce qui est arrivé au système.

## 9. Le déploiement

### 9.1 Environnements

| Environnement | Base | Processus | Particularités |
|---|---|---|---|
| **dev local sans Docker** | PostgreSQL installé localement | `uv run` pour les processus Python, `npm run dev` pour le frontend | Webhooks reçus via un tunnel (smee.io ou Cloudflare Tunnel) |
| **dev local avec Docker** | PostgreSQL en conteneur | `docker compose up` | Même chose, en un seul lancement |
| **preview** (Vercel) | Neon (branche par aperçu) | Frontend et API seulement | Pas de worker ni de planificateur : les traitements de fond sont désactivés ou exécutés en ligne, et les webhooks ne sont pas branchés |
| **recette** | Neon | Les quatre processus sur une VM | CAPTCHA activé ; connexions à des dépôts de test |
| **production** | PostgreSQL auto-géré sur VPS Hetzner | Les quatre processus derrière un proxy inverse | Sauvegardes, supervision, alertes |

### 9.2 Production

```mermaid
flowchart TB
    U[Navigateurs et agents] --> PX[Proxy inverse : Caddy, TLS]
    P[Plateformes : webhooks] --> PX
    subgraph VPS["VPS Hetzner"]
        PX --> FE[Frontend statique]
        PX --> WEB[web]
        PX --> MCP[mcp]
        WK[worker]
        SC[scheduler]
        PG[(PostgreSQL)]
        WEB --> PG
        MCP --> PG
        WK --> PG
        SC --> PG
    end
    WK --> R2[(Cloudflare R2)]
    WEB --> R2
    WK --> RS[Resend]
```

- Infrastructure décrite en Terraform (multi-fournisseur, comme LearnHub) et configuration déployée par Ansible, dans `infra/`.
- Les quatre processus tournent comme services systemd (ou conteneurs), chacun redémarré indépendamment.
- Les domaines prévus : `app.` (frontend), `api.` (API et webhooks), `mcp.` (serveur MCP).

## 10. L'arborescence du dépôt

```
projecthub/
├── backend/
│   ├── pyproject.toml
│   ├── alembic/
│   ├── src/projecthub/
│   │   ├── entrypoints/        # web.py, mcp.py, worker.py, scheduler.py
│   │   ├── shared/             # noyau partagé : ids, horloge, erreurs, bus, outbox, base de données
│   │   ├── identity/
│   │   ├── workspace/
│   │   ├── portfolio/
│   │   ├── planning/
│   │   ├── lineage/
│   │   ├── executors/
│   │   ├── integrations/
│   │   ├── delivery/
│   │   ├── notifications/
│   │   ├── agent_gateway/
│   │   ├── orchestration/
│   │   └── analytics/
│   ├── tests/
│   │   ├── unit/               # invariants du domaine, sans base
│   │   ├── integration/        # contre un vrai PostgreSQL
│   │   ├── contract/           # adaptateurs des plateformes
│   │   └── architecture/       # règles import-linter
│   └── .importlinter
├── frontend/
│   ├── package.json
│   └── src/
├── infra/
│   ├── terraform/
│   └── ansible/
├── docs/
│   ├── adr/
│   ├── openapi/
│   ├── events/                 # schémas JSON des événements
│   └── conventions/            # branches, commits, PR
└── .github/workflows/
```

## 11. L'évolution de l'architecture par niveau

| Niveau | Ce qui apparaît dans l'architecture |
|---|---|
| N0 | Frontend, processus web, PostgreSQL, modules `identity` et `workspace`, noyau partagé, Resend, CI, environnements |
| N1 | Module `portfolio` |
| N2 | Modules `planning` et `lineage`, bus d'événements et outbox (traitée en ligne tant qu'il n'y a pas de worker) |
| N3 | Module `executors` |
| N4 | Module `integrations` et adaptateur GitHub, processus worker et scheduler, schéma `bronze`, file de tâches de fond |
| N5 | Modules `delivery` et `notifications`, R2 |
| N6 | Processus MCP, module `agent_gateway` |
| N7 | Adaptateurs Azure DevOps et GitLab, suite de tests de contrat |
| N8 | Module `orchestration`, lanceurs d'agents dans un environnement isolé |
| N9 | Module `analytics`, schéma `analytics` (couche gold) |

```mermaid
flowchart LR
    A[N0 : web, base, identité] --> B[N2 : événements et lignée] --> C[N4 : worker, bronze, GitHub] --> D[N6 : MCP] --> E[N8 : lanceurs isolés] --> F[N9 : gold]
```

## 12. Les ADR concernés

| ADR | Sujet | Section |
|---|---|---|
| ADR-001 | Monolithe modulaire et découpage en modules | 2, 3 |
| ADR-002 | Multi-utilisateurs et isolation par espace (D4) | 6.2 |
| ADR-003 | Reprise du socle LearnHub | 7, 9 |
| ADR-006 | Stockage de la lignée dans PostgreSQL (D6) | 6.1 |
| ADR-007 | Journal d'événements et outbox | 5 |
| ADR-014 | GitHub App plutôt que jeton personnel | 7 |
| ADR-015 | File de tâches de fond | 2.1 |
| ADR-020 | Conservation des journaux d'agents | 7 |
| ADR-022 | Serveur MCP : périmètre, versionnement et processus dédié | 2, 5.4 |
| ADR-023 | Autorisation des agents | 7 |
| ADR-027 | Exécution des agents lancés et secrets | 7, 11 |
| ADR-030 | Couche gold | 6.1, 11 |

Les numéros renvoient au registre de ProjectHub-feuille-de-route.md.

## 13. Questions ouvertes

1. Transport du serveur MCP : HTTP diffusé en continu (*streamable HTTP*) pour les agents distants, et un petit client local en stdio pour les agents qui ne savent parler que stdio ?
2. Mise à jour en temps réel de l'interface : Server-Sent Events ou WebSocket, alimentés par `LISTEN/NOTIFY` de PostgreSQL ?
3. Pour l'aperçu Vercel : désactiver complètement les traitements de fond, ou les exécuter en ligne dans la requête ?
4. Faut-il un schéma `bronze` séparé physiquement (autre base) pour isoler les payloads bruts, qui peuvent contenir des données sensibles ?
