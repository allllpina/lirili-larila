import asyncio
import importlib

from motor.motor_asyncio import AsyncIOMotorClient

from app.db.migrations import run_migrations
from tests.conftest import MONGO_HOST, MONGO_PORT, TEST_DB_NAME

rename = importlib.import_module("app.db.migrations.0001_rename_fields_and_enums")


def run(coroutine_function):
    """Run an async function against the test database with its own Motor client."""

    async def go():
        client = AsyncIOMotorClient(MONGO_HOST, MONGO_PORT)
        try:
            return await coroutine_function(client[TEST_DB_NAME])
        finally:
            client.close()

    return asyncio.run(go())


def seed_legacy_documents(db):
    collaborator = {"usr_id": 2, "role": "dev", "salary": 25.0}
    db["projects"].insert_one(
        {"_id": "p1", "admin_id": 1, "name": "P", "collaborators": [collaborator]}
    )
    db["tasks"].insert_many(
        [
            {
                "_id": "t1",
                "priority": "None",
                "status": "not done",
                "collaborators": [collaborator],
            },
            {
                "_id": "t2",
                "priority": "high",
                "status": "in progress",
                "collaborators": [],
            },
            {
                "_id": "t3",
                "priority": "low",
                "status": "complete",
            },  # no collaborators at all
        ]
    )


def test_migration_renames_fields_and_normalises_values(mongo_db):
    seed_legacy_documents(mongo_db)

    run(rename.upgrade)

    project = mongo_db["projects"].find_one({"_id": "p1"})
    assert "admin_id" not in project and project["owner_id"] == 1
    assert project["collaborators"] == [
        {"user_id": 2, "role": "dev", "hourly_rate": 25.0}
    ]

    t1, t2, t3 = (mongo_db["tasks"].find_one({"_id": i}) for i in ("t1", "t2", "t3"))
    assert (t1["priority"], t1["status"]) == (None, "not_done")
    assert t1["collaborators"] == [{"user_id": 2, "role": "dev", "hourly_rate": 25.0}]
    assert (t2["priority"], t2["status"]) == ("high", "in_progress")
    assert (t3["priority"], t3["status"]) == ("low", "complete")
    assert "collaborators" not in t3  # documents without the field are left alone


def test_migration_is_idempotent(mongo_db):
    seed_legacy_documents(mongo_db)
    run(rename.upgrade)
    snapshot = list(mongo_db["tasks"].find()) + list(mongo_db["projects"].find())

    run(rename.upgrade)

    assert (
        list(mongo_db["tasks"].find()) + list(mongo_db["projects"].find()) == snapshot
    )


def test_each_migration_runs_once(mongo_db):
    first = run(run_migrations)
    second = run(run_migrations)

    assert "0001_rename_fields_and_enums" in first
    assert second == []
