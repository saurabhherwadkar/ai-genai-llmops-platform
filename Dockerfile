FROM python:3.11-slim as builder
WORKDIR /app
RUN pip install --no-cache-dir poetry==1.8.4
COPY pyproject.toml poetry.lock* ./
RUN poetry export -f requirements.txt --without-hashes --output requirements.txt

FROM python:3.11-slim as runtime
WORKDIR /app
RUN useradd --create-home --shell /bin/bash appuser
COPY --from=builder /app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ ./src/
COPY config/ ./config/
RUN mkdir -p logs data/prompts && chown -R appuser:appuser /app
USER appuser
ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import httpx; r = httpx.get('http://localhost:8000/api/v1/health'); r.raise_for_status()"
CMD ["python", "-m", "uvicorn", "llmops_platform.main:app", "--host", "0.0.0.0", "--port", "8000"]
