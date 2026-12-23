"""Fixtures des tests d'API du module workspace."""

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from projecthub.shared.ids import new_id
from tests.integration.workspace.helpers import Person


@pytest.fixture
def people(api):
    def make(name: str) -> Person:
        return Person(api, name)

    return make


@pytest.fixture
def add_member(database_url):
    """Ajoute directement une appartenance (les invitations arrivent avec #9)."""

    def add(slug: str, person: Person, role: str) -> None:
        engine = create_engine(database_url, poolclass=NullPool)
        try:
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO workspace.membership "
                        "(id, workspace_id, user_id, role, joined_at) "
                        "SELECT :id, id, :user_id, :role, now() FROM workspace.workspace "
                        "WHERE slug = :slug"
                    ),
                    {"id": new_id(), "user_id": person.id, "role": role, "slug": slug},
                )
        finally:
            engine.dispose()

    return add
