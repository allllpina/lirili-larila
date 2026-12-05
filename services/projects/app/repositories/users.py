from typing import List

from pymongo.asynchronous.database import AsyncDatabase

from app.db.models import Collaborator


class UsersRepository:
    def __init__(self, db: AsyncDatabase):
        self.collection = db.get_collection("users")

    async def set_users(
        self,
        project_id: str,
        project_name: str,
        admin_id: int,
        collaborators: List[Collaborator],
    ) -> bool:
        """
        Додає користувача в БД для сепарації проектів
        """
        allowed_users = [admin_id] + [c.usr_id for c in collaborators]

        users_data = {
            "_id": project_id,
            "name": project_name,
            "users": allowed_users,
        }

        await self.collection.insert_one(users_data)

        return True

    async def update_users(
        self,
        project_id: str,
        admin_id: int,
        collaborators: List[Collaborator],
    ) -> bool:
        """
        Заміняє користувачів в БД для сепарації проектів
        """
        allowed_users = [admin_id] + [c.usr_id for c in collaborators]
        await self.collection.update_one(
            {"_id": project_id}, {"$set": {"users": allowed_users}}
        )

        return True

    async def check_access(self, project_id: str, user_id: int) -> bool:
        """True if the user is on the project's access list (False if there is no record)."""
        record = await self.collection.find_one({"_id": project_id})
        return record is not None and user_id in record["users"]

    async def delete(self, project_id: str) -> bool:
        result = await self.collection.delete_one({"_id": project_id})
        return result.deleted_count > 0
