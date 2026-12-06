"""Who may do what in a project, derived from the project document itself.

There is no separate access list: `admin_id` is the owner and every other
member is an entry in `collaborators`. One source of truth, nothing to keep in sync.
"""

from pymongo.asynchronous.database import AsyncDatabase

from app.db.models import Role


class AccessRepository:
    def __init__(self, db: AsyncDatabase):
        self.collection = db.get_collection("projects")

    async def get_role(self, project_id: str, user_id: int) -> Role | None:
        """The user's role, or None if they are not a member (or no such project)."""
        project = await self.collection.find_one(
            {"_id": project_id}, {"admin_id": 1, "collaborators": 1}
        )
        if project is None:
            return None
        return resolve_role(
            project["admin_id"], project.get("collaborators", []), user_id
        )


def resolve_role(admin_id: int, collaborators: list[dict], user_id: int) -> Role | None:
    """Pure role lookup over plain data (a project document's fields)."""
    if admin_id == user_id:
        return "owner"
    for collaborator in collaborators:
        if collaborator["usr_id"] == user_id:
            # Documents from before permissions existed have no value: they were editors.
            return collaborator.get("permission", "editor")
    return None
