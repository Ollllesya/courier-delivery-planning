FROM python:3.12.16-slim AS builder
WORKDIR /srv
RUN pip install --no-cache-dir uv==0.13.7
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project
COPY app ./app
RUN uv sync --frozen --no-dev

FROM python:3.12.16-slim
RUN useradd --create-home --shell /usr/sbin/nologin app
WORKDIR /srv
COPY --from=builder --chown=app:app /srv /srv
COPY --chown=app:app alembic.ini ./
COPY --chown=app:app alembic ./alembic
RUN mkdir -p /srv/data/osm && chown -R app:app /srv/data
ENV PATH="/srv/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER app
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
