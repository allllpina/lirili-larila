import asyncio

from authlib.integrations.starlette_client import OAuth
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.limiter import LOGIN_LIMIT, REGISTER_LIMIT, limiter
from app.core.security import (
    create_jwt_token,
    create_refresh_token,
    hash_password,
    needs_rehash,
    verify_password,
)
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth import UserLogin, UserRegister

settings = get_settings()

auth_router = APIRouter(tags=["auth"])

oauth = OAuth()

oauth.register(
    name="google",
    client_id=settings.google_client_id.get_secret_value(),
    client_secret=settings.google_client_secret.get_secret_value(),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
)


@auth_router.post("/register")
@limiter.limit(REGISTER_LIMIT)
async def register(
    request: Request, user: UserRegister, db: AsyncSession = Depends(get_db)
):
    if (await db.execute(select(User.id).where(User.email == user.email))).first():
        raise HTTPException(
            status_code=409, detail="User with this email already exists"
        )
    if (
        await db.execute(select(User.id).where(User.username == user.username))
    ).first():
        raise HTTPException(
            status_code=409, detail="User with this username already exists"
        )

    password_hash = await asyncio.to_thread(hash_password, user.password)

    userObj = User(
        username=user.username,
        email=user.email,
        password_hash=password_hash,
        refresh_token=create_refresh_token(),
    )

    db.add(userObj)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail="User already exists")
    await db.refresh(userObj)

    user_data = {"id": userObj.id, "username": user.username}
    return create_jwt_token(user_data=user_data)


@auth_router.post("/token")
@limiter.limit(LOGIN_LIMIT)
async def token(request: Request, creds: UserLogin, db: AsyncSession = Depends(get_db)):
    if "@" in creds.login:
        result = await db.execute(select(User).where(User.email == creds.login))
    else:
        result = await db.execute(select(User).where(User.username == creds.login))

    user = result.scalar_one_or_none()

    stored_hash = user.password_hash if user else None
    password_ok = await asyncio.to_thread(verify_password, creds.password, stored_hash)
    if not user or not password_ok:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Transparently upgrade legacy / outdated hashes now that we know the password.
    if needs_rehash(user.password_hash):
        user.password_hash = await asyncio.to_thread(hash_password, creds.password)
        await db.commit()

    user_data = {"id": user.id, "username": user.username}

    return create_jwt_token(user_data=user_data)


async def unique_username(db: AsyncSession, base: str) -> str:
    """Derive a free username from a display name (OAuth users do not pick one)."""
    base = (base or "user").strip()[:50] or "user"
    candidate, n = base, 1
    while (await db.execute(select(User.id).where(User.username == candidate))).first():
        n += 1
        suffix = f"-{n}"
        candidate = f"{base[: 50 - len(suffix)]}{suffix}"
    return candidate


@auth_router.get("/google/login")
async def login_google(request: Request):
    redirect_uri = request.url_for("auth_google_callback")
    return await oauth.google.authorize_redirect(request, redirect_uri)


@auth_router.get("/google/callback")
async def auth_google_callback(request: Request, db: AsyncSession = Depends(get_db)):
    token = await oauth.google.authorize_access_token(request)
    user_info = await oauth.google.userinfo(token=token)
    email = user_info["email"]

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            username=await unique_username(
                db, user_info.get("name") or email.split("@")[0]
            ),
            email=email,
            is_oauth_user=True,
            refresh_token=create_refresh_token(),
            oauth_provider="google",
            oauth_sub=user_info["sub"],
        )

        db.add(user)
        try:
            await db.commit()
        except Exception:
            await db.rollback()
            raise
        await db.refresh(user)

    user_data = {"id": user.id, "username": user.username}

    jwt_token = create_jwt_token(user_data=user_data)

    url = f"{settings.frontend_url}/login?token={jwt_token}"

    return RedirectResponse(url=url)
