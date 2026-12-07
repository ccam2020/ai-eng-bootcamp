# Start from a small official Python image (same version as local).
FROM python:3.13-slim

# Don't write .pyc files; send logs straight to the console so Render shows them.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first so Docker can reuse this layer when only code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the app code (.dockerignore keeps .env, .venv, and .git out).
COPY . .

# Run as a regular user instead of root.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

# Render sets PORT; fall back to 8000 when running elsewhere.
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
