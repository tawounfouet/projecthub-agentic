# ProjectHub - Feuille de route

> Les dix niveaux de construction de ProjectHub, du socle (N0) au pilotage (N9).
> Document vivant, construit avec la méthode WebTech Forge (WebTech Solutions).
> Documents liés : ProjectHub-vision.md, ProjectHub-tracabilite.md, ProjectHub-architecture.md, ProjectHub-modelisation.md, ProjectHub-interfaces.md, ProjectHub-ecrans.md.

---

## Sommaire

1. Comment utiliser cette feuille de route
2. Vue d'ensemble des niveaux
3. N0 - Socle
4. N1 - Portefeuilles et projets
5. N2 - Work items, workflow et lignée de base
6. N3 - Exécutants et assignation
7. N4 - Adaptateur GitHub
8. N5 - Exécutions, preuves et points de validation
9. N6 - API publique et serveur MCP
10. N7 - Adaptateurs Azure DevOps et GitLab
11. N8 - Orchestration
12. N9 - Pilotage
13. Versions et jalons
14. ProjectHub construit avec ProjectHub
15. Registre des ADR prévus
16. Questions ouvertes par niveau

---

## 1. Comment utiliser cette feuille de route

### 1.1 La boucle WebTech Forge

Chaque primitive d'un niveau suit la même boucle :

1. **Modéliser seul**, à partir du besoin, avant de regarder les références.
2. **Implémenter** la version minimale.
3. **Tester les invariants** : ce qui doit toujours être vrai, quelles que soient les entrées.
4. **Comparer** avec les références listées pour le niveau.
5. **Écrire l'ADR** : la décision, ses raisons, et ce que les références font différemment.

### 1.2 Structure de chaque niveau

| Rubrique | Contenu |
|---|---|
| Objectif | Ce que le niveau apporte, en une ou deux phrases |
| Prérequis | Les niveaux dont il dépend |
| Primitives | Les concepts du domaine à construire |
| Livrables | Ce qui est produit côté backend, frontend et infrastructure |
| Invariants à tester | Les règles qui doivent toujours tenir, testées en CI |
| Démo | Le scénario montré en fin de niveau |
| ADR attendus | Les décisions à documenter |
| À comparer | Les références à étudier après avoir modélisé seul |
| Points d'attention | Les pièges connus |
| Hors périmètre | Ce qui est volontairement repoussé |

### 1.3 Définition de « niveau terminé »

Un niveau est terminé quand :

- [ ] la démo est réalisée et enregistrée (vidéo courte ou suite de captures) ;
- [ ] les invariants sont couverts par des tests qui passent en CI ;
- [ ] les ADR attendus sont écrits dans `docs/adr/` ;
- [ ] la comparaison avec les références est notée dans les ADR, avec la version lue ;
- [ ] les documents du projet (vision, traçabilité, modélisation, interfaces) sont à jour ;
- [ ] le niveau est déployé en recette.

## 2. Vue d'ensemble des niveaux

| Niveau | Nom | Objectif | Version |
|---|---|---|---|
| N0 | Socle | Squelette déployable, comptes, espaces de travail multi-utilisateurs | v0.1 |
| N1 | Portefeuilles et projets | Classer tous les projets par nature | v0.1 |
| N2 | Work items, workflow et lignée de base | Découper le travail et en garder l'historique | v0.1 |
| N3 | Exécutants et assignation | Confier une tâche à un humain ou à un agent | v0.3 |
| N4 | Adaptateur GitHub | Relier automatiquement les tâches au code | v0.3 |
| N5 | Exécutions, preuves et validations | Suivre chaque tentative et exiger des preuves | v0.3 |
| N6 | API publique et serveur MCP | Permettre aux agents de travailler seuls dans ProjectHub | v1.0 |
| N7 | Adaptateurs Azure DevOps et GitLab | Prouver que le modèle est agnostique | v1.5 |
| N8 | Orchestration | Découper, répartir et lancer le travail entre agents | v2.0 |
| N9 | Pilotage | Mesurer la production et explorer la lignée | v2.0 |

### 2.1 Dépendances entre niveaux

```mermaid
flowchart LR
    N0[N0 Socle] --> N1[N1 Portefeuilles et projets]
    N1 --> N2[N2 Work items et lignée]
    N2 --> N3[N3 Exécutants]
    N2 --> N4[N4 Adaptateur GitHub]
    N3 --> N5[N5 Exécutions et preuves]
    N4 --> N5
    N5 --> N6[N6 API et MCP]
    N4 --> N7[N7 Azure DevOps et GitLab]
    N6 --> N8[N8 Orchestration]
    N7 --> N8
    N5 --> N9[N9 Pilotage]
    N8 --> N9
```

