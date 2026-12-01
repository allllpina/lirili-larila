"""Security primitives: JWT handling and password hashing."""

import hashlib
from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe

from jose import JWTError, jwt

from app.core.config import get_settings


def create_jwt_token(
    user_data: dict, expires_delta: timedelta = timedelta(hours=1)
) -> str:
    """Generate a signed JWT from the user information."""
    settings = get_settings()

    expire = datetime.now(UTC) + expires_delta
    payload = {"sub": user_data["username"], "user_data": user_data, "exp": expire}

    return jwt.encode(
        payload,
        settings.jwt_key.get_secret_value(),
        algorithm=settings.algorithm,
    )


def decode_jwt_token(token: str) -> dict | None:
    """Decode a JWT and return its payload, or None if the token is invalid."""
    settings = get_settings()

    try:
        return jwt.decode(
            token,
            settings.jwt_key.get_secret_value(),
            algorithms=[settings.algorithm],
        )
    except JWTError:
        return None


def create_refresh_token(length: int = 64) -> str:
    """Generate a random refresh token."""
    return token_urlsafe(length)


def validate_refresh_token(token: str, stored_token: str) -> bool:
    """Check that the token sent by the client matches the stored one."""
    return token == stored_token


# TODO(roadmap 0.4): replace plain SHA-256 with bcrypt/argon2.
def hash_password(password: str) -> str:
    """Hash a password with SHA-256."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check whether the password matches the stored hash."""
    return hash_password(plain_password) == hashed_password
