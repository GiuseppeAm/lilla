# Railway build (Phase 7). Explicit Dockerfile instead of relying on Railpack/Nixpacks
# auto-detection: this repo needs both Python (backend) and Node (frontend build), and Railpack's
# Python auto-detect didn't find a start command since app.main:app lives under app/, not at the
# repo root.
FROM python:3.12-slim

# Node, for the frontend build only — not needed at runtime, but keeping one image simpler than
# a multi-stage copy for an app this size.
RUN apt-get update && apt-get install -y --no-install-recommends curl gnupg \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY frontend/package.json frontend/package-lock.json frontend/
RUN cd frontend && npm ci

COPY . .
# frontend/dist is gitignored — build it fresh here, same as a local `npm run build`.
RUN cd frontend && npm run build

# Railway injects $PORT at runtime; sh -c so the variable actually expands.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
