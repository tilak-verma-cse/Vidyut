# Hardened Multi-Stage Non-Root Docker Build (Bookworm/GCC-12 for pyswisseph)
FROM python:3.12-slim-bookworm AS builder

RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*
WORKDIR /build
COPY requirements.txt .
ENV CFLAGS="-Wno-incompatible-pointer-types -Wno-implicit-function-declaration"
RUN pip install --no-cache-dir --upgrade pip setuptools wheel \
    && pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim-bookworm
RUN useradd -m -u 10001 appuser
WORKDIR /app
COPY --from=builder /install /usr/local
COPY --chown=appuser:appuser . .

ENV PYTHONUNBUFFERED=1
ENV EPHE_DIR=/app/ephe
RUN python -c "import swisseph, engine, horizons, chatbot, security, server; print('VIDYUT DOCKER OK')"
USER appuser
EXPOSE 8765

CMD ["python", "server.py"]
