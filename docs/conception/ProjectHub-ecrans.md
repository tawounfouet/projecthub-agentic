# ProjectHub - Écrans

> Les écrans de ProjectHub en basse fidélité : navigation, gabarit commun, et chaque écran de N0 à N3 avec son objectif, son contenu, ses actions et les routes d'API qu'il utilise. Les écrans de N4 à N9 sont listés pour mémoire.
> Document vivant, construit avec la méthode WebTech Forge (WebTech Solutions).
> Documents liés : ProjectHub-vision.md, ProjectHub-tracabilite.md, ProjectHub-feuille-de-route.md, ProjectHub-architecture.md, ProjectHub-modelisation.md, ProjectHub-interfaces.md.

---

## Comment lire ce document

- La **section 1** pose les principes d'interface.
- La **section 2** donne la carte de navigation, la **section 3** le gabarit commun à tous les écrans.
- Les **sections 4 à 7** décrivent les écrans de N0 à N3, avec des maquettes en texte pour les plus importants.
- La **section 8** liste les écrans des niveaux suivants.
- Les **sections 9 et 10** couvrent les états communs (vide, chargement, erreur) et les questions ouvertes.

Ce sont des maquettes **basse fidélité** : elles fixent le contenu, la hiérarchie et les actions, pas l'apparence. Le design visuel viendra au moment du code, à partir du design system de LearnHub.

Les exemples (noms, numéros, dates) sont fictifs.

## Sommaire

1. Principes d'interface
2. Carte de navigation
3. Gabarit commun
4. Écrans de N0 : comptes et espaces
5. Écrans de N1 : portefeuilles et projets
6. Écrans de N2 : travail, workflow et lignée
7. Écrans de N3 : exécutants et assignations
8. Écrans des niveaux suivants
9. États communs
10. Questions ouvertes

---

## 1. Principes d'interface

