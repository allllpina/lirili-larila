import motor.motor_asyncio
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings

settings = get_settings()


class DBMManager:
    """
    Менеджер-сінглтон, який тримає ОДИН клієнт
    для всього життєвого циклу додатку.
    """

    client: motor.motor_asyncio.AsyncIOMotorClient = None
    db: AsyncDatabase = None


db_manager = DBMManager()


async def connect_to_mongo():
    """Called ONCE when FastAPI starts."""
    print("Connecting to MongoDB...")
    db_name = settings.database_name.get_secret_value()

    auth = {}
    if settings.database_user and settings.database_password:
        auth = {
            "username": settings.database_user.get_secret_value(),
            "password": settings.database_password.get_secret_value(),
            "authSource": db_name,  # the app user lives in the application database
        }

    db_manager.client = motor.motor_asyncio.AsyncIOMotorClient(
        settings.database_host, settings.database_port, **auth
    )
    db_manager.db = db_manager.client.get_database(db_name)
    print("Connected to MongoDB!")


async def close_mongo_connection():
    """Викликається ОДИН РАЗ при зупинці FastAPI."""
    print("Closing MongoDB connection...")
    db_manager.client.close()
    print("Connection closed.")


def get_database() -> AsyncDatabase:
    """
    Це залежність, яка просто повертає
    вже існуючий об'єкт 'db' з менеджера.
    """
    return db_manager.db
