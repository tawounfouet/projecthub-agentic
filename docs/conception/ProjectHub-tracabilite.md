# ProjectHub - Traçabilité et lignée des tâches

> Comment ProjectHub relie un besoin à tout ce qui en découle, jusqu'au code en production, quelle que soit la plateforme (GitHub, GitLab, Azure DevOps).
> Document vivant, construit avec la méthode WebTech Forge.
> Documents liés : ProjectHub-vision.md, ProjectHub-feuille-de-route.md, ProjectHub-architecture.md, ProjectHub-modelisation.md, ProjectHub-interfaces.md, ProjectHub-ecrans.md.

---

## Comment lire ce document

- La **section 1** pose le principe et la chaîne complète.
- La **section 2** détaille chaque maillon de la chaîne et ses métadonnées.
- La **section 3** décrit le modèle de lignée sous forme de graphe.
- Les **sections 4 et 5** décrivent le modèle canonique, les adaptateurs et la synchronisation avec les plateformes.
- Les **sections 6 à 8** couvrent ce qui rend la lignée automatique et fiable : conventions, preuves, journal d'événements.
- Les **sections 9 et 10** montrent un exemple de bout en bout et les requêtes de lignée types.
- Les **sections 11 à 13** traitent de la sécurité, du découpage par niveau et des références.

**Règle de vérité** : ce document décrit l'intention. Dès que le modèle existe dans le code, le schéma de base de données et la spécification OpenAPI font foi, et ce document est mis à jour dans le même commit.

Les exemples (identifiants, noms, numéros) sont fictifs.

## Sommaire

1. Le principe
2. Les maillons de la chaîne
3. Le modèle de lignée : un graphe
4. Le modèle canonique et les adaptateurs
5. La synchronisation avec les plateformes
6. Les conventions qui rendent la lignée automatique
7. Les preuves
8. Le journal d'événements
9. Exemple de bout en bout : PH-142
10. Les requêtes de lignée
11. Sécurité et confidentialité
12. Découpage par niveau
13. Références
14. Questions ouvertes

---

## 1. Le principe

La traçabilité de ProjectHub, c'est du **data lineage appliqué au travail logiciel**. Au lieu de suivre une donnée d'une source jusqu'à un tableau de bord, on suit une intention, du besoin exprimé jusqu'au commit déployé.

Le test de réussite : toute livraison doit pouvoir répondre aux sept questions suivantes.

| Question | Ce que ProjectHub conserve |
|---|---|
| Pourquoi ? | Le besoin, le brief, la décision (ADR) |
| Quoi ? | Le work item et ses critères d'acceptation |
| Qui ? | L'exécutant : humain, agent, modèle, orchestrateur |
| Comment ? | Les exécutions, leurs journaux, leur durée, leur coût |
| Où ? | Le dépôt, la branche, les commits, la PR, la branche cible |
| Quand ? | Chaque événement horodaté, dans un journal immuable |
| Avec quelle preuve ? | Tests, revues, logs de CI, déploiements, validations |

### 1.1 La chaîne complète

```
 Besoin -> Brief -> Décision (ADR)
                        |
                        v
            Epic -> Feature -> Story -> Tâche
                                          |
                        Assignation (humain, agent, orchestrateur)
                                          |
                        Exécution 1, 2, ... (runs)
                                          |
             Branche -> Commits -> PR -> Revue -> Fusion (develop, main)
                                                        |
                                    Pipeline -> Déploiement dev -> recette -> prod
                                          
 À chaque maillon : des preuves (tests, logs, approbations, captures, validations)
```

### 1.2 Trois idées de conception

1. **Un modèle pivot et des adaptateurs** : ProjectHub a son propre modèle ; chaque plateforme y est traduite par un adaptateur (section 4).
2. **La lignée est un graphe** : des nœuds typés reliés par des liens typés, chacun avec sa provenance (section 3).
3. **Les preuves conditionnent les transitions** : un statut ne se franchit qu'avec les preuves exigées (section 7).

## 2. Les maillons de la chaîne

Pour chaque maillon : ce qu'il représente, ses principales métadonnées, qui fait foi, et comment il est relié au maillon précédent.

