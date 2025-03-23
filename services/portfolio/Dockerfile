# ---------- Base stage ----------
FROM python:3.12-slim AS base

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --no-cache-dir -e "."

COPY src/ ./src/
COPY migrations/ ./migrations/
COPY alembic.ini ./

# ---------- Development stage ----------
FROM base AS development

RUN pip install --no-cache-dir -e ".[dev]"

EXPOSE 8001
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8001", "--reload"]

# ---------- Production stage ----------
FROM base AS production

RUN addgroup --system bastion && \
    adduser --system --ingroup bastion bastion
USER bastion

EXPOSE 8001
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "4"]