N3 et N4 peuvent avancer en parallèle après N2. N7 peut démarrer dès que N4 est stable, en parallèle de N5 et N6. N9 peut commencer par les métriques simples dès N5 et se compléter après N8.

---

## 3. N0 - Socle

**Objectif.** Un squelette déployable dans tous les environnements, avec des comptes et des espaces de travail multi-utilisateurs (décision D4), même si l'usage reste solo au départ.

**Prérequis.** Aucun.

**Primitives.**

| Primitive | Description |
|---|---|
| Utilisateur | Compte humain : e-mail, nom, mot de passe ou lien magique, préférences |
| Espace de travail | Conteneur de plus haut niveau (une personne ou une équipe) |
| Appartenance | Lien utilisateur-espace avec un rôle : propriétaire, administrateur, membre, invité |
| Invitation | Invitation par e-mail à rejoindre un espace, avec expiration |

**Livrables.**

- Monodépôt : `backend/`, `frontend/`, `infra/`, `docs/` (dont `docs/adr/`).
- Backend FastAPI découpé en modules (`identity`, `workspace`), migrations Alembic, gestion des dépendances avec uv, tests pytest.
- Frontend React : connexion, inscription, création et choix d'un espace de travail.
- E-mails transactionnels (invitation, vérification) avec Resend.
- CI : lint, tests, build ; déploiement en preview, recette et production repris de LearnHub (Terraform et Ansible).
- Dev local avec et sans Docker.

**Invariants à tester.**

1. Un utilisateur n'accède jamais aux données d'un espace dont il n'est pas membre (test d'isolation sur chaque route).
2. Un espace a toujours au moins un propriétaire : on ne peut pas retirer ou rétrograder le dernier.
3. L'e-mail d'un utilisateur est unique, sans tenir compte de la casse.
4. Une invitation expirée ou déjà utilisée est refusée.

**Démo.** Inscription, création de l'espace « WebTech Solutions », invitation d'un second compte, connexion de ce compte avec le rôle invité, le tout en recette.

**ADR attendus.**

- ADR-001 Monolithe modulaire et découpage en modules.
- ADR-002 Multi-utilisateurs dès N0 et isolation par espace de travail (D4) : filtre applicatif seul, ou filtre applicatif plus Row-Level Security PostgreSQL.
- ADR-003 Reprise du socle LearnHub (authentification, infrastructure, environnements).

**À comparer.** Modèle espace et membres de Plane ; organisations et équipes GitHub ; organisations et projets Azure DevOps ; groupes GitLab.

**Points d'attention.** L'oubli d'un filtre par espace est la faille la plus probable d'un outil multi-utilisateurs : centraliser le filtre dans une dépendance FastAPI ou dans la couche d'accès aux données, et tester chaque route.

**Hors périmètre.** Équipes à l'intérieur d'un espace, SSO, facturation.

---

## 4. N1 - Portefeuilles et projets

**Objectif.** Ranger tous les projets (personnels, école, clients, R&D, Playground, entreprise) dans des portefeuilles, avec des réglages par défaut selon leur nature.

**Prérequis.** N0.

**Primitives.**

| Primitive | Description |
|---|---|
| Portefeuille | Regroupement de projets par nature : personnel, école, client, R&D, Playground, entreprise |
| Type de projet | Modèle de réglages par défaut : formalisme du workflow, politique de preuves, recette client |
| Projet | Clé (`PH`), nom, description, portefeuille, statut (actif, en pause, archivé), dates, client éventuel |
| Membre de projet | Rôle d'un membre de l'espace sur un projet donné |
| Dépôt | Référence à un dépôt Git : plateforme, URL, branche par défaut (saisie manuelle à ce stade) |

**Livrables.**

- Module `portfolio` : CRUD des portefeuilles, projets, dépôts.
- Tableau de bord des portefeuilles dans le frontend.
- Jeu de données de démonstration avec les vrais projets (LearnHub, CommerceHub, ProjectHub) et des projets fictifs pour les autres types.

**Invariants à tester.**

1. La clé d'un projet est unique dans l'espace de travail.
2. La clé ne change plus une fois qu'un work item a été créé (un renommage crée un alias, l'ancienne clé reste résoluble).
3. Un projet appartient à exactement un portefeuille.
4. Un projet archivé est en lecture seule.
5. Un même dépôt n'est référencé qu'une fois par projet.

**Démo.** Les projets réels classés par portefeuille ; création d'un projet client à partir de son type, avec ses réglages par défaut.

**ADR attendus.**

- ADR-004 Le portefeuille comme classification typée plutôt que comme dossier libre.
- ADR-005 Clés de projet, numérotation et alias.

