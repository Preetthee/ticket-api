# syntax=docker/dockerfile:1

FROM python:3.10-slim

# Container working directory
WORKDIR /app

# Install dependencies first for better layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application source
COPY . .

# Create non-root user for runtime safety (Render runs as root by default,
# but running as `app` is defense-in-depth and produces no permission issues
# for the cached pip dirs under /app).
RUN useradd --create-home --shell /bin/bash app \
    && chown -R app:app /app
USER app

# Runtime configuration. Render sets $PORT automatically; default to 10000
# so the image behaves identically locally and on Render.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=10000

EXPOSE 10000

# Docker-level healthcheck; Render also runs its own HTTP probe against /health.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request, sys; \
port=os.environ.get('PORT','10000'); \
sys.exit(0 if urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=3).status==200 else 1)"

# shell form so ${PORT:-10000} resolves at runtime.
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT:-10000}"]