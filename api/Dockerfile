FROM python:3.13-slim AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY api/requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt
RUN useradd --system --no-create-home app && mkdir /data && chown app /data
ENV ONBOARDING_DB=/data/onboarding.sqlite3
COPY onboarding.py .
COPY api/onboarding_api onboarding_api

FROM base AS test
COPY api/requirements-test.txt .
RUN pip install --no-cache-dir -r requirements-test.txt
COPY api/tests tests
USER app
CMD ["python", "-m", "unittest", "discover", "-s", "tests", "-v"]

FROM base AS app
USER app
CMD ["uvicorn", "onboarding_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
