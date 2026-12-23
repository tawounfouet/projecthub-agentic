# ProjectHub - Vision

> L'atelier de production logicielle où humains et agents IA travaillent ensemble, avec une traçabilité complète du besoin jusqu'au code en production.
> Document vivant, construit avec la méthode WebTech Forge (WebTech Solutions).
> Documents liés : ProjectHub-tracabilite.md, ProjectHub-feuille-de-route.md, ProjectHub-architecture.md, ProjectHub-modelisation.md, ProjectHub-interfaces.md, ProjectHub-ecrans.md.

---

## Sommaire

1. La vision en une phrase
2. Le constat de départ
3. La philosophie : la manufacture d'épingles appliquée au logiciel
4. Les usages à couvrir
5. Les principes directeurs
6. Les sept questions de la traçabilité
7. Glossaire
8. Vue d'ensemble du système
9. Périmètre : ce que ProjectHub est, et ce qu'il n'est pas
10. Décisions de cadrage
11. Aperçu des niveaux (N0 à N9)
12. Méthode WebTech Forge et références à étudier
13. Conventions de nommage
14. Questions ouvertes

---

## 1. La vision en une phrase

**ProjectHub est l'atelier de production logicielle de WebTech Solutions : chaque tâche du cycle de vie logiciel est confiée à l'exécutant le plus spécialisé pour elle, humain ou agent IA, avec un humain qui garde la main aux moments clés, et chaque livraison garde la trace complète de son origine.**

ProjectHub n'est pas un clone de Jira, de Plane ou d'Azure Boards. Il reprend leurs primitives, s'y branche, et ajoute ce qu'aucun d'eux ne traite comme un concept de premier rang : l'agent IA comme exécutant, l'exécution comme objet suivi, et la lignée complète de chaque tâche.

## 2. Le constat de départ

Le quotidien d'un développeur en 2026 mélange trois réalités que les outils de gestion de projet traitent séparément.

**Plusieurs portefeuilles de projets.** Projets personnels, projets d'école, projets clients, R&D de WebTech Solutions, expérimentations du Playground, et projets data en entreprise. Ils vivent dans des outils différents : GitHub, GitLab, Azure DevOps.

**Plusieurs outils de suivi, chacun avec ses primitives.** En entreprise, des work items Azure DevOps (epic, feature, user story, tâche) avec un workflow lié aux branches et aux environnements. À titre personnel, des issues GitHub et un GitHub Project. Chaque outil a son vocabulaire, ses statuts et sa façon de relier une tâche au code.

**De nouveaux exécutants : les agents IA.** Une tâche n'est plus seulement réalisée par un humain. Elle peut être confiée à un agent de code (Claude Code, Codex, OpenCode, Antigravity, GitHub Copilot), qui utilise un modèle donné, parfois sous la conduite d'un orchestrateur qui répartit le travail entre des sous-agents. Certaines tâches prennent cinq minutes, d'autres plusieurs heures. L'interaction n'est plus humain-machine mais humain-IA-machine, avec un humain dans la boucle.

Aucun outil courant ne répond simplement aux questions qui en découlent : quel agent a écrit ce code, avec quel modèle, combien cela a coûté, qui l'a relu, et de quel besoin il provient.

## 3. La philosophie : la manufacture d'épingles appliquée au logiciel