| Maillon | Ce qu'il représente | Métadonnées principales | Fait foi | Relié par |
|---|---|---|---|---|
| **Besoin** | Un problème ou une envie, avant toute solution | Titre, description, demandeur, date, source (client, idée, incident) | ProjectHub | Saisie manuelle |
| **Brief** | La formalisation du besoin | Contexte, objectif, contraintes, critères de succès, version | ProjectHub | Lien manuel vers le besoin |
| **Décision (ADR)** | Un choix structurant | Titre, statut, contexte, décision, conséquences, lien vers le fichier ADR | ProjectHub ou dépôt | Lien manuel |
| **Epic, feature, story** | Les niveaux de découpage | Type, titre, description, critères d'acceptation, priorité, estimation, parent | ProjectHub (synchronisé) | Relation parent-enfant |
| **Tâche** | L'unité de travail confiée à un exécutant | Clé (`PH-142`), titre, objectif, contexte, critères d'acceptation, priorité, estimation, échéance, statut, spécialité requise, preuves attendues | ProjectHub (synchronisé) | Relation parent-enfant |
| **Assignation** | Le fait de confier une tâche | Exécutant, assigné par, date, motif, fin d'assignation | ProjectHub | Créée par l'utilisateur ou l'orchestrateur |
| **Exécution (run)** | Une tentative de réalisation | Exécutant, outil, modèle, début, fin, durée, statut (en cours, réussie, échouée, abandonnée), tokens, coût, journal, résumé, exécution parente (pour les sous-agents) | ProjectHub | Déclarée par l'agent (API, MCP) ou l'utilisateur |
| **Branche** | La branche de travail | Dépôt, nom, branche de base, créée par, date, dernier commit | Plateforme | Convention de nommage, lien explicite |
| **Commit** | Un changement de code | SHA, message, auteur, co-auteurs, date, trailers (`Refs`, `Agent`, `Model`, `Run`), fichiers modifiés (nombre) | Plateforme | Trailers, mention dans le message, branche |
| **Pull request** | La demande de fusion | Numéro, titre, description, auteur, branche source, branche cible, statut, date d'ouverture, de fusion, de fermeture | Plateforme | Mots-clés de fermeture, branche, lien explicite |
| **Revue** | L'examen d'une PR | Relecteur (humain ou agent), décision (approuvé, changements demandés, commenté), date, nombre de commentaires | Plateforme | Appartient à la PR |
| **Fusion** | L'intégration dans une branche dédiée | SHA de fusion, branche cible, stratégie (merge, squash, rebase), date, auteur | Plateforme | Appartient à la PR |
| **Pipeline** | L'exécution de la CI/CD | Identifiant, outil (Actions, GitLab CI, Azure Pipelines), SHA, statut, durée, étapes, résultats de tests | Plateforme | SHA du commit |
| **Déploiement** | La mise en service dans un environnement | Environnement (dev, recette, prod), version ou SHA, statut, date, déclenché par | Plateforme | Pipeline, SHA |
| **Preuve** | L'attestation qu'une étape est accomplie | Type, produite par, date, empreinte (hash), emplacement, étape attestée | ProjectHub | Rattachée à un maillon |

Deux règles transversales :

- **Rien n'est écrasé.** Un changement de statut, de priorité ou d'assignation crée un événement dans le journal (section 8) ; l'état courant n'est qu'une vue de l'historique.
- **Chaque objet externe garde sa référence.** Plateforme, identifiant externe, URL, date de dernière synchronisation et payload brut (section 4.3).

## 3. Le modèle de lignée : un graphe

### 3.1 Pourquoi un graphe plutôt que des colonnes

Stocker `branche`, `pr` et `commit` comme des colonnes de la table des tâches casse dès que la réalité s'écarte du cas simple :

- une tâche a deux PR (une première fermée, une seconde fusionnée) ;
- une PR couvre trois tâches ;
- un commit est cherry-pické dans une branche de correctif ;
- une tâche a été réalisée par un agent puis reprise par un humain ;
- une PR est relue par un agent puis par un humain.

Le graphe absorbe tous ces cas sans changer de schéma.

### 3.2 Les nœuds

Les nœuds sont les objets métier eux-mêmes (chacun a sa table) : besoin, brief, décision, work item, assignation, exécution, exécutant, dépôt, branche, commit, pull request, revue, pipeline, déploiement, environnement, preuve.

### 3.3 Les liens typés

| Lien | De | Vers | Cardinalité | Exemple |
|---|---|---|---|---|
| `formalise` | Brief | Besoin | n-1 | Le brief v2 formalise le besoin B-12 |
| `motive` | Besoin ou décision | Work item | n-n | Le besoin B-12 motive l'epic E-3 |
| `decoupe_en` | Work item | Work item | 1-n | La feature F-8 est découpée en tâches |
| `bloque` | Work item | Work item | n-n | PH-140 bloque PH-142 |
| `assigne_a` | Work item | Exécutant | n-n (dans le temps) | PH-142 assignée à Claude Code |
| `execute` | Exécution | Work item | n-1 | Le run 8f3a exécute PH-142 |
| `delegue_a` | Exécution | Exécution | 1-n | L'orchestrateur délègue à deux sous-agents |
| `pour_le_compte_de` | Exécutant | Exécutant | n-1 | Un agent agit pour le compte de Thomas |
| `a_produit` | Exécution | Branche, commit, PR, preuve | 1-n | Le run 8f3a a produit 3 commits |
| `implemente` | Branche, commit ou PR | Work item | n-n | La PR #45 implémente PH-142 |
| `contient` | Branche ou PR | Commit | 1-n | La PR #45 contient 3 commits |
| `revise` | Revue | Pull request | n-1 | Revue de Thomas sur la PR #45 |
| `fusionne_dans` | Pull request | Branche | n-1 | La PR #45 fusionnée dans `develop` |
| `construit` | Pipeline | Commit | n-1 | Le pipeline 912 construit le commit `a1b2c3d` |
| `deploie_sur` | Déploiement | Environnement | n-1 | Déploiement de `a1b2c3d` en recette |
| `atteste` | Preuve | N'importe quel nœud | n-1 | Le rapport de tests atteste le pipeline 912 |

