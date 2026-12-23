FROM python:3.13-slim-bookworm AS builder

# Copy the uv binary from the official Astral image (matches the project's lockfile)
COPY --from=ghcr.io/astral-sh/uv:0.10.4 /uv /uvx /bin/

# Enable bytecode compilation for faster startup and copy mode for Docker mounts
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# Install dependencies first (cached unless pyproject.toml or uv.lock changes)
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project --no-dev

# Copy the application source code
COPY . /app


# --- Stage 2: Runtime ---
FROM python:3.13-slim-bookworm AS runtime

# Create a non-root user for security
RUN groupadd --gid 1000 appgroup && \
    useradd --uid 1000 --gid appgroup --shell /bin/bash --create-home appuser

WORKDIR /app

# Copy the virtual environment and application code from the builder
COPY --from=builder --chown=appuser:appgroup /app /app

# Ensure the SQLite data directory is writable by the non-root user
RUN mkdir -p /app/data && chown appuser:appgroup /app/data

# Add the virtual environment to PATH so 'uvicorn' works directly
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    DB_PATH="/app/data/rooms.db"

USER appuser

EXPOSE 3000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "3000"]
