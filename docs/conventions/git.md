# Conventions Git : branches, commits, pull requests

> Ces conventions rendent la lignée automatique : à partir de N4, ProjectHub relie tout seul une branche, un commit ou une PR à sa tâche grâce à elles (voir `docs/conception/ProjectHub-tracabilite.md`, section 6). Elles s'appliquent dès maintenant, aux humains comme aux agents.

## 1. Références de tâche

Tant que ProjectHub ne gère pas son propre backlog (v0.1), le travail est référencé ainsi :

| Où est suivie la tâche | Référence | Exemple |
|---|---|---|
| Issue GitHub de ce dépôt | `#<numéro>` | `#12` |
| Work item Azure Boards | `AB#<numéro>` | `AB#123` |
| ProjectHub (à partir de v0.1) | `<CLÉ>-<numéro>` | `PH-142` |

## 2. Branches

```
<type>/<référence>-<description-courte>

feat/12-healthcheck
fix/15-problem-json-404
docs/18-adr-001
feat/PH-142-export-csv
```

| Type | Usage |
|---|---|
| `feat` | Nouvelle fonctionnalité |
| `fix` | Correction |
| `docs` | Documentation, ADR |
| `refactor` | Restructuration sans changement de comportement |
| `test` | Tests seuls |
| `chore` | Outillage, dépendances, CI |
| `spike` | Exploration jetable |

Pour une référence `#12`, la branche porte `12` (le `#` n'est pas permis partout).

## 3. Commits

Format [Conventional Commits](https://www.conventionalcommits.org/fr/), suivi de trailers Git :

```
feat(workspace): refuser le retrait du dernier propriétaire

Le retrait ou la rétrogradation du dernier owner renvoie 409 last_owner.

Refs: #12
Agent: claude-code
Model: claude-opus-5-5
Run: run_8f3a
Co-authored-by: Thomas Awounfouet <adresse>
```

| Trailer | Obligatoire | Rôle |
|---|---|---|
| `Refs` | Oui | Référence de la tâche (section 1) |
| `Agent` | Si un agent a écrit le commit | `claude-code`, `codex`, `opencode`, `antigravity`, `copilot` |
| `Model` | Si `Agent` est présent | Nom exact du modèle utilisé |
| `Run` | À partir de N5 | Identifiant de l'exécution ProjectHub |
| `Co-authored-by` | Si un agent a écrit le commit | L'humain qui en répond (reconnu par GitHub et GitLab) |

La portée entre parenthèses est le module concerné : `identity`, `workspace`, `shared`, `ci`, `docs`...

## 4. Pull requests

- Une PR par tâche, depuis sa branche, vers `main`.
- Le titre reprend le premier commit ; la description suit `.github/pull_request_template.md`.
- Mots-clés de fermeture acceptés : `Closes #12` (GitHub), `AB#123` (Azure Boards).
- Toute PR est relue par un humain avant fusion, en particulier quand un agent l'a écrite.
- La CI (tests, lint, format, règles d'architecture) doit être verte.
- Fusion par *squash* : le message final garde les trailers.
