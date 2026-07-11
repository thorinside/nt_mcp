FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src/ src/
COPY claude-plugin/ claude-plugin/
COPY entrypoint.sh /entrypoint.sh
RUN pip install --no-cache-dir . && chmod +x /entrypoint.sh

ENV SEARCH_DB_PATH=/data/search.db

EXPOSE 8080

ENTRYPOINT ["/entrypoint.sh"]