### 3.4 La provenance des liens

Chaque lien dit **comment il a été établi**, ce qui donne son niveau de confiance :

| Provenance | Exemple | Confiance |
|---|---|---|
| `declare` | L'utilisateur relie la PR à la tâche dans l'interface | Haute |
| `api_agent` | Un agent déclare son résultat via l'API ou MCP | Haute |
| `plateforme` | La plateforme fournit le lien (lien Development dans Azure DevOps, sous-issue GitHub) | Haute |
| `trailer` | Trailer `Refs: PH-142` dans un commit | Haute |
| `mot_cle` | `Closes #44` ou `AB#6789` dans une description | Moyenne à haute |
| `convention_branche` | Branche `feat/PH-142-export-csv` | Moyenne |
| `inference` | Commit sans référence, sur une branche déjà liée | Faible |

Un lien de faible confiance est affiché comme suggestion, à confirmer.

### 3.5 Schéma conceptuel

```mermaid
erDiagram
    WORK_ITEM ||--o{ ASSIGNMENT : "est assigné via"
    EXECUTOR ||--o{ ASSIGNMENT : "reçoit"
    WORK_ITEM ||--o{ RUN : "est exécuté par"
    EXECUTOR ||--o{ RUN : "réalise"
    RUN ||--o{ RUN : "délègue à"
    LINEAGE_EDGE }o--|| LINEAGE_NODE : "part de"
    LINEAGE_EDGE }o--|| LINEAGE_NODE : "arrive à"
    LINEAGE_NODE ||--o{ EXTERNAL_REF : "a pour équivalent"
    LINEAGE_NODE ||--o{ EVIDENCE : "est attesté par"
    LINEAGE_NODE ||--o{ EVENT : "a pour historique"

    LINEAGE_NODE {
        uuid id
        string node_type
        uuid object_id
    }
    LINEAGE_EDGE {
        uuid id
        string edge_type
        uuid source_node_id
        uuid target_node_id
        string provenance
        string confidence
        timestamp established_at
    }
    EXTERNAL_REF {
        uuid id
        string provider
        string external_id
        string url
        jsonb raw_payload
        timestamp synced_at
    }
    EVIDENCE {
        uuid id
        string evidence_type
        string storage_key
        string sha256
        timestamp produced_at
    }
    EVENT {
        bigint seq
        string event_type
        jsonb payload
        timestamp occurred_at
    }
```

`LINEAGE_NODE` est un registre léger : il donne une identité commune à des objets qui vivent dans des tables différentes (work item, commit, PR...), pour que les liens puissent les relier tous. L'ERD complet viendra dans le document de modélisation.

### 3.6 Choix de stockage (à acter dans l'ADR de N2)

| Option | Pour | Contre |
|---|---|---|
| **PostgreSQL, table d'arêtes + requêtes récursives** (proposé) | Une seule base, transactions, volumes modestes, SQL connu | Parcours profonds moins naturels |
| Tables de jointure dédiées par type de lien | Intégrité référentielle stricte | Une table par lien, schéma rigide |
| Base orientée graphe (Neo4j) | Parcours naturels | Deuxième base à exploiter et à synchroniser |
| Extension Apache AGE sur PostgreSQL | Requêtes graphe dans PostgreSQL | Dépendance supplémentaire, à évaluer |

### 3.7 Grille de lecture : W3C PROV et OpenLineage

| W3C PROV | OpenLineage | ProjectHub |
|---|---|---|
| Entity | Dataset | Artefact : brief, commit, PR, build, preuve |
| Activity | Run | Exécution, revue, pipeline, déploiement |
| Agent | (producer) | Exécutant : humain, agent IA, orchestrateur |
| wasGeneratedBy | output | `a_produit` |
| wasAssociatedWith | job | `execute`, exécutant de l'exécution |
| actedOnBehalfOf | - | `pour_le_compte_de` |
| wasDerivedFrom | input | `motive`, `decoupe_en`, `implemente` |
| - | Facettes | Métadonnées extensibles par type de nœud (JSONB) |

Les **facettes** d'OpenLineage sont une bonne idée à reprendre : un socle de métadonnées commun à tous les nœuds, et des blocs extensibles par plateforme ou par outil, sans modifier le schéma.

## 4. Le modèle canonique et les adaptateurs

### 4.1 L'architecture

ProjectHub suit l'architecture hexagonale (ports et adaptateurs). Les adaptateurs jouent le rôle de **couche anti-corruption** au sens du DDD : ils empêchent le vocabulaire et les particularités d'une plateforme d'entrer dans le cœur.

