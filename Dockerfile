
FROM python:3.12-slim-bookworm

LABEL org.opencontainers.image.source="https://github.com/k8-consultant/k8-devsecops"

WORKDIR /app

# Install security updates and trusted CA certificates
RUN apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends \
       ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root application user
RUN groupadd --gid 10001 appgroup \
    && useradd --uid 10001 \
       --gid appgroup \
       --create-home appuser

# Download and validate the official AWS RDS CA bundle
RUN mkdir -p /app/certs \
    && python -c "import urllib.request; from pathlib import Path; Path('/app/certs/global-bundle.pem').write_bytes(urllib.request.urlopen('https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem', timeout=60).read())" \
    && python -c "import ssl; ssl.create_default_context(cafile='/app/certs/global-bundle.pem')" \
    && chmod 444 /app/certs/global-bundle.pem

# Application environment configuration
ENV DB_SSL_ROOT_CERT=/app/certs/global-bundle.pem \
    DB_ENABLED=false \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Install Python dependencies
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY --chown=appuser:appgroup \
    main.py \
    database.py \
    secrets_manager.py \
    ./

# Run as a non-root user
USER 10001:10001

EXPOSE 8000

# Start FastAPI
CMD ["uvicorn", "main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000"]