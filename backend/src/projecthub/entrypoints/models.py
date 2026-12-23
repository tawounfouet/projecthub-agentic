"""Registre des modèles SQLAlchemy de tous les modules, pour Alembic.

Chaque module ajoute ici l'import de ses modèles quand il en a, par exemple :

    import projecthub.identity.infrastructure.models  # noqa: F401
import projecthub.shared.idempotency  # noqa: F401
import projecthub.workspace.infrastructure.models  # noqa: F401

Ce fichier vit dans `entrypoints` parce que le noyau partagé n'a pas le droit d'importer les
modules métier (ADR-001).
"""

import projecthub.identity.infrastructure.models
import projecthub.shared.idempotency
import projecthub.workspace.infrastructure.models  # noqa: F401
from projecthub.shared.db import Base

metadata = Base.metadata
