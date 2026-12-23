"""Point d'entrée de l'API pour les aperçus Vercel (repris de LearnHub, ADR-003).

Vercel expose ce fichier comme fonction Python ; vercel.json y envoie /v1/*, /healthz et /readyz.
Le chemin d'origine de la requête est conservé : les routes de l'application s'appliquent telles
quelles. Dépendances : requirements.txt, produit par le workflow Aperçu depuis backend/uv.lock.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend" / "src"))

from projecthub.entrypoints.web import app  # noqa: E402

__all__ = ["app"]
