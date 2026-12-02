FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HUB_CACHE=/models
WORKDIR /app
COPY requirements-base.lock ./
RUN pip install --no-cache-dir -r requirements-base.lock \
    && useradd --create-home --uid 10001 docflow \
    && mkdir /data /models && chown docflow:docflow /data /models
COPY run.py ./
COPY docflow ./docflow
COPY examples ./examples
USER docflow
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/readyz', timeout=3)"
CMD ["python", "run.py", "--host", "0.0.0.0", "--data", "/data"]

FROM base AS embeddings
USER root
COPY requirements.txt requirements-embeddings.txt ./
RUN pip install --no-cache-dir -r requirements-embeddings.txt
USER docflow