**À comparer.** Projets et espaces de Plane ; projets et portefeuilles d'OpenProject ; Projects GitHub ; area paths Azure DevOps.

**Points d'attention.** Ne pas confondre le projet ProjectHub et le « projet » des plateformes (un GitHub Project, un projet GitLab ou Azure DevOps) : la correspondance se fera par les références externes en N4.

**Hors périmètre.** Connexion réelle aux plateformes (N4), budgets de projet.

---

## 5. N2 - Work items, workflow et lignée de base

**Objectif.** Découper le travail du besoin jusqu'à la tâche, faire avancer les tâches dans un workflow configurable, et garder l'historique complet dans un journal et un graphe de lignée.

**Prérequis.** N1.

**Primitives.**

| Primitive | Description |
|---|---|
| Besoin | Problème ou envie exprimé, avec demandeur et source |
| Brief | Formalisation versionnée d'un besoin : contexte, objectif, contraintes, critères de succès |
| Décision | Référence à un ADR (fichier du dépôt ou saisie) |
| Work item | Type (epic, feature, story, bug, tâche), clé `PH-n`, titre, description, priorité, estimation, échéance, étiquettes |
| Critère d'acceptation | Élément de checklist rattaché à un work item |
| Hiérarchie | Règles de parenté autorisées entre types (une tâche ne peut pas être parente d'une epic) |
| Catégorie de statut | Fixe : `a_faire`, `en_cours`, `en_revue`, `en_livraison`, `livre`, `abandonne` |
| Statut de projet | Configurable par projet, rattaché à une catégorie |
| Transition | Passage autorisé d'un statut à un autre |
| Nœud et lien de lignée | Registre des nœuds et table des liens typés (`formalise`, `motive`, `decoupe_en`, `bloque`) |
| Événement | Entrée du journal immuable |
| Vue | Liste et kanban, filtres, vues enregistrées, ordre manuel |

**Livrables.**

- Modules `planning` (besoins, briefs, work items, workflow) et `lineage` (nœuds, liens, journal).
- Workflow par défaut inspiré d'Azure DevOps : Créé, Assigné, En développement, En revue, Déployé en dev, Déployé en recette, Déployé en prod, Abandonné.
- Vues liste et kanban avec glisser-déposer, fiche d'un work item avec sa chronologie et sa lignée (affichage simple en arbre).

**Invariants à tester.**

1. La numérotation `PH-n` est sans doublon et sans trou, y compris avec des créations concurrentes.
2. La hiérarchie est acyclique et respecte les types de parents autorisés.
3. Les liens `bloque` ne forment jamais de cycle.
4. Tout statut de projet appartient à une catégorie canonique.
5. Seules les transitions déclarées sont acceptées.
6. Chaque changement d'un work item produit exactement un événement.
7. Rejouer le journal reconstruit exactement l'état courant.
8. L'ordre d'une colonne de kanban reste stable après une série de déplacements, sans réécrire toute la colonne.

**Démo.** Le besoin « suivre mes agents de code » formalisé en brief, découpé en epic, features, stories et tâches ; une tâche déplacée dans le kanban ; sa chronologie complète et son arbre de lignée.

**ADR attendus.**

- ADR-006 Stockage de la lignée dans PostgreSQL : table d'arêtes et requêtes récursives (D6).
- ADR-007 Journal d'événements : event sourcing complet, ou état courant plus journal d'audit.
- ADR-008 Catégories canoniques et statuts configurables.
- ADR-009 Ordre manuel par indexation fractionnaire.

**À comparer.** États et groupes d'états de Plane ; processus, types de work items et catégories d'états d'Azure DevOps ; sous-issues et types d'issues GitHub ; hiérarchie des work items GitLab ; W3C PROV pour les liens.

**Points d'attention.**

- Numérotation concurrente : un compteur par projet verrouillé en transaction, pas un `MAX(n) + 1`.
- Ne pas sur-généraliser le workflow trop tôt : un workflow configurable par projet suffit, sans éditeur graphique.

**Hors périmètre.** Champs personnalisés, sprints et itérations, notifications.

---

## 6. N3 - Exécutants et assignation

**Objectif.** Confier une tâche à un exécutant, qui peut être un humain, un agent IA ou un orchestrateur, et garder l'historique de qui a été chargé de quoi.

**Prérequis.** N2.

**Primitives.**

| Primitive | Description |
|---|---|
| Exécutant | Entité polymorphe : humain, agent, orchestrateur |
| Exécutant humain | Lié à un utilisateur |
| Profil d'agent | Outil (Claude Code, Codex, OpenCode, Antigravity, GitHub Copilot), version, modèle par défaut, humain responsable |
| Modèle | Fournisseur et nom du modèle (registre extensible) |
| Spécialité | Conception, développement, revue, tests, documentation, design, déploiement |
| Assignation | Exécutant, tâche, assigné par, date de début, date de fin, motif |
| Responsabilité | Lien `pour_le_compte_de` entre un agent et l'humain qui en répond |

**Livrables.**

- Module `executors`.
- Écrans : catalogue des exécutants, fiche d'un agent, assignation depuis une tâche, vue « par exécutant ».
- Spécialité requise sur la tâche et filtre des exécutants compatibles.

**Invariants à tester.**

1. Une tâche a au plus un exécutant principal actif à un instant donné (les contributeurs sont gérés à part).
2. Les périodes d'assignation principale d'une tâche ne se chevauchent pas.
3. Tout agent a un humain responsable.
4. Un exécutant désactivé ne peut pas recevoir de nouvelle assignation.
5. Chaque assignation et réassignation produit un événement et un lien `assigne_a`.

**Démo.** PH-12 assignée à Claude Code (responsable : Thomas), PH-13 à un humain ; PH-12 réassignée à Codex avec un motif ; la vue « par exécutant » montre la charge de chacun.

**ADR attendus.**

- ADR-010 Exécutant polymorphe : table unique avec type, ou tables par type.
- ADR-011 Catalogue des spécialités : liste fixe ou extensible.

**À comparer.** Agent et délégation (`actedOnBehalfOf`) dans W3C PROV ; assignation d'issues à l'agent Copilot sur GitHub ; assignation dans Plane et Azure DevOps.

**Points d'attention.** Les plateformes ne connaissent pas les agents : l'assignation à un agent reste dans ProjectHub ; côté plateforme, la tâche est assignée à l'humain responsable (D1).

**Hors périmètre.** Lancement réel des agents (N8), capacité et disponibilité détaillées (N9).

---

## 7. N4 - Adaptateur GitHub

**Objectif.** Relier automatiquement les tâches au code : issues, branches, commits, PR, revues, pipelines et déploiements GitHub alimentent la lignée et font avancer les statuts.

**Prérequis.** N2 (N3 conseillé pour les liens d'auteur).

**Primitives.**

| Primitive | Description |
|---|---|
| Connexion à une plateforme | Installation d'une GitHub App sur un compte ou une organisation |
| Référence externe | Plateforme, type, identifiant externe, URL, date de synchronisation, sens de synchronisation |
| Événement brut (bronze) | Webhook ou réponse d'API stocké tel quel |
| Objets canoniques du code | Branche, commit, pull request, revue, exécution de pipeline, déploiement, environnement |
| Résolution des liens | Conventions de branches, trailers de commit, mots-clés, liens natifs ; provenance et confiance |
| Règle de transition automatique | Événement de code vers transition de statut (branche créée vers En développement, etc.) |
| Synchronisation des issues | Bidirectionnelle selon les sources de vérité par champ (D1) |

**Livrables.**

- Module `integrations` avec les trois ports (suivi du travail, code et revue, CI/CD) et l'adaptateur GitHub.
- Récepteur de webhooks (vérification de signature, stockage bronze), normalisation vers le modèle canonique (silver), résolution des liens.
- Tâche de réconciliation périodique et file de tâches de fond.
- Écrans : connexion d'un dépôt, onglet « Code » d'une tâche (branches, commits, PR, pipelines), liens suggérés à confirmer.
- Guide des conventions (branches, trailers, modèle de PR) publié dans `docs/`.

**Invariants à tester.**

1. Un webhook reçu deux fois n'a d'effet qu'une fois.
2. Un webhook à la signature invalide est rejeté et n'est pas stocké.
3. Un événement plus ancien n'écrase jamais un état plus récent.
4. Chaque lien de lignée porte une provenance et un niveau de confiance.
5. La réconciliation par API produit le même état que le traitement des webhooks.
6. Les champs dont ProjectHub fait foi ne sont jamais écrasés par la plateforme ; un écart crée un événement `sync.conflict`.
7. Le cœur n'importe aucun code de l'adaptateur (règle d'architecture vérifiée en CI).

**Démo.** Sur le dépôt de ProjectHub : création de `feat/PH-142-export-csv`, la tâche passe en développement ; ouverture de la PR, elle passe en revue ; fusion et déploiement en recette, elle avance seule ; la lignée affiche branche, commits, PR et pipeline.

**ADR attendus.**

- ADR-012 Sources de vérité par champ (D1).
- ADR-013 Ordre des adaptateurs et périmètre de l'adaptateur GitHub (D5).
- ADR-014 GitHub App plutôt que jeton personnel.
- ADR-015 File de tâches de fond.
- ADR-016 Conventions de branches, de commits et de PR.

**À comparer.** Intégration GitHub de Plane ; liens `AB#` entre GitHub et Azure Boards ; mots-clés de fermeture GitHub ; OpenLineage pour les événements de run.

**Points d'attention.**

- Les historiques réécrits (rebase, force push) font disparaître des commits déjà liés : marquer ces liens comme orphelins plutôt que les supprimer.
- Respecter les quotas d'API dès la réconciliation.

**Hors périmètre.** Azure DevOps et GitLab (N7), écriture de commentaires automatiques sur les PR.

---

## 8. N5 - Exécutions, preuves et points de validation

**Objectif.** Suivre chaque tentative de réalisation d'une tâche (qui, comment, combien de temps, pour quel coût) et n'autoriser une transition que si les preuves exigées sont présentes.

**Prérequis.** N3 et N4.

**Primitives.**

| Primitive | Description |
|---|---|
| Exécution (run) | Exécutant, outil, modèle, début, fin, statut (en attente, en cours, réussie, échouée, annulée), résumé |
| Coût d'exécution | Tokens en entrée et en sortie, montant, devise, source du coût (mesuré, estimé, forfait) |
| Journal d'exécution | Transcription, résumé ou lien, selon la politique de conservation |
| Preuve | Type, produite par, date, empreinte SHA-256, emplacement dans R2, nœud attesté |
| Politique de livraison | Preuves exigées par transition, réglée par projet, avec des défauts par type de projet |
| Garde de transition | Contrôle qui refuse une transition si la politique n'est pas satisfaite |
| Point de validation | Transition qui exige une décision humaine explicite, enregistrée comme preuve |

**Livrables.**

- Module `delivery` (exécutions, preuves, politiques, validations).
- Stockage des preuves dans R2 avec calcul d'empreinte à la réception.
- Écrans : historique des exécutions d'une tâche, dépôt de preuves, message clair quand une transition est refusée (preuves manquantes listées), file des validations en attente.
- Déclaration manuelle des exécutions depuis l'interface (l'API arrive en N6).

**Invariants à tester.**

1. Une transition est refusée tant qu'une preuve exigée manque, et la réponse liste les preuves manquantes.
2. L'empreinte d'une preuve est vérifiée à chaque lecture ; une preuve n'est jamais modifiée (une correction crée une nouvelle version).
3. Une exécution terminée n'est plus modifiable.
4. Un point de validation ne peut être accordé que par un humain habilité, jamais par un agent.
5. Si la politique l'exige, du code produit par un agent n'atteint pas « en recette » sans revue humaine.
6. Le coût d'une feature est égal à la somme des coûts des exécutions de ses descendants.

**Démo.** PH-142 : un premier run de Claude Code échoue, un second de Codex réussit ; la tâche est bloquée en revue faute de rapport de tests, le rapport arrive, la tâche avance ; Thomas valide la recette depuis la file des validations.

**ADR attendus.**

- ADR-017 Machine à états des exécutions.
- ADR-018 Format et versionnement des politiques de livraison.
- ADR-019 Mesure du coût des exécutions (mesuré, estimé, forfait).
- ADR-020 Conservation des journaux d'agents et filtrage des secrets.

**À comparer.** Protections de branches et vérifications obligatoires de GitHub ; politiques de branches d'Azure DevOps ; règles d'approbation de GitLab ; SLSA et in-toto pour la notion d'attestation.

**Points d'attention.** Une politique trop stricte rend l'outil pénible : défauts très légers pour le Playground, stricts pour les projets clients.

**Hors périmètre.** Signature cryptographique des preuves (N9), déclaration des exécutions par les agents eux-mêmes (N6).

---

## 9. N6 - API publique et serveur MCP

**Objectif.** Permettre à un agent de code de trouver sa tâche, d'en lire le contexte, de rendre compte de son exécution et de joindre ses preuves, sans intervention humaine dans l'interface.

**Prérequis.** N5.

**Primitives.**

| Primitive | Description |
|---|---|
| Jeton d'agent | Jeton propre à un profil d'agent, avec des droits limités, révocable |
| API publique v1 | API REST versionnée, documentée par OpenAPI |
| Serveur MCP | Outils et ressources exposés aux agents |
| Contexte de tâche | Paquet remis à l'agent : objectif, brief, critères, conventions, preuves attendues, dépôt et branche de base |
| Clé d'idempotence | Pour que les appels répétés d'un agent ne créent pas de doublons |

Outils MCP prévus :

| Outil | Rôle |
|---|---|
| `list_my_tasks` | Tâches assignées à l'agent |
| `get_task_context` | Contexte complet d'une tâche |
| `start_run` | Ouvre un run |
| `update_run` | Progression, résumé intermédiaire |
| `finish_run` | Statut final, coût, journal |
| `attach_evidence` | Dépôt d'une preuve |
| `link_artifact` | Déclaration d'une branche, d'un commit ou d'une PR produits |
| `request_validation` | Demande de décision humaine |

**Livrables.**

- API publique v1 et sa spécification OpenAPI dans `docs/openapi/`.
- Serveur MCP, avec un guide d'installation pour Claude Code, Codex, OpenCode et les autres agents compatibles.
- Gestion des jetons d'agent dans l'interface.

**Invariants à tester.**

1. Un agent ne voit que les tâches qui lui sont assignées, dans les projets autorisés par son jeton.
2. Un agent ne peut ni franchir un point de validation ni modifier une politique de livraison.
3. Chaque appel est journalisé avec l'exécutant et le jeton utilisés.
4. Un jeton révoqué est refusé immédiatement.
5. Un `start_run` répété avec la même clé d'idempotence ne crée qu'un run.

**Démo.** Claude Code, configuré avec le serveur MCP de ProjectHub, liste ses tâches, prend PH-150, démarre un run, code, pousse sa branche, ouvre la PR, joint ses preuves et termine son run ; Thomas n'intervient que pour la revue.

**ADR attendus.**

- ADR-021 Suivi des agents en v1, sans lancement automatique (D2).
- ADR-022 Périmètre et versionnement du serveur MCP.
- ADR-023 Modèle d'autorisation des agents.

**À comparer.** Spécification MCP ; serveurs MCP publiés par GitHub et par d'autres outils de gestion de projet ; API de Plane.

**Points d'attention.** Un agent qui reçoit trop de contexte travaille moins bien : le contexte de tâche doit être complet mais compact.

**Hors périmètre.** Lancement des agents par ProjectHub (N8).

---

## 10. N7 - Adaptateurs Azure DevOps et GitLab

**Objectif.** Prouver que le modèle canonique est vraiment agnostique : brancher Azure DevOps puis GitLab sans modifier le cœur.

**Prérequis.** N4 (peut avancer en parallèle de N5 et N6).

**Primitives.**

| Primitive | Description |
|---|---|
| Adaptateur Azure DevOps | Work items selon le processus, catégories d'états, itérations et area paths, Azure Repos, PR, pipelines, service hooks, liens Development |
| Adaptateur GitLab | Issues et work items, epics, merge requests, approbations, pipelines, environnements |
| Configuration de correspondance | Par projet : types de work items, statuts, champs |
| Montage mixte | Suivi du travail sur une plateforme et code sur une autre (Azure Boards et GitHub, par exemple) |
| Mode lecture seule | Synchronisation entrante uniquement, aucune écriture vers la plateforme |

**Livrables.**

- Les deux adaptateurs.
- Une suite de **tests de contrat** commune aux trois adaptateurs, par port.
- Écrans de configuration de la correspondance.

**Invariants à tester.**

1. Aucune modification du cœur n'a été nécessaire (règle d'architecture et revue du diff).
2. Un même scénario de référence (besoin, tâche, branche, PR, fusion, déploiement) produit le même graphe canonique sur les trois plateformes.
3. En mode lecture seule, aucune requête d'écriture n'est émise vers la plateforme.
4. Les trois adaptateurs passent la même suite de tests de contrat.

**Démo.** Un même projet fictif suivi sur GitHub, GitLab et Azure DevOps, affiché dans une vue unifiée ; un montage mixte Azure Boards et GitHub.

**ADR attendus.**

- ADR-024 Bilan de validation du modèle canonique.
- ADR-025 Instance Azure DevOps de l'employeur en lecture seule, sous réserve de sa politique (D3).

**À comparer.** Les API des trois plateformes ; les connecteurs d'import de Plane et d'OpenProject.

**Points d'attention.** Si le cœur doit changer, ce n'est pas un échec : c'est le but du niveau. Le changement est documenté dans l'ADR-024 et répercuté sur GitHub.

**Hors périmètre.** Jira, Bitbucket, Gitea (adaptateurs futurs possibles).

---

## 11. N8 - Orchestration

**Objectif.** Faire découper une feature par un orchestrateur, faire approuver le plan par un humain, puis répartir et lancer les tâches entre plusieurs agents, avec des garde-fous.

**Prérequis.** N6 et N7.

**Primitives.**

| Primitive | Description |
|---|---|
| Plan | Découpage proposé par un orchestrateur : tâches, dépendances, exécutants suggérés, budget estimé |
| Approbation du plan | Point de validation avant tout lancement |
| Sous-exécution | Run délégué, relié par `delegue_a` |
| File d'attente | Tâches prêtes à être lancées, ordonnées par priorité et dépendances |
| Lanceur | Adaptateur qui démarre un agent : outil en ligne de commande sans interface, assignation d'une issue à un agent de la plateforme |
| Isolation | Une branche (ou un worktree) par sous-agent |
| Budget | Plafond de coût et de durée par tâche et par feature |
| Repli | Relance avec un autre agent après un échec |

**Livrables.**

- Module `orchestration`.
- Lanceurs pour au moins deux agents.
- Écrans : plan proposé, approbation, arbre des exécutions en temps réel, budget consommé.

**Invariants à tester.**

1. Aucun sous-agent ne démarre avant l'approbation du plan quand la politique l'exige.
2. Le budget d'une tâche n'est jamais dépassé : l'exécution est arrêtée avant.
3. Deux sous-agents n'écrivent jamais sur la même branche.
4. L'arbre des exécutions est sans cycle.
5. Une tâche n'est jamais marquée réussie si l'une de ses sous-exécutions obligatoires a échoué.
6. Une tâche n'est lancée que si toutes ses dépendances `bloque` sont levées.

**Démo.** La feature « export des rapports » découpée par l'orchestrateur en trois tâches ; plan approuvé ; deux tâches confiées en parallèle à Claude Code et Codex, la troisième en attente de leurs résultats ; trois PR distinctes ; un échec relancé avec un autre agent.

**ADR attendus.**

- ADR-026 Modèle d'orchestration : orchestrateur central ou chorégraphie par événements.
- ADR-027 Où tournent les agents lancés (machine locale, runner dédié, cloud) et gestion de leurs secrets.
- ADR-028 Budgets, plafonds et garde-fous.

**À comparer.** Les modes multi-agents des outils de code ; les orchestrateurs de workflows (Temporal, Prefect) pour la reprise sur erreur.

**Points d'attention.** Un agent lancé automatiquement a accès à du code et à des secrets : environnement isolé, droits minimaux, budget plafonné.

**Hors périmètre.** Choix automatique de l'exécutant à partir des métriques (après N9).

---

## 12. N9 - Pilotage

**Objectif.** Mesurer la production (humains et agents), explorer la lignée de n'importe quel élément, et contrôler la conformité des livraisons.

**Prérequis.** N5 (métriques simples), N8 (métriques d'orchestration).

**Primitives.**

| Primitive | Description |
|---|---|
| Couche gold | Vues matérialisées calculées depuis le modèle canonique et le journal |
| Métriques de flux | Temps de cycle, délai de livraison, temps d'attente en revue, débit |
| Métriques d'exécutants | Taux de réussite, durée et coût par exécutant et par type de tâche |
| Métriques de coût | Coût par tâche, feature, projet, portefeuille, exécutant |
| Contrôle de conformité | Livraisons auxquelles il manque des preuves |
| Explorateur de lignée | Parcours ascendant et descendant depuis n'importe quel nœud |
| Calendrier et charge | Échéances, charge des humains et des agents |
| Export | Temps et coûts par projet, consommables par un autre module (CommerceHub, par exemple) |

**Livrables.**

- Module `analytics` et tableaux de bord.
- Explorateur de lignée graphique.
- Rapport de conformité.
- Option : attestations de build signées (in-toto) sur les déploiements.

**Invariants à tester.**

1. Toute métrique se recalcule à l'identique depuis le journal et le modèle canonique.
2. Les chiffres d'un tableau de bord sont égaux à ceux de la requête de référence.
3. Une livraison sans toutes ses preuves apparaît toujours dans le rapport de conformité.
4. Les métriques individuelles d'un humain ne sont visibles que selon les règles fixées par l'espace (mesure, pas surveillance).

**Démo.** Le coût et le temps de cycle de la feature « export des rapports », ventilés par exécutant ; l'explorateur de lignée remonte d'un commit en production jusqu'au besoin B-12 ; le rapport de conformité signale une livraison incomplète.

**ADR attendus.**

- ADR-029 Définition des métriques.
- ADR-030 Matérialisation et rafraîchissement de la couche gold.

**À comparer.** Indicateurs DORA ; analytique de Plane ; rapports d'Azure DevOps ; modèles de lignée d'OpenLineage et Marquez.

**Points d'attention.** Une métrique mal définie oriente mal les décisions : chaque métrique a une définition écrite et un exemple calculé à la main.

**Hors périmètre.** Prévisions par apprentissage automatique.

---

## 13. Versions et jalons

| Version | Niveaux | Nom | Ce qu'on peut faire |
|---|---|---|---|
| v0.1 | N0 à N2 | Carnet | Gérer tous ses projets et backlogs, avec historique et lignée de base |
| v0.3 | N3 à N5 | Atelier | Assigner aux agents, relier au code GitHub, exiger des preuves |
| v1.0 | N6 | Agents | Les agents travaillent seuls dans ProjectHub via MCP |
| v1.5 | N7 | Agnostique | GitHub, GitLab et Azure DevOps dans un même outil |
| v2.0 | N8 et N9 | Usine | Orchestration multi-agents et pilotage par la donnée |

```mermaid
flowchart LR
    V01[v0.1 Carnet] --> V03[v0.3 Atelier] --> V10[v1.0 Agents] --> V15[v1.5 Agnostique] --> V20[v2.0 Usine]
```

Pas de dates fixées : chaque niveau avance au rythme de la méthode, et la démo de fin de niveau fait foi.

## 14. ProjectHub construit avec ProjectHub

ProjectHub sert à se construire lui-même dès qu'il en est capable :

| Dès | Usage |
|---|---|
| v0.1 (N2) | Le backlog de ProjectHub, LearnHub et CommerceHub est géré dans ProjectHub, en local |
| v0.3 (N4) | Le dépôt de ProjectHub est connecté : la lignée de chaque fonctionnalité de ProjectHub est suivie |
| v0.3 (N5) | Les exécutions des agents qui codent ProjectHub sont déclarées, avec leurs preuves |
| v1.0 (N6) | Les agents prennent leurs tâches de ProjectHub directement par MCP |
| v2.0 (N8) | Les features de ProjectHub sont découpées et réparties par l'orchestrateur |

C'est le meilleur moyen de découvrir ce qui manque avant que quelqu'un d'autre l'utilise.

## 15. Registre des ADR prévus

| ADR | Niveau | Sujet | Décision de cadrage |
|---|---|---|---|
| ADR-001 | N0 | Monolithe modulaire et découpage en modules | |
| ADR-002 | N0 | Multi-utilisateurs et isolation par espace de travail | D4 |
| ADR-003 | N0 | Reprise du socle LearnHub | |
| ADR-004 | N1 | Portefeuille comme classification typée | |
| ADR-005 | N1 | Clés de projet, numérotation et alias | |
| ADR-006 | N2 | Stockage de la lignée dans PostgreSQL | D6 |
| ADR-007 | N2 | Journal d'événements | |
| ADR-008 | N2 | Catégories canoniques et statuts configurables | |
| ADR-009 | N2 | Ordre manuel par indexation fractionnaire | |
| ADR-010 | N3 | Exécutant polymorphe | |
| ADR-011 | N3 | Catalogue des spécialités | |
| ADR-012 | N4 | Sources de vérité par champ | D1 |
| ADR-013 | N4 | Ordre des adaptateurs et périmètre GitHub | D5 |
| ADR-014 | N4 | GitHub App plutôt que jeton personnel | |
| ADR-015 | N4 | File de tâches de fond | |
| ADR-016 | N4 | Conventions de branches, commits et PR | |
| ADR-017 | N5 | Machine à états des exécutions | |
| ADR-018 | N5 | Politiques de livraison | |
| ADR-019 | N5 | Mesure du coût des exécutions | |
| ADR-020 | N5 | Conservation des journaux d'agents | |
| ADR-021 | N6 | Suivi des agents sans lancement en v1 | D2 |
| ADR-022 | N6 | Serveur MCP : périmètre et versionnement | |
| ADR-023 | N6 | Autorisation des agents | |
| ADR-024 | N7 | Bilan de validation du modèle canonique | |
| ADR-025 | N7 | Instance de l'employeur en lecture seule | D3 |
| ADR-026 | N8 | Modèle d'orchestration | |
| ADR-027 | N8 | Exécution des agents lancés et secrets | |
| ADR-028 | N8 | Budgets et garde-fous | |
| ADR-029 | N9 | Définition des métriques | |
| ADR-030 | N9 | Couche gold | |

## 16. Questions ouvertes par niveau

| Question (reprise de la vision et de la traçabilité) | Se tranche en |
|---|---|
| Faut-il gérer les besoins et briefs dans ProjectHub ou les relier à des documents externes ? Un nœud par version de brief ? | N2 |
| Quelles spécialités retenir, liste fixe ou extensible ? | N3 (ADR-011) |
| Jusqu'où suivre les commits : tous, ou seulement ceux qui portent une référence ? | N4 |
| Comment traiter un historique Git réécrit ? | N4 |
| Comment mesurer le coût quand l'outil ne l'expose pas ? | N5 (ADR-019) |
| Quel niveau de détail garder des journaux d'agents, et combien de temps ? | N5 (ADR-020) |
| Quelles preuves pour une tâche réalisée hors de tout dépôt (conception, design, recherche) ? | N5 |
| Signer les preuves dès N5, ou attendre N9 ? | N5, à confirmer en N9 |
| Durée de conservation de la couche bronze ? | N4, à confirmer en N9 |
