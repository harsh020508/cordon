FROM python:3.13-slim

WORKDIR /app

# Install system dependencies for psycopg
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/app ./app
COPY backend/migrations ./migrations
COPY backend/alembic.ini .
COPY ml/artifacts ./ml/artifacts
COPY ml/bundled_datasets ./ml/bundled_datasets

# Run migrations and seed, then start the API
CMD sh -c "python -m alembic upgrade head && python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"
