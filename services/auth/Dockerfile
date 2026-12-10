FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /usr/local/bin/uv

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Layer 1: dependencies. The lock belongs to the whole workspace, so every
# member's pyproject.toml must be present for uv to resolve it.
COPY pyproject.toml uv.lock ./
COPY services/auth/pyproject.toml services/auth/pyproject.toml
COPY services/projects/pyproject.toml services/projects/pyproject.toml
RUN uv sync --locked --no-dev --package auth

# Layer 2: application code.
COPY services/auth/ services/auth/

WORKDIR /app/services/auth
ENV PATH="/app/.venv/bin:$PATH"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*", "--no-access-log"]
