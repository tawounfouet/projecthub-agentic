# Registre des ADR

Une ADR (*Architecture Decision Record*) documente une décision : son contexte, la décision, ses conséquences et les alternatives écartées. Modèle : [`0000-modele.md`](0000-modele.md). Une ADR acceptée n'est pas réécrite : si la décision change, une nouvelle ADR la remplace.

## Décisions déjà prises (à documenter à leur niveau)

| Décision | Date | Documentée dans |
|---|---|---|
| D1 à D6 (décisions de cadrage) | 2026-12-19 | Vision, section 10.2 ; ADR-002, 006, 012, 013, 021, 025 |
| État courant + journal, pas d'event sourcing complet | 2026-12-19 | ADR-007 (à rédiger en N2) |
| Filtre applicatif par espace en N0, RLS plus tard | 2026-12-19 | ADR-002 |
| Noms d'événements et d'outils MCP en anglais | 2026-12-23 | Interfaces, sections 5.2 et 7 ; ADR-016 et ADR-022 |

## Registre

| ADR | Niveau | Sujet | Statut |
|---|---|---|---|
| [ADR-001](ADR-001-monolithe-modulaire.md) | N0 | Monolithe modulaire et découpage en modules | Acceptée |
| [ADR-002](ADR-002-isolation-par-espace.md) | N0 | Multi-utilisateurs et isolation par espace (D4) | Acceptée |
| [ADR-003](ADR-003-reprise-socle-learnhub.md) | N0 | Reprise du socle LearnHub | Acceptée |
| ADR-004 | N1 | Portefeuille comme classification typée | À rédiger |
| ADR-005 | N1 | Clés de projet, numérotation et alias | À rédiger |
| ADR-006 | N2 | Stockage de la lignée dans PostgreSQL (D6) | À rédiger |
| ADR-007 | N2 | Journal d'événements et outbox | Décidée, à rédiger |
| ADR-008 | N2 | Catégories canoniques et statuts configurables | À rédiger |
| ADR-009 | N2 | Ordre manuel par indexation fractionnaire | À rédiger |
| ADR-010 | N3 | Exécutant polymorphe | À rédiger |
| ADR-011 | N3 | Catalogue des spécialités | À rédiger |
| ADR-012 | N4 | Sources de vérité par champ (D1) | À rédiger |
| ADR-013 | N4 | Ordre des adaptateurs et périmètre GitHub (D5) | À rédiger |
| ADR-014 | N4 | GitHub App plutôt que jeton personnel | À rédiger |
| ADR-015 | N4 | File de tâches de fond | À rédiger |
| ADR-016 | N4 | Conventions de branches, commits et PR | À rédiger |
| ADR-017 | N5 | Machine à états des exécutions | À rédiger |
| ADR-018 | N5 | Politiques de livraison | À rédiger |
| ADR-019 | N5 | Mesure du coût des exécutions | À rédiger |
| ADR-020 | N5 | Conservation des journaux d'agents | À rédiger |
| ADR-021 | N6 | Suivi des agents sans lancement en v1 (D2) | À rédiger |
| ADR-022 | N6 | Serveur MCP : périmètre et versionnement | À rédiger |
| ADR-023 | N6 | Autorisation des agents | À rédiger |
| ADR-024 | N7 | Bilan de validation du modèle canonique | À rédiger |
| ADR-025 | N7 | Instance de l'employeur en lecture seule (D3) | À rédiger |
| ADR-026 | N8 | Modèle d'orchestration | À rédiger |
| ADR-027 | N8 | Exécution des agents lancés et secrets | À rédiger |
| ADR-028 | N8 | Budgets et garde-fous | À rédiger |
| ADR-029 | N9 | Définition des métriques | À rédiger |
| ADR-030 | N9 | Couche gold | À rédiger |
