"""La fixture db_session isole chaque test : ce qu'un test écrit est annulé à la fin.

Les deux tests sondes s'exécutent dans l'ordre du fichier : le premier crée une table, le
second vérifie qu'elle n'existe plus.
"""

from sqlalchemy import text

PROBE_EXISTS = text("SELECT to_regclass('workspace.rollback_probe') IS NOT NULL")


async def test_session_runs_on_the_test_database(db_session):
    name = await db_session.scalar(text("SELECT current_database()"))
    assert name.endswith("_test")


async def test_rollback_probe_1_creates_a_table_and_commits(db_session):
    await db_session.execute(text("CREATE TABLE workspace.rollback_probe (id int)"))
    await db_session.commit()  # devient un point de sauvegarde dans la transaction du test
    assert await db_session.scalar(PROBE_EXISTS)


async def test_rollback_probe_2_table_is_gone(db_session):
    assert not await db_session.scalar(PROBE_EXISTS)
