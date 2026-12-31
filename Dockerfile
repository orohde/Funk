FROM python:3.13-slim

WORKDIR /app

COPY pyproject.toml VERSION README.md ./
COPY pakete/ pakete/
COPY src/ src/
COPY VERSION src/funk/VERSION
RUN pip install --no-cache-dir ./pakete/*.whl . && rm -rf src build pakete

ENV FUNK_DATA=/data \
    FUNK_PORT=8000 \
    HOME=/tmp \
    PYTHONUNBUFFERED=1

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD ["python3", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/version', timeout=5)"]

COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["funk"]
