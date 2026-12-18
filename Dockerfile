FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv==0.13.10 && uv sync --locked --no-dev --no-cache \
    && mkdir /data && chown 10001:10001 /data
COPY backend/ backend/
COPY samples/ samples/
COPY frontend/dist/ frontend/dist/
ENV DECAYLAB_DB=/data/history.sqlite3 PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
CMD ["/app/.venv/bin/uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"]