Dans *La Richesse des nations* (1776), Adam Smith décrit une manufacture d'épingles. Un ouvrier seul, qui ferait toutes les opérations, produirait à peine quelques épingles par jour. Une dizaine d'ouvriers qui se partagent les opérations (tirer le fil, le couper, l'appointer, faire la tête) en produisent des milliers chacun. Smith attribue ce gain à trois causes : la dextérité acquise sur une opération précise, le temps gagné à ne pas passer d'une tâche à l'autre, et les outils conçus pour chaque opération.

ProjectHub transpose cette idée à la production logicielle :

| Manufacture d'épingles | Atelier de production logicielle |
|---|---|
| Une opération précise (couper, appointer) | Une tâche bien définie du SDLC (concevoir, coder, relire, tester, documenter, déployer) |
| Un ouvrier spécialisé | Un exécutant spécialisé : humain ou agent IA |
| La dextérité acquise | La spécialité de l'exécutant, mesurée par ses résultats |
| L'enchaînement des postes | Le workflow, qui fait circuler le travail d'un exécutant à l'autre |
| Le contremaître | L'humain dans la boucle, aux points de validation |
| Les épingles produites | Des incréments logiciels livrés, avec leurs preuves |

Deux conditions rendent cette division du travail efficace, et ProjectHub doit les garantir :

1. **Un découpage net.** Une tâche confiée à un agent doit être autoportante : objectif, contexte, critères d'acceptation, preuves attendues.
2. **Une orchestration fiable.** Le passage d'un exécutant à l'autre doit être visible, tracé et contrôlé.

## 4. Les usages à couvrir

### 4.1 Le portefeuille personnel (cœur de la v1)

| Type de projet | Exemples | Particularités |
|---|---|---|
| Personnel | LearnHub, CommerceHub, ProjectHub | Dépôts GitHub, agents IA très présents |
| École | Projets de formation | Échéances fixes, livrables évalués |
| Client | Missions WebTech Solutions | Engagements, délais, recette par le client |
| R&D | Recherche WebTech Solutions | Hypothèses, résultats, décisions |
| Playground | Tests de concepts, pratique | Éphémère, peu de formalisme |

Le type de projet influence les réglages par défaut : niveau de formalisme du workflow, preuves exigées, présence d'une recette client.

### 4.2 Le travail en entreprise

Projets data en équipe (environ 12 personnes aux profils variés : salariés internes, consultants internes et externes, alternants), avec des work items Azure DevOps. Le workflow observé sert de modèle de référence :

```
Créé -> Assigné -> En développement -> En revue -> Déployé en dev -> Déployé en recette -> Déployé en prod
```

ProjectHub ne remplace pas Azure DevOps dans l'entreprise. Il peut au mieux afficher les work items assignés à l'utilisateur à côté de ses autres projets, sous réserve de ce que la politique de l'entreprise autorise (voir section 10).

### 4.3 Les agents IA

Les agents sont des utilisateurs de ProjectHub à part entière. Ils lisent la tâche qui leur est confiée, ses critères et son contexte, puis mettent à jour son statut et joignent leurs résultats, via l'API et un serveur MCP.

## 5. Les principes directeurs

**P1. L'exécutant est polymorphe.** Une tâche est assignée à un exécutant, qui peut être un humain, un agent IA (outil + modèle) ou un orchestrateur qui délègue à des sous-agents. Tous ont des spécialités.

**P2. La tâche et son exécution sont deux objets distincts.** La tâche dit quoi faire. L'exécution (run) dit qui l'a fait, comment, en combien de temps, pour quel coût et avec quel résultat. Une tâche peut avoir plusieurs exécutions.

**P3. Le workflow suit le code.** Les statuts se déduisent des événements Git et CI/CD (branche créée, PR ouverte, PR fusionnée, déploiement réussi). On ne déplace pas les cartes à la main quand le code dit déjà où en est la tâche.

**P4. L'humain dans la boucle est explicite.** Les points de validation (approuver un plan, relire une PR, autoriser un déploiement) sont modélisés et réglables projet par projet.

**P5. Les agents sont des clients de l'API.** Tout ce qu'un humain fait dans l'interface, un agent autorisé peut le faire par l'API ou par MCP.

**P6. ProjectHub est agnostique de la plateforme.** Un modèle canonique au centre, des adaptateurs pour GitHub, GitLab et Azure DevOps autour. Le cœur ne sait jamais à quelle plateforme il parle.

**P7. Chaque tâche garde sa lignée complète.** Du besoin à la production : brief, work items, assignations, exécutions, branches, commits, PR, revues, pipelines, déploiements, preuves.

**P8. Les preuves conditionnent les transitions.** Un statut ne peut être franchi que si les preuves exigées sont présentes. La *definition of done* devient une règle vérifiée par le système.

**P9. Le pilotage se fait par la donnée.** Temps de cycle, débit, coût par tâche, taux de réussite par exécutant et par type de tâche : les chiffres disent quel exécutant est le meilleur pour quel travail.

## 6. Les sept questions de la traçabilité

Toute livraison doit pouvoir répondre à sept questions. C'est le test de réussite de ProjectHub.

| Question | Ce que ProjectHub conserve |
|---|---|
| **Pourquoi ?** | Le besoin, le brief, la décision (ADR) |
| **Quoi ?** | Le work item et ses critères d'acceptation |
| **Qui ?** | L'exécutant : humain, agent, modèle, orchestrateur |
| **Comment ?** | Les exécutions, leurs journaux, leur durée, leur coût |
| **Où ?** | Le dépôt, la branche, les commits, la PR, la branche cible |
| **Quand ?** | Chaque événement horodaté, dans un journal immuable |
| **Avec quelle preuve ?** | Tests, revues, logs de CI, déploiements, validations |

Le détail de la lignée est dans ProjectHub-tracabilite.md.

## 7. Glossaire

| Terme | Définition |
|---|---|
| **Espace de travail** | Conteneur de plus haut niveau (organisation). Une personne seule a un espace ; une équipe en partage un. |
| **Portefeuille** | Regroupement de projets par nature : personnel, école, client, R&D, Playground, entreprise. |
| **Projet** | Unité de travail avec un objectif, relié à un ou plusieurs dépôts. |
| **Dépôt** | Dépôt Git hébergé sur GitHub, GitLab ou Azure Repos. |
| **Besoin** | L'expression d'un problème ou d'une envie, avant toute solution. |
| **Brief** | La formalisation du besoin : contexte, objectif, contraintes, critères de succès. |
| **Work item** | Élément de travail suivi. Types : epic, feature, story, bug, tâche. Les types sont hiérarchiques. |
| **Exécutant** | Celui qui réalise une tâche : humain, agent IA ou orchestrateur. |
| **Agent IA** | Un outil (Claude Code, Codex, OpenCode, Antigravity, GitHub Copilot) associé à un modèle. |
| **Orchestrateur** | Exécutant qui découpe une tâche et délègue les morceaux à des sous-agents. |
| **Spécialité** | Ce qu'un exécutant sait bien faire : conception, développement, revue, tests, documentation, design, déploiement. |
| **Assignation** | Le fait de confier une tâche à un exécutant, à une date donnée, par quelqu'un. |
| **Exécution (run)** | Une tentative de réalisation d'une tâche par un exécutant : début, fin, statut, coût, journal, résultat. |
| **Point de validation** | Moment où un humain doit approuver avant que le travail avance. |
| **Preuve** | Artefact qui atteste qu'une étape est réellement accomplie : résultats de tests, revue, logs, capture, validation. |
| **Lignée** | Le graphe qui relie un besoin à tout ce qui en découle, jusqu'au déploiement. |
| **Lien de lignée** | Relation typée entre deux éléments de la lignée, avec sa provenance. |
| **Modèle canonique** | Le modèle de données propre à ProjectHub, indépendant des plateformes. |
| **Adaptateur** | Composant qui traduit les objets d'une plateforme (GitHub, GitLab, Azure DevOps) vers le modèle canonique, et inversement. |
| **Référence externe** | Le lien entre un objet ProjectHub et son équivalent sur une plateforme : plateforme, identifiant, URL, payload brut. |
| **Environnement** | Cible de déploiement : dev, recette (staging), production. |

## 8. Vue d'ensemble du système

```mermaid
flowchart LR
    subgraph Plateformes
        GH[GitHub]
        GL[GitLab]
        ADO[Azure DevOps]
    end

    subgraph ProjectHub
        AD[Adaptateurs]
        CORE[Coeur : modèle canonique]
        LIN[Graphe de lignée et journal]
        EVI[Preuves]
        API[API REST et serveur MCP]
        UI[Interface web]
    end

    subgraph Exécutants
        H[Humains]
        AG[Agents de code]
        OR[Orchestrateur]
    end

    GH <--> AD
    GL <--> AD
    ADO <--> AD
    AD <--> CORE
    CORE --> LIN
    CORE --> EVI
    CORE <--> API
    UI <--> API
    H --> UI
    AG <--> API
    OR <--> API
    OR --> AG
```

Lecture du schéma :

- Les **plateformes** restent là où vit le code. ProjectHub s'y branche par des adaptateurs.
- Le **cœur** porte le modèle canonique : projets, work items, exécutants, assignations, exécutions.
- Le **graphe de lignée** et le **journal d'événements** enregistrent tout ce qui se passe, de façon immuable.
- Les **preuves** sont stockées à part (stockage objet), avec leur empreinte.
- Les **humains** passent par l'interface web, les **agents** par l'API et MCP.

## 9. Périmètre : ce que ProjectHub est, et ce qu'il n'est pas

| ProjectHub est | ProjectHub n'est pas |
|---|---|
| Un poste de pilotage multi-projets et multi-plateformes | Un remplaçant d'Azure DevOps, de GitHub ou de GitLab |
| Le registre des tâches, des exécutions et de leur lignée | Un hébergeur de code ou un moteur de CI/CD |
| Une source de travail pour les agents (API, MCP) | Un agent de code lui-même |
| Un outil de traçabilité et de preuve | Un outil de comptabilité ou de facturation |
| Un outil de mesure de la production (humains et agents) | Un outil de surveillance individuelle des personnes |

Sur la facturation, la logique est la même que pour CommerceHub et la comptabilité : ProjectHub ne facture pas, il expose des primitives (temps passé, coût des exécutions par projet) qu'un autre module, par exemple CommerceHub pour les prestations de service, pourra consommer.

## 10. Décisions de cadrage

### 10.1 Décisions reprises des projets précédents

| Sujet | Décision |
|---|---|
| Méthode | WebTech Forge : niveaux successifs, une démo et un ADR à la fin de chaque niveau |
| Architecture | Monolithe modulaire, architecture hexagonale autour du modèle canonique |
| Backend | Python, FastAPI |
| Base de données | PostgreSQL (local en dev, Neon en recette, auto-géré sur Hetzner en production) |
| Frontend | React |
| Stockage objet | Cloudflare R2 pour les preuves et pièces jointes |
| E-mails | Resend |
| Infrastructure | Terraform et Ansible dans `infra/`, multi-fournisseur |
| Environnements | dev local (avec et sans Docker), preview, recette, production |

### 10.2 Décisions propres à ProjectHub (validées le 19 décembre 2026)

Les six décisions ci-dessous sont validées. Chacune fera l'objet d'un ADR au niveau où elle s'applique (D6 en N2, D1 et D5 en N4, D2 en N6, D3 en N7 ; D4 dès N0).

| # | Question | Décision | Raison |
|---|---|---|---|
| D1 | Qui fait foi entre ProjectHub et les plateformes ? | ProjectHub fait foi pour la planification, les assignations et les exécutions ; la plateforme fait foi pour les faits du code (commits, PR, pipelines). Synchronisation avec les issues. | Le code reste là où il vit ; chaque champ a une seule source de vérité. |
| D2 | ProjectHub suit-il les agents ou les lance-t-il ? | En v1, il suit : l'utilisateur lance ses agents, qui rendent compte via l'API et MCP. Le lancement automatique arrive avec l'orchestration (N8). | Valider le modèle de données avant d'automatiser. |
| D3 | Azure DevOps de l'entreprise : import ou non ? | Adaptateur Azure DevOps générique. Pour l'instance de l'employeur, import en lecture seule des work items assignés, uniquement si la politique de l'entreprise l'autorise. | Confidentialité des données de l'employeur. |
| D4 | Un seul utilisateur ou plusieurs ? | Modèle multi-utilisateurs dès le départ (espaces de travail, rôles), mais usage solo en v1. Les clients et collaborateurs viendront ensuite. | Évite une refonte coûteuse du modèle plus tard. |
| D5 | Ordre des adaptateurs | GitHub, puis Azure DevOps, puis GitLab. | GitHub couvre les projets personnels ; Azure DevOps est le cas le plus riche ; GitLab confirme la généralité. |
| D6 | Stockage de la lignée | PostgreSQL : tables métier + table d'arêtes typées, parcours par requêtes récursives. Pas de base orientée graphe en v1. | Une seule base à exploiter ; les volumes restent modestes. |

## 11. Aperçu des niveaux (N0 à N9)

Chaque niveau se termine par une démo et un ADR. Le détail de chaque niveau (objectifs, primitives, invariants, démo, ADR) est dans ProjectHub-feuille-de-route.md.

| Niveau | Contenu | Démo de fin de niveau |
|---|---|---|
| N0 | Socle : dépôt, auth, espaces de travail, CI, infra reprise de LearnHub | Connexion et création d'un espace de travail |
| N1 | Portefeuilles et projets : types de projets, dépôts liés | Les projets classés par portefeuille |
| N2 | Work items hiérarchiques, workflow SDLC, vues liste et kanban, modèle canonique et graphe de lignée | Une epic découpée jusqu'aux tâches, avec sa lignée |
| N3 | Exécutants (humains, agents, orchestrateurs), spécialités, assignation | Une tâche assignée à Claude Code, une autre à un humain |
| N4 | Adaptateur GitHub : issues, branches, commits, PR, déploiements ; conventions ; statuts automatiques | Une branche créée fait passer la tâche en développement |
| N5 | Exécutions, preuves, points de validation, transitions conditionnées | Une tâche bloquée en revue tant qu'une preuve manque |
| N6 | API publique et serveur MCP pour les agents | Un agent lit sa tâche et rend compte seul |
| N7 | Adaptateurs Azure DevOps et GitLab | Le même projet suivi sur deux plateformes sans changer le cœur |
| N8 | Orchestration : découpage, orchestrateur et sous-agents, file d'attente, lancement des agents | Une feature découpée et répartie entre plusieurs agents |
| N9 | Pilotage : métriques, tableaux de bord, calendrier, charge humains et agents | Le coût et le temps de cycle d'une feature, par exécutant |

Le N7 vient avant l'orchestration à dessein : le modèle canonique doit avoir fait ses preuves sur trois plateformes avant qu'on construise l'automatisation dessus.

## 12. Méthode WebTech Forge et références à étudier

### 12.1 La boucle de chaque primitive

1. **Modéliser seul** la primitive, à partir du besoin.
2. **Implémenter** la version minimale.
3. **Tester les invariants** (ce qui doit toujours être vrai).
4. **Comparer** avec les références ci-dessous.
5. **Écrire l'ADR** : ce qui a été décidé, pourquoi, et ce que les références font différemment.

### 12.2 Références

| Référence | Ce qu'on y étudie |
|---|---|
| Plane (Django, PostgreSQL, Redis, AGPL-3.0) | Modèle des issues, cycles, modules, vues ; code Python lisible |
| OpenProject | Gestion de projet classique et hybride : Gantt, jalons, temps passé |
| Taiga (Django) | Agilité simple : user stories, sprints, kanban |
| Azure Boards | Hiérarchie des work items, processus, catégories d'états, liens vers le code |
| GitHub Issues et Projects | Sous-issues, types d'issues, champs personnalisés, mots-clés de fermeture |
| GitLab Issues, epics, merge requests | Hiérarchie des work items, approbations, environnements |
| W3C PROV | Modèle de provenance : entités, activités, agents |
| OpenLineage | Modèle job, run, dataset et facettes extensibles |
| SLSA et in-toto | Provenance et attestations dans la chaîne logistique logicielle |

Les codes et les API évoluent vite : avant chaque comparaison, noter la version lue dans l'ADR.

## 13. Conventions de nommage

| Usage | Forme | Exemples |
|---|---|---|
| Textes (documents, Whiteboard, présentations) | Nom en clair | ProjectHub, WebTech Forge, WebTech Solutions |
| Identifiants techniques (dépôt, package, domaine) | Minuscules, sans espace | `projecthub`, `webtechforge` |
| Clé des work items | Préfixe de projet + numéro | `PH-142` pour ProjectHub, `LH-37` pour LearnHub |

## 14. Questions ouvertes

1. Quelles spécialités retenir pour les exécutants, et faut-il une liste fixe ou extensible ?
2. Comment mesurer le coût d'une exécution quand l'outil ne l'expose pas (abonnement forfaitaire, absence de compteur de tokens) ?
3. Faut-il gérer les besoins et briefs dans ProjectHub, ou les relier à des documents externes ?
4. Quel niveau de détail garder des journaux d'exécution des agents (transcription complète, résumé, ou lien) ?
