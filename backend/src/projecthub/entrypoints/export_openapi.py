"""Exporte le contrat OpenAPI de l'API REST, pour générer les types du frontend.

    uv run python -m projecthub.entrypoints.export_openapi ../frontend/src/api/openapi.json

La CI vérifie que le fichier versionné est à jour : un changement d'API qui oublie le frontend
casse le build.
"""

import json
import sys
from pathlib import Path

from projecthub.entrypoints.web import create_app
from projecthub.settings import Settings


def openapi_document() -> str:
    app = create_app(Settings(environment="test"))
    return json.dumps(app.openapi(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage : python -m projecthub.entrypoints.export_openapi <fichier.json>")
        return 2
    target = Path(argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(openapi_document(), encoding="utf-8")
    print(f"Contrat OpenAPI écrit dans {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
