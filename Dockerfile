FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src/ src/
RUN pip install --no-cache-dir .

ENV CHROMADB_PATH=/data/chromadb

EXPOSE 8080

CMD ["nt-mcp", "serve", "--transport", "streamable-http", "--allowed-host", "*"]
