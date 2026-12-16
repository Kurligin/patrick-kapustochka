FROM mirror.gcr.io/library/python:3.12-slim

RUN pip install --no-cache-dir uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_CACHE=1
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY app app
COPY web web

# модель распознавания речи (GigaAM, около 1 ГБ в памяти) в образ не кладём: вопросы пишут текстом
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    DATA_DIR=/data \
    VOICES_DIR=/data/voices \
    DEMO_MODE=1
EXPOSE 8000
CMD ["python", "-m", "app"]
