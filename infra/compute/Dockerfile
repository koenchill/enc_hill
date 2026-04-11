FROM python:3.11-slim

WORKDIR /app

# Security: run as non-root
RUN useradd -m -u 1000 appuser

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl git build-essential libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code
COPY --chown=appuser:appuser . .

USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

CMD ["uvicorn", "serving.realtime.app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
