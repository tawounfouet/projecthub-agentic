"""Contexte d'une requête : qui agit, dans quel espace, avec quel rôle.

Résolu une seule fois par requête et rangé dans `request.state.context`. L'utilisateur est
renseigné par l'authentification (issue #5), l'espace et le rôle par le module workspace
(issue #8). Les cas d'usage reçoivent ce contexte, jamais la requête HTTP.
"""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class RequestContext:
    request_id: str
    user_id: UUID | None = None
    workspace_id: UUID | None = None
    role: str | None = None

    @property
    def is_authenticated(self) -> bool:
        return self.user_id is not None
