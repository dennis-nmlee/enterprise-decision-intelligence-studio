FROM python:3.11-slim

WORKDIR /app

COPY server/requirements.txt ./server/requirements.txt
RUN pip install --no-cache-dir -r server/requirements.txt

COPY server ./server
COPY web ./web
COPY public ./public

# Run from /app/server so the packaged rules and data resolve correctly.
WORKDIR /app/server

# Offline by default: no keys, no network required.
ENV EDIS_MODE=offline \
    EDIS_HOST=0.0.0.0 \
    EDIS_PORT=8000 \
    EDIS_RUNTIME_DIR=/app/runtime

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/meta')"

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