1. **Le clavier d'abord.** Une palette de commandes (`Ctrl+K`) atteint n'importe quel projet, work item ou action ; les actions fréquentes ont un raccourci (`C` créer, `A` assigner, `S` changer de statut, `/` rechercher).
2. **Le détail dans un panneau, pas sur une autre page.** Ouvrir un work item depuis une liste ou un kanban ouvre un panneau latéral : on garde son contexte, et l'URL change pour pouvoir partager le lien.
3. **Les agents sont des exécutants comme les autres.** Partout où un humain apparaît (assignation, chronologie, filtres), un agent apparaît de la même façon, avec un badge qui indique son outil (Claude Code, Codex...) et l'humain qui en répond.
4. **La lignée est toujours à un clic.** Chaque work item a un onglet Lignée ; chaque élément d'une lignée est cliquable.
5. **La catégorie avant le statut.** Les statuts varient selon les projets ; leur couleur suit leur catégorie canonique (à faire, en cours, en revue, en livraison, livré, abandonné), ce qui rend les vues multi-projets lisibles.
6. **Des listes denses, des fiches aérées.** Les listes affichent beaucoup de lignes ; les fiches laissent de la place à la description et aux critères.
7. **Interface en français**, avec des formats de date et de nombre français ; les identifiants techniques (clés, noms d'outils) restent tels quels.
8. **Accessibilité** : tout est utilisable au clavier, les couleurs ne portent jamais seules une information (le nom du statut est toujours écrit).

## 2. Carte de navigation

```mermaid
flowchart LR
    LOGIN[E01 Connexion] --> WS[E02 Choix de l'espace]
    WS --> HOME[E04 Accueil : portefeuilles]
    HOME --> PROJ[E05 Projet : vue d'ensemble]
    PROJ --> BACK[E07 Backlog]
    PROJ --> KAN[E08 Kanban]
    PROJ --> NEEDS[E10 Besoins et briefs]
    PROJ --> FLOW[E11 Workflow]
    BACK --> WI[E09 Fiche work item]
    KAN --> WI
    NEEDS --> WI
    WI --> LIN[E12 Lignée]
    WI --> ASSIGN[E15 Assignation]
    HOME --> MINE[E16 Mes tâches]
    MINE --> WI
    HOME --> EXE[E13 Exécutants]
    EXE --> AGENT[E14 Fiche agent]
    HOME --> SET[E03 Paramètres de l'espace]
```

La barre latérale donne accès partout à : Accueil, Mes tâches, Besoins, Exécutants, Paramètres de l'espace, et à la liste des projets favoris.

## 3. Gabarit commun

```
+----------------------+---------------------------------------------------------------+
| WebTech Solutions  v |  Accueil > ProjectHub (PH) > Kanban          [Ctrl+K]  (T)    |
|----------------------|---------------------------------------------------------------|
| > Accueil            |                                                               |
|   Mes tâches         |                                                               |
|   Besoins            |                    zone de contenu                            |
|   Exécutants         |                                                               |
|                      |                                                               |
| PROJETS FAVORIS      |                                          +--------------------+|
|   ProjectHub    PH   |                                          | panneau latéral    ||
|   LearnHub      LH   |                                          | (fiche ouverte)    ||
|   CommerceHub   CH   |                                          |                    ||
|                      |                                          |                    ||
| Paramètres           |                                          +--------------------+|
+----------------------+---------------------------------------------------------------+
```

| Zone | Contenu |
|---|---|
| Sélecteur d'espace | Nom de l'espace courant, liste des autres espaces, création d'un espace |
| Fil d'Ariane | Position courante, chaque niveau cliquable |
| Palette de commandes | Recherche globale et actions |
| Avatar | Profil, préférences, déconnexion |
| Panneau latéral | Fiche d'un work item, d'un besoin ou d'un exécutant, fermée par `Échap` |

## 4. Écrans de N0 : comptes et espaces

### E01 - Connexion et inscription

| Rubrique | Contenu |
|---|---|
| Objectif | Entrer dans ProjectHub |
| Contenu | E-mail et mot de passe, lien magique, mot de passe oublié, bascule vers l'inscription |
| Actions | Se connecter, recevoir un lien, créer un compte |
| API | `POST /v1/auth/login`, `/magic-link`, `/signup`, `/password-reset` |
| États | Identifiants invalides (message neutre, sans dire si l'e-mail existe) ; e-mail non vérifié (renvoyer le lien) ; trop de tentatives |

### E02 - Choix ou création de l'espace

| Rubrique | Contenu |
|---|---|
| Objectif | Choisir l'espace de travail, ou créer le premier |
| Contenu | Liste des espaces avec le rôle de l'utilisateur ; invitations en attente ; formulaire de création (nom, slug proposé) |
| API | `GET /v1/me`, `POST /v1/workspaces`, `GET /v1/me/invitations`, `POST /v1/me/invitations/{id}/accept` ; lien de l'e-mail : `POST /v1/invitations/{token}/accept` (page `/invitations/accept`) |
| États | Aucun espace : la création est proposée d'office |

### E03 - Paramètres de l'espace : membres et invitations

```
Paramètres de l'espace                                    [ Général | Membres | Invitations ]

Membres (3)                                                         [ + Inviter ]
+------------------------------+----------------------------+-------------+--------+
| Nom                          | E-mail                     | Rôle        |        |
+------------------------------+----------------------------+-------------+--------+
| Thomas Awounfouet            | thomas@exemple.fr          | Propriétaire|        |
| Membre exemple               | membre@exemple.fr          | Membre    v |  ...   |
| Invité exemple               | invite@exemple.fr          | Invité    v |  ...   |
+------------------------------+----------------------------+-------------+--------+
```

| Rubrique | Contenu |
|---|---|
| Objectif | Gérer qui a accès à l'espace et avec quel rôle |
| Actions | Inviter, changer un rôle, retirer, révoquer une invitation, quitter l'espace (onglet Général, ouvert à tous les rôles) |
| API | `GET/PATCH/DELETE /members`, `GET/POST/DELETE /invitations` |
| Règles visibles | Le dernier propriétaire ne peut pas être retiré ni rétrogradé : l'action est désactivée avec une explication (erreur `last_owner`) |

## 5. Écrans de N1 : portefeuilles et projets

### E04 - Accueil : portefeuilles

```
Portefeuilles                                                         [ + Projet ]

+-----------------------+  +-----------------------+  +-----------------------+
| PERSONNEL             |  | CLIENTS               |  | R&D                   |
| ProjectHub       PH   |  | Projet client A  CA   |  | Prototype agents RA   |
| LearnHub         LH   |  |                       |  |                       |
| CommerceHub      CH   |  |                       |  |                       |
+-----------------------+  +-----------------------+  +-----------------------+
+-----------------------+  +-----------------------+  +-----------------------+
| ÉCOLE                 |  | PLAYGROUND            |  | ENTREPRISE            |
| Projet de formation   |  | Essai de concept      |  | (lecture seule, N7)   |
+-----------------------+  +-----------------------+  +-----------------------+

Mes tâches en cours
  PH-142  Export CSV des tâches          En revue          Codex (agent)
  LH-37   Quiz du chapitre 3             En développement  Thomas
```

| Rubrique | Contenu |
|---|---|
| Objectif | Voir tous ses projets d'un coup d'œil, classés par nature |
| Contenu | Une carte par portefeuille avec ses projets actifs (clé, nom, nombre de tâches en cours) ; en dessous, les tâches en cours de l'utilisateur et de ses agents |
| Actions | Créer un projet ou un portefeuille, ouvrir un projet, réordonner les portefeuilles |
| API | `GET /portfolios`, `GET /projects?status=active` |

### E05 - Projet : vue d'ensemble

| Rubrique | Contenu |
|---|---|
| Objectif | Comprendre l'état d'un projet |
| Contenu | En-tête (clé, nom, portefeuille, statut, dates, client) ; répartition des work items par catégorie ; dépôts reliés ; derniers événements du projet ; onglets Backlog, Kanban, Besoins, Workflow, Paramètres |
| Actions | Modifier, renommer la clé, relier un dépôt, archiver |
| API | `GET /projects/{key}`, `GET /projects/{key}/work-items?include=...`, `GET /projects/{key}/repositories` |

### E06 - Création de projet

| Rubrique | Contenu |
|---|---|
| Objectif | Créer un projet avec les bons réglages par défaut |
| Contenu | Portefeuille, type de projet (réglages proposés : workflow, politique de preuves), nom, clé proposée à partir du nom, client éventuel, dates |
| Règles visibles | Clé vérifiée en direct (format, déjà prise ou alias : `key_already_used`) |
| API | `GET /project-templates`, `POST /projects` |

## 6. Écrans de N2 : travail, workflow et lignée

### E07 - Backlog

```
ProjectHub (PH)                        [ Backlog | Kanban | Besoins | Workflow ]   [ + Créer ]
Filtres : [Type v] [Catégorie v] [Exécutant v] [Étiquette v]  Recherche : [__________]

  v EPIC   PH-100  Suivre mes agents de code                         En cours
    v FEAT PH-120  Exécutants et assignation                         En cours
        STORY PH-121  Assigner une tâche à un agent                 En revue
          TASK  PH-142  Export CSV des tâches            Codex       En revue       20/01
          TASK  PH-143  Filtres de la vue liste          Thomas      En développement
    > FEAT PH-130  Lignée de base                                    À faire
```

| Rubrique | Contenu |
|---|---|
| Objectif | Voir et organiser le travail en arbre, de l'epic à la tâche |
| Contenu | Arbre repliable ; clé, type, titre, exécutant principal, statut, échéance ; filtres et vues enregistrées |
| Actions | Créer un enfant, déplacer sous un autre parent (glisser), changer de statut, assigner, ouvrir la fiche |
| API | `GET /projects/{key}/work-items`, `POST`, `PATCH /work-items/{key}` |
| Règles visibles | Parentés non autorisées refusées pendant le glisser (`invalid_hierarchy`), cycles refusés (`cycle_detected`) |

### E08 - Kanban

```
ProjectHub (PH)                        [ Backlog | Kanban | Besoins | Workflow ]   [ + Créer ]

 Créé (3)        Assigné (2)       En développement   En revue (1)      Déployé recette
+-------------+ +-------------+   +-------------+    +-------------+   +-------------+
| PH-150      | | PH-144      |   | PH-143      |    | PH-142      |   | PH-139      |
| Serveur MCP | | Vue liste   |   | Filtres     |    | Export CSV  |   | Kanban      |
| non assignée| | Claude Code |   | Thomas      |    | Codex       |   | Claude Code |
+-------------+ +-------------+   +-------------+    +-------------+   +-------------+
```

| Rubrique | Contenu |
|---|---|
| Objectif | Faire avancer le travail d'un projet |
| Contenu | Une colonne par statut du workflow, couleur de la catégorie ; carte : clé, titre, exécutant (avec badge d'agent), priorité, échéance |
| Actions | Glisser une carte (dans une colonne : ordre ; vers une autre : transition), ouvrir la fiche, créer dans une colonne |
| API | `POST /work-items/{key}/move`, `POST /work-items/{key}/transitions` |
| Règles visibles | Les colonnes vers lesquelles la transition n'est pas déclarée sont grisées pendant le glisser (`invalid_transition`) |

### E09 - Fiche d'un work item (panneau latéral)

```
PH-142  Export CSV des tâches                                        [ En revue v ]
Story PH-141 > Exporter les vues   |   Origine : besoin B-12
[ Détails | Chronologie | Lignée ]

Description                                         | Exécutant principal
  Ajouter un export CSV de la vue courante...       |   Codex (agent)
                                                    |   pour le compte de Thomas
Critères d'acceptation                              |   [ Réassigner ]
  [x] Toutes les colonnes visibles sont exportées   | Priorité      Haute
  [ ] Les accents sont correctement encodés         | Échéance      20/01/2027
                                                    | Spécialité    Développement
Relations                                           | Étiquettes    export
  Bloque PH-145                                     | Estimation    3 points
```

| Onglet | Contenu |
|---|---|
| Détails | Description, critères, relations, sous-tâches ; à droite : exécutant, priorité, échéance, spécialité requise, étiquettes, estimation |
| Chronologie | Les événements du work item dans l'ordre : création, statuts, assignations, modifications, avec l'auteur (humain ou agent) et la cause (manuelle, événement de code, règle) |
| Lignée | Arbre amont (besoin, brief, parents) et aval (sous-tâches ; puis branches, PR, déploiements à partir de N4) |

| Rubrique | Contenu |
|---|---|
| API | `GET /work-items/{key}`, `PATCH` (avec `If-Match`), `/transitions`, `/criteria`, `/relations`, `/timeline`, `/lineage`, `/assignments` |
| Règles visibles | Modification concurrente : message « modifié entre-temps par... », avec rechargement des champs (`version_conflict`) |

### E10 - Besoins et briefs

| Rubrique | Contenu |
|---|---|
| Objectif | Garder le « pourquoi » avant le « quoi » |
| Contenu | Liste des besoins (titre, source, demandeur, statut, nombre de work items) ; fiche d'un besoin avec ses versions de brief côte à côte et les work items qu'il motive |
| Actions | Créer un besoin, rédiger une nouvelle version du brief, créer un work item à partir du besoin (l'origine est reliée d'office) |
| API | `/needs`, `/needs/{id}/briefs`, `POST /projects/{key}/work-items` avec `origins` |

### E11 - Workflow du projet

| Rubrique | Contenu |
|---|---|
| Objectif | Adapter les statuts et les transitions au projet |
| Contenu | Liste ordonnée des statuts avec leur catégorie ; matrice des transitions (de, vers) à cocher |
| Actions | Ajouter, renommer, réordonner un statut ; changer sa catégorie ; cocher une transition |
| API | `GET/PUT /projects/{key}/workflow` |
| Règles visibles | Supprimer un statut utilisé demande un statut de remplacement |

### E12 - Lignée

| Rubrique | Contenu |
|---|---|
| Objectif | Répondre aux sept questions de la traçabilité pour un élément |
| Contenu | Graphe en arbre horizontal, de l'amont à gauche vers l'aval à droite ; chaque nœud : type, libellé, lien ; chaque lien : type et provenance (pointillé si confiance faible) ; à droite, le résumé des sept questions |
| API | `GET /work-items/{key}/lineage?direction=both&depth=3` |

## 7. Écrans de N3 : exécutants et assignations

### E13 - Catalogue des exécutants

```
Exécutants                                [ Tous | Humains | Agents | Orchestrateurs ]   [ + Agent ]

Nom            Type     Outil et modèle                   Spécialités           Responsable  En cours
Thomas         humain   -                                 conception, revue     -            2
Claude Code    agent    claude-code / claude-opus-5-5     développement, tests  Thomas       3
Codex          agent    codex                             développement         Thomas       1
OpenCode       agent    opencode                          documentation         Thomas       0
Copilot        agent    copilot                           revue                 Thomas       0
```

| Rubrique | Contenu |
|---|---|
| Objectif | Connaître son « atelier » : qui peut faire quoi |
| Actions | Créer un agent, ouvrir une fiche, désactiver |
| API | `GET /executors`, `POST /executors`, `POST /executors/{id}/deactivate` |

### E14 - Fiche d'un agent

| Rubrique | Contenu |
|---|---|
| Objectif | Décrire un agent et suivre son travail |
| Contenu | Outil, version, modèle par défaut, humain responsable, spécialités, notes ; tâches assignées et en cours ; historique des assignations |
| Actions | Modifier le profil, changer le modèle par défaut, désactiver |
| API | `GET/PATCH /executors/{id}`, `GET /executors/{id}/workload`, `GET /models` |
| À venir | Exécutions, coût et taux de réussite (N5, N9) ; jetons d'agent (N6) |

### E15 - Assignation (fenêtre)

```
Assigner PH-142                                                          [ x ]
Spécialité requise : développement

Rechercher : [______________]
( ) Claude Code   agent   développement, tests   3 en cours
(o) Codex         agent   développement          1 en cours
( ) Thomas        humain  conception, revue      2 en cours   (spécialité absente)

Rôle :  (o) Principal   ( ) Contributeur
Motif : [ Relance après l'échec du premier essai__________ ]

                                                [ Annuler ]  [ Assigner ]
```

| Rubrique | Contenu |
|---|---|
| Objectif | Confier une tâche au bon exécutant, en gardant la trace du pourquoi |
| Contenu | Exécutants actifs, ceux qui ont la spécialité requise en premier, avec leur charge ; rôle ; motif |
| Règles visibles | Un nouveau principal termine le précédent (affiché avant de valider) ; les exécutants désactivés n'apparaissent pas |
| API | `GET /executors?speciality=...`, `POST /work-items/{key}/assignments` |

### E16 - Mes tâches

| Rubrique | Contenu |
|---|---|
| Objectif | Voir tout ce dont l'utilisateur répond, tous projets confondus |
| Contenu | Deux groupes : « Assignées à moi » et « Assignées à mes agents » ; regroupement par catégorie de statut ; échéances en tête |
| Actions | Changer de statut, réassigner, ouvrir la fiche |
| API | `GET /executors/{id}/workload` pour l'utilisateur et chacun de ses agents |

## 8. Écrans des niveaux suivants

| Écran | Niveau | Contenu |
|---|---|---|
| E17 Onglet Code d'un work item | N4 | Branches, commits, PR, revues, pipelines, déploiements ; liens suggérés à confirmer |
| E18 Connexions aux plateformes | N4 | Installations GitHub, dépôts connectés, état de la synchronisation |
| E19 Exécutions et preuves | N5 | Historique des exécutions d'une tâche (agent, modèle, durée, coût, statut) ; preuves avec leur empreinte |
| E20 Validations en attente | N5 | File des points de validation à décider |
| E21 Politique de livraison | N5 | Preuves exigées par transition, par projet |
| E22 Jetons d'agent | N6 | Création, droits, expiration et révocation des jetons |
| E23 Correspondances des plateformes | N7 | Types de work items et statuts Azure DevOps et GitLab vers le modèle canonique |
| E24 Plan d'orchestration | N8 | Plan proposé, approbation, arbre des exécutions, budget |
| E25 Pilotage | N9 | Temps de cycle, débit, coût par exécutant, conformité, explorateur de lignée complet |

## 9. États communs

| État | Comportement |
|---|---|
| Vide | Une phrase qui explique et une action pour commencer (« Aucun besoin pour l'instant. Créer un besoin ») |
| Chargement | Squelettes à la place des lignes et des cartes, jamais d'écran blanc |
| Erreur | Message tiré du `title` et du `detail` de l'erreur, avec le `request_id` copiable ; les erreurs de validation s'affichent à côté du champ |
| Conflit de version | Bandeau « modifié entre-temps par ... » avec le choix de recharger |
| Hors ligne | Bandeau, et les modifications sont refusées plutôt que perdues |
| Droits insuffisants | Action désactivée avec une info-bulle qui dit pourquoi, plutôt que masquée |

## 10. Questions ouvertes

1. Le panneau latéral suffit-il pour la fiche d'un work item, ou faut-il aussi une page pleine (utile pour la lignée et les longues descriptions) ?
2. Faut-il une vue « Mes agents » distincte de « Mes tâches », pour suivre l'activité des agents en temps réel à partir de N6 ?
3. L'accueil doit-il montrer des indicateurs dès N1 (nombre de tâches par catégorie), ou rester une simple liste jusqu'à N9 ?
4. Thème sombre dès la v0.1 ?
