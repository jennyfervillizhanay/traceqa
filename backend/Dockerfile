FROM python:3.14-slim AS base
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --upgrade pip==26.2 && python -m pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home traceqa
COPY --chown=traceqa:traceqa . .
USER traceqa
EXPOSE 8094
FROM base AS test
RUN pip install --user --no-cache-dir -r requirements-dev.txt
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"]
FROM base AS runtime
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port 8094"]