```mermaid
flowchart TB
    subgraph Coeur["Coeur ProjectHub"]
        M[Modèle canonique]
        P1[Port : suivi du travail]
        P2[Port : code et revue]
        P3[Port : CI/CD et déploiements]
        M --- P1
        M --- P2
        M --- P3
    end

    subgraph Adaptateurs
        A1[Adaptateur GitHub]
        A2[Adaptateur GitLab]
        A3[Adaptateur Azure DevOps]
    end

    P1 --- A1
    P2 --- A1
    P3 --- A1
    P1 --- A2
    P2 --- A2
    P3 --- A2
    P1 --- A3
    P2 --- A3
    P3 --- A3

    A1 <--> GH[(API et webhooks GitHub)]
    A2 <--> GL[(API et webhooks GitLab)]
    A3 <--> ADO[(API et service hooks Azure DevOps)]
```

Trois ports, parce qu'une plateforme peut n'en couvrir qu'une partie : une équipe peut suivre son travail dans Azure Boards et héberger son code sur GitHub.

### 4.2 Correspondance des primitives

| Concept canonique | GitHub | GitLab | Azure DevOps |
|---|---|---|---|
| Espace de travail | Organisation ou compte | Groupe | Organisation |
| Projet | Repository, ou Project | Projet, groupe | Projet |
| Work item | Issue (types d'issues, sous-issues) | Issue, work item, epic, tâche | Work item (Epic, Feature, User Story ou PBI, Task, Bug selon le processus) |
| Hiérarchie | Sous-issues | Hiérarchie des work items, epics | Liens parent-enfant |
| Statut | Ouvert ou fermé, plus champ Status d'un Project | Ouvert ou fermé, plus listes de board ou statut | États configurables, classés en catégories (Proposed, In Progress, Resolved, Completed, Removed) |
| Planification | Milestone, itération d'un Project | Milestone, itération | Itération (iteration path), area path |
| Étiquettes | Labels | Labels | Tags |
| Champs personnalisés | Champs d'un Project | Selon l'offre | Champs du processus |
| Dépôt | Repository | Dépôt du projet | Repo Azure Repos |
| Demande de fusion | Pull request | Merge request | Pull request |
| Revue | Review (approve, request changes) | Approbations | Relecteurs et votes |
| Lien tâche vers code | Mots-clés `Closes #12`, branche liée depuis l'issue | Mots-clés `Closes #12` | Liens Development (branche, commit, PR, build), `AB#123` depuis GitHub |
| Pipeline | GitHub Actions (workflow run) | GitLab CI/CD (pipeline) | Azure Pipelines (run) |
| Déploiement | Environments, deployments | Environments, deployments | Environments, stages |
| Notifications entrantes | Webhooks | Webhooks | Service hooks |

Les fonctionnalités exactes dépendent parfois de l'offre ou du processus choisi (par exemple les epics GitLab ou les types de work items Azure DevOps) : chaque adaptateur documente ce qu'il couvre.

### 4.3 La référence externe et les identifiants

Chaque objet ProjectHub a :

- un **identifiant interne** (UUID) ;
- une **clé lisible** pour les work items : préfixe de projet + numéro (`PH-142`) ;
- zéro, une ou plusieurs **références externes**.

```json
{
  "work_item": "PH-142",
  "external_refs": [
    {
      "provider": "github",
      "kind": "issue",
      "external_id": "tawounfouet/projecthub#44",
      "url": "https://github.com/tawounfouet/projecthub/issues/44",
      "synced_at": "2027-01-12T09:14:00Z",
      "sync_direction": "bidirectionnel"
    },
    {
      "provider": "azure_devops",
      "kind": "work_item",
      "external_id": "6789",
      "url": "https://dev.azure.com/exemple/projet/_workitems/edit/6789",
      "synced_at": "2027-01-12T09:15:00Z",
      "sync_direction": "lecture_seule"
    }
  ]
}
```

Le payload brut de chaque objet est conservé (couche bronze, section 5.1) : si le modèle canonique évolue, on peut retraiter l'historique sans redemander les données aux plateformes.

### 4.4 Les statuts : catégories canoniques et statuts de projet

Les plateformes n'ont pas les mêmes statuts. ProjectHub distingue :

- des **catégories canoniques**, fixes, sur lesquelles reposent les règles et les métriques ;
- des **statuts de projet**, configurables, chacun rattaché à une catégorie.

| Catégorie canonique | Statuts de projet (exemple inspiré d'Azure DevOps) | GitHub | Azure DevOps |
|---|---|---|---|
| `a_faire` | Créé, Assigné | Ouvert, Status « Todo » | Proposed |
| `en_cours` | En développement | Ouvert, Status « In Progress » | In Progress |
| `en_revue` | En revue | PR ouverte | In Progress ou Resolved selon le processus |
| `en_livraison` | Déployé en dev, Déployé en recette | PR fusionnée, déploiement en cours | Resolved |
| `livre` | Déployé en prod | Fermé (completed) | Completed |
| `abandonne` | Abandonné | Fermé (not planned) | Removed |

La correspondance exacte est réglée par projet, dans l'adaptateur.

### 4.5 L'interface d'un adaptateur (esquisse)

```python
from typing import Protocol, Iterable
from datetime import datetime


class WorkTrackingPort(Protocol):
    """Suivi du travail : issues, work items, hiérarchie, statuts."""

    def list_work_items(self, project_ref: str, since: datetime | None) -> Iterable["CanonicalWorkItem"]: ...
    def get_work_item(self, external_id: str) -> "CanonicalWorkItem": ...
    def upsert_work_item(self, item: "CanonicalWorkItem") -> "ExternalRef": ...
    def map_status(self, provider_status: str) -> "StatusCategory": ...


class CodeReviewPort(Protocol):
    """Code et revue : branches, commits, demandes de fusion, revues."""

    def list_branches(self, repo_ref: str) -> Iterable["CanonicalBranch"]: ...
    def list_commits(self, repo_ref: str, branch: str, since: datetime | None) -> Iterable["CanonicalCommit"]: ...
    def get_merge_request(self, external_id: str) -> "CanonicalMergeRequest": ...


class DeliveryPort(Protocol):
    """CI/CD : pipelines et déploiements."""

    def list_pipeline_runs(self, repo_ref: str, sha: str) -> Iterable["CanonicalPipelineRun"]: ...
    def list_deployments(self, repo_ref: str, environment: str) -> Iterable["CanonicalDeployment"]: ...


class InboundEventsPort(Protocol):
    """Événements entrants : vérification et traduction des webhooks."""

    def verify_signature(self, headers: dict[str, str], body: bytes) -> bool: ...
    def to_canonical_events(self, headers: dict[str, str], body: bytes) -> list["CanonicalEvent"]: ...
```

Le contrat définitif viendra dans le document des interfaces.

**Critère de validation du modèle canonique (ADR de N7)** : le deuxième et le troisième adaptateur se branchent sans modification du cœur.

## 5. La synchronisation avec les plateformes

### 5.1 Une architecture médaillon

| Couche | Contenu | Rôle |
|---|---|---|
| **Bronze** | Événements bruts (webhooks) et réponses d'API, stockés tels quels avec leur date de réception | Rejouer, auditer, retraiter |
| **Silver** | Modèle canonique normalisé : work items, branches, commits, PR, pipelines, déploiements | Le cœur de ProjectHub |
| **Gold** | Graphe de lignée consolidé, métriques, vues de pilotage | Répondre aux sept questions, piloter |

```mermaid
flowchart LR
    W[Webhooks et service hooks] --> B[(Bronze : événements bruts)]
    R[Réconciliation périodique par API] --> B
    B --> N[Normalisation par adaptateur]
    N --> S[(Silver : modèle canonique)]
    S --> L[Résolution des liens de lignée]
    L --> G[(Gold : lignée et métriques)]
    S --> O[Sortie : mises à jour vers les plateformes]
```

### 5.2 Fiabilité

- **Webhooks + réconciliation.** Les webhooks peuvent être perdus ou retardés. Une réconciliation périodique par API rattrape les écarts.
- **Idempotence.** Chaque événement est identifié (identifiant de livraison fourni par la plateforme quand il existe, sinon empreinte du contenu) ; un événement reçu deux fois n'est traité qu'une fois.
- **Ordre.** Les événements peuvent arriver dans le désordre : on compare les dates de mise à jour de la plateforme avant d'écraser un état.
- **Signature.** Chaque webhook entrant est vérifié (secret partagé ou signature) avant d'être stocké.
- **Limites d'API.** Les adaptateurs respectent les quotas de chaque plateforme et reprennent après une attente.

### 5.3 Une seule source de vérité par champ

| Champ | Fait foi | Sens de synchronisation |
|---|---|---|
| Titre, description, critères d'acceptation | ProjectHub | ProjectHub vers plateforme |
| Priorité, estimation, échéance | ProjectHub | ProjectHub vers plateforme (si le champ existe) |
| Statut (catégorie) | ProjectHub, alimenté par les événements du code | Bidirectionnel avec règles |
| Assignation à un agent | ProjectHub | ProjectHub seulement (les plateformes ne connaissent pas les agents) |
| Exécutions, coûts, preuves | ProjectHub | ProjectHub seulement |
| Branches, commits, PR, revues, pipelines, déploiements | Plateforme | Plateforme vers ProjectHub |

En cas de conflit sur un champ bidirectionnel, la règle par défaut est « la dernière modification gagne », avec un événement de conflit dans le journal pour pouvoir revenir en arrière.

## 6. Les conventions qui rendent la lignée automatique

Sans conventions, il faudrait tout relier à la main. Avec elles, les adaptateurs relient tout seuls. ProjectHub fournit ces conventions aux agents via MCP, avec leur tâche.

### 6.1 Branches

```
<type>/<CLE>-<description-courte>

feat/PH-142-export-csv
fix/PH-150-statut-pr-fermee
chore/PH-151-maj-dependances
```

Types : `feat`, `fix`, `chore`, `docs`, `refactor`, `test`, `spike`.

### 6.2 Commits

Message au format Conventional Commits, suivi de trailers Git :

```
feat(export): ajouter l'export CSV des tâches

Ajoute le point d'API GET /work-items/export et le bouton dans la vue liste.

Refs: PH-142
Agent: claude-code
Model: claude-opus-5-5
Run: run_8f3a
Co-authored-by: Thomas Awounfouet <thomas@exemple.fr>
```

| Trailer | Rôle |
|---|---|
| `Refs` | Clé de la tâche (obligatoire) |
| `Agent` | Outil qui a produit le commit, si ce n'est pas un humain |
| `Model` | Modèle utilisé par l'agent |
| `Run` | Identifiant de l'exécution ProjectHub |
| `Co-authored-by` | Humain responsable du travail de l'agent (reconnu par GitHub et GitLab) |

### 6.3 Mots-clés de plateforme

Les adaptateurs reconnaissent aussi les conventions natives : `Closes #44` (GitHub, GitLab), `AB#6789` (lien de GitHub vers Azure Boards), mentions de work items dans Azure Repos.

### 6.4 Modèle de pull request

```markdown
## Tâche
PH-142 - Export CSV des tâches

## Ce qui change
- ...

## Critères d'acceptation
- [ ] L'export contient toutes les colonnes visibles de la vue
- [ ] Les caractères accentués sont correctement encodés

## Exécutant
- Agent : claude-code (claude-opus-5-5), run run_8f3a
- Responsable : Thomas

## Preuves
- [ ] Tests unitaires et d'intégration
- [ ] Capture de l'export
```

## 7. Les preuves

### 7.1 Types de preuves

| Type | Produite par | Stockage | Exemple |
|---|---|---|---|
| `resultats_tests` | Pipeline | R2 (rapport JUnit ou équivalent) | 142 tests, 0 échec |
| `couverture` | Pipeline | R2 | Couverture 87 % |
| `log_ci` | Pipeline | Lien vers la plateforme ou copie R2 | Journal du job de build |
| `revue` | Plateforme | Référence externe | Approbation de Thomas sur la PR #45 |
| `journal_agent` | Agent | R2 | Transcription ou résumé de l'exécution |
| `capture` | Humain ou agent | R2 | Capture d'écran de la fonctionnalité |
| `validation_metier` | Humain (client, PO) | ProjectHub | Recette validée le 14 janvier |
| `deploiement` | Plateforme | Référence externe | Déploiement réussi en production |
| `attestation_build` | Pipeline | R2 | Attestation de provenance (niveaux avancés) |

Chaque preuve stockée a une **empreinte SHA-256** calculée à la réception : on peut vérifier qu'elle n'a pas été modifiée depuis.

### 7.2 Les preuves conditionnent les transitions

Chaque projet définit une **politique de livraison** : les preuves exigées pour franchir chaque statut. C'est la *definition of done* transformée en règle vérifiée par le système.

```yaml
# politique-livraison.yaml (exemple pour un projet client)
transitions:
  vers_en_revue:
    exige:
      - pull_request_ouverte
      - resultats_tests: { echecs_max: 0 }
  vers_en_recette:
    exige:
      - revue_approuvee: { min: 1 }
      - revue_humaine_si_auteur_agent: true
  vers_en_prod:
    exige:
      - validation_metier
      - deploiement_recette_reussi
    validation_humaine: obligatoire
```

Selon le type de projet, la politique par défaut est plus ou moins stricte : très légère pour le Playground, stricte pour un projet client.

### 7.3 Les points de validation

Un point de validation est une transition qui exige une **décision humaine explicite**, enregistrée comme preuve (qui, quand, avec quel commentaire). Exemples : approuver le plan d'un orchestrateur avant qu'il lance des sous-agents, relire le code écrit par un agent, autoriser une mise en production.

## 8. Le journal d'événements

Tout changement produit un événement, ajouté à un journal **immuable** (on ajoute, on ne modifie jamais). L'état courant de chaque objet est une projection de ce journal.

| Événement | Données principales |
|---|---|
| `need.created` | Besoin, demandeur |
| `work_item.created` | Work item, parent, créé par |
| `work_item.status_changed` | Ancien statut, nouveau statut, cause (manuel, événement de code, règle) |
| `work_item.assigned` | Exécutant, assigné par |
| `run.started` | Exécution, exécutant, outil, modèle |
| `run.finished` | Statut, durée, tokens, coût |
| `link.established` | Type de lien, source, cible, provenance, confiance |
| `branch.created` | Dépôt, nom, référence externe |
| `merge_request.opened`, `merge_request.merged`, `merge_request.closed` | PR, branches, auteur |
| `review.submitted` | PR, relecteur, décision |
| `pipeline.finished` | SHA, statut, durée |
| `deployment.succeeded`, `deployment.failed` | Environnement, SHA |
| `evidence.added` | Type, empreinte, nœud attesté |
| `validation.granted`, `validation.denied` | Point de validation, décideur, commentaire |
| `sync.conflict` | Champ, valeur ProjectHub, valeur plateforme, résolution |

Le journal permet de reconstituer la **chronologie complète** d'une tâche, de rejouer l'historique après une évolution du modèle, et de calculer les métriques (temps de cycle, temps d'attente en revue) sans instrumentation supplémentaire.

## 9. Exemple de bout en bout : PH-142

**Contexte** : on veut pouvoir exporter les tâches d'une vue en CSV.

### 9.1 Chronologie

```mermaid
sequenceDiagram
    actor T as Thomas
    participant PH as ProjectHub
    participant CC as Claude Code
    participant CX as Codex
    participant GH as GitHub

    T->>PH: Crée le besoin B-12 et son brief
    T->>PH: Crée la story PH-141 et la tâche PH-142
    T->>PH: Assigne PH-142 à Claude Code
    CC->>PH: Lit la tâche et les conventions (MCP)
    CC->>PH: Démarre le run run_7c21
    CC->>PH: Termine run_7c21 : échec (tests rouges)
    T->>PH: Réassigne PH-142 à Codex
    CX->>PH: Démarre le run run_8f3a
    CX->>GH: Crée feat/PH-142-export-csv et pousse 3 commits
    GH-->>PH: Webhook : branche et commits (Refs: PH-142)
    PH->>PH: Statut : en développement
    CX->>GH: Ouvre la PR #45 avec Closes #44 (issue liée)
    GH-->>PH: Webhook : PR ouverte, CI au vert
    PH->>PH: Statut : en revue (preuves présentes)
    CX->>PH: Termine run_8f3a : succès, coût et journal joints
    T->>GH: Approuve la PR #45
    GH-->>PH: Webhook : revue approuvée, PR fusionnée dans develop
    GH-->>PH: Webhook : déploiement réussi en recette
    PH->>PH: Statut : déployé en recette
    T->>PH: Valide la recette (point de validation)
    GH-->>PH: Webhook : déploiement réussi en production
    PH->>PH: Statut : déployé en prod (livré)
```

### 9.2 Le graphe de lignée obtenu

```mermaid
flowchart LR
    B[Besoin B-12] --> BR[Brief v1]
    B --> S[Story PH-141]
    S --> T[Tâche PH-142]
    T --> A1[Assignation : Claude Code]
    T --> A2[Assignation : Codex]
    R1[Run run_7c21 : échec] --> T
    R2[Run run_8f3a : succès] --> T
    R2 --> BRA[Branche feat/PH-142-export-csv]
    BRA --> C1[Commit a1b2c3d]
    BRA --> C2[Commit d4e5f6a]
    BRA --> C3[Commit 7b8c9d0]
    PR[PR 45] --> T
    PR --> C1
    PR --> C2
    PR --> C3
    REV[Revue : Thomas, approuvée] --> PR
    PR --> DEV[Fusion dans develop]
    PIPE[Pipeline 912] --> C3
    DEPR[Déploiement recette] --> PIPE
    DEPP[Déploiement prod] --> PIPE
    P1[Preuve : tests] --> PIPE
    P2[Preuve : journal de Codex] --> R2
    P3[Preuve : validation recette] --> DEPR
```

### 9.3 Les sept questions pour PH-142

| Question | Réponse |
|---|---|
| Pourquoi ? | Besoin B-12, formalisé par le brief v1 |
| Quoi ? | Tâche PH-142, story PH-141, critères d'acceptation |
| Qui ? | Codex (après un échec de Claude Code), pour le compte de Thomas ; revue par Thomas |
| Comment ? | 2 exécutions, durée totale et coût cumulé, journaux joints |
| Où ? | Dépôt `projecthub`, branche `feat/PH-142-export-csv`, 3 commits, PR #45 fusionnée dans `develop` |
| Quand ? | Chronologie complète dans le journal, du besoin au déploiement en production |
| Avec quelle preuve ? | Tests au vert, revue approuvée, validation de recette, déploiements réussis |

## 10. Les requêtes de lignée

### 10.1 Questions types

| Question | Sens de parcours |
|---|---|
| Qu'est-ce qui est en production pour ce besoin ? | Descendant, du besoin vers les déploiements |
| De quel besoin vient ce commit ? | Ascendant, du commit vers le besoin |
| Quelles tâches sont touchées par cette PR ? | Voisinage de la PR |
| Quel agent et quel modèle ont produit ce code ? | Du commit vers l'exécution |
| Combien a coûté cette feature, par exécutant ? | Descendant, puis agrégation sur les exécutions |
| Quelles tâches livrées n'ont pas toutes leurs preuves ? | Contrôle de conformité |

### 10.2 Exemple : remonter d'un commit jusqu'au besoin

```sql
WITH RECURSIVE ascendants AS (
    -- point de départ : le nœud du commit
    SELECT n.id, n.node_type, n.object_id, 0 AS profondeur
    FROM lineage_node n
    JOIN git_commit c ON c.id = n.object_id
    WHERE n.node_type = 'commit' AND c.sha = 'a1b2c3d'

    UNION ALL

    -- on remonte les liens qui mènent vers l'amont
    SELECT parent.id, parent.node_type, parent.object_id, a.profondeur + 1
    FROM ascendants a
    JOIN lineage_edge e
      ON (e.edge_type IN ('contient', 'a_produit') AND e.target_node_id = a.id)
      OR (e.edge_type IN ('implemente', 'execute') AND e.source_node_id = a.id)
      OR (e.edge_type IN ('motive', 'decoupe_en') AND e.target_node_id = a.id)
    JOIN lineage_node parent
      ON parent.id = CASE
           WHEN e.target_node_id = a.id THEN e.source_node_id
           ELSE e.target_node_id
         END
    WHERE a.profondeur < 10
)
SELECT DISTINCT node_type, object_id, profondeur
FROM ascendants
ORDER BY profondeur;
```

La requête est volontairement générique pour illustrer le principe ; en pratique, chaque type de lien aura un sens « amont » défini une fois pour toutes, et les parcours fréquents seront matérialisés dans la couche gold.

## 11. Sécurité et confidentialité

- **Métadonnées, pas le code.** ProjectHub stocke des références, des messages, des statistiques (nombre de fichiers, de lignes), pas le contenu du code.
- **Payloads bruts.** Ils peuvent contenir des données sensibles (descriptions, noms, adresses e-mail) : accès restreint, durée de conservation définie.
- **Jetons d'accès.** Portée minimale, chiffrés au repos, renouvelables. Pour GitHub, préférer une GitHub App à un jeton personnel ; pour Azure DevOps et GitLab, des jetons limités aux projets concernés.
- **Données de l'employeur.** Aucun import depuis l'instance Azure DevOps d'une entreprise sans vérification préalable de sa politique de sécurité et de confidentialité.
- **Journaux d'agents.** Une transcription peut contenir des secrets ou des données personnelles : filtrage des secrets avant stockage, et choix du niveau de détail (transcription, résumé ou lien).
- **Mesure, pas surveillance.** Les métriques servent à choisir le bon exécutant pour le bon travail, pas à surveiller des personnes.

## 12. Découpage par niveau

| Niveau | Ce qui arrive de ce document |
|---|---|
| N2 | Nœuds et liens de base (besoin, brief, work items, `motive`, `decoupe_en`, `bloque`), journal d'événements, catégories de statuts |
| N3 | Exécutants, assignations, lien `assigne_a`, `pour_le_compte_de` |
| N4 | Adaptateur GitHub, couches bronze et silver, branches, commits, PR, revues, pipelines, déploiements, conventions, provenance des liens |
| N5 | Exécutions, preuves, empreintes, politiques de livraison, points de validation |
| N6 | Conventions et contexte servis aux agents par MCP, déclaration des exécutions par API |
| N7 | Adaptateurs Azure DevOps et GitLab, validation du modèle canonique |
| N8 | Lien `delegue_a`, lignée des sous-agents |
| N9 | Couche gold, requêtes de lignée, métriques, contrôle de conformité, attestations de build |

## 13. Références

| Référence | Ce qu'on y lit |
|---|---|
| W3C PROV (PROV-DM, PROV-O) | Modèle de provenance : entités, activités, agents, délégation |
| OpenLineage | Jobs, runs, datasets, facettes extensibles, événements de début et de fin |
| SLSA | Niveaux de garantie de la chaîne de build, provenance |
| in-toto | Attestations signées des étapes d'une chaîne logicielle |
| Conventional Commits | Format des messages de commit |
| Documentation `git interpret-trailers` | Trailers Git |
| API et webhooks GitHub, GitLab, Azure DevOps | Objets, événements, liens entre tâches et code |
| Code des intégrations de Plane | Synchronisation avec GitHub et import depuis d'autres outils |
| Domain-Driven Design (Evans) | Couche anti-corruption, contextes délimités |
| Architecture hexagonale (Cockburn) | Ports et adaptateurs |

## 14. Questions ouvertes

1. Faut-il un nœud distinct pour chaque version d'un brief, ou un seul nœud avec un historique ?
2. Jusqu'où suivre les commits : tous, ou seulement ceux qui portent une référence de tâche ?
3. Comment représenter une tâche réalisée hors de tout dépôt (conception, design, recherche) : quelles preuves exiger ?
4. Quelle durée de conservation pour la couche bronze et les journaux d'agents ?
5. Faut-il signer les preuves (in-toto) dès N5, ou attendre N9 ?
6. Comment traiter un historique Git réécrit (rebase, force push) qui fait disparaître des commits déjà liés ?
