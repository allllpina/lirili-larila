"""SQLAlchemy ORM models."""

from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from sqlalchemy.inspection import inspect
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class ToDictMixin:
    def to_dict(self, columns: list[str] | None = None) -> dict:
        """Return a dict with the selected columns (or all of them)."""
        mapper = inspect(self).mapper
        data = {}

        for c in mapper.column_attrs:
            key = c.key
            if columns is None or key in columns:
                data[key] = getattr(self, key)
        return data


class User(Base, ToDictMixin):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String, nullable=True)
    email = Column(String, nullable=False, unique=True)
    password_hash = Column(String, nullable=True)
    is_oauth_user = Column(Boolean, default=False)
    oauth_provider = Column(String, nullable=True)
    oauth_sub = Column(String, nullable=True)
    refresh_token = Column(Text, nullable=False)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.utcnow())
