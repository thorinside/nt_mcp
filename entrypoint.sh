#!/bin/sh
set -eu

SEARCH_DB_PATH="${SEARCH_DB_PATH:-/data/search.db}"
INDEX_BUNDLE_PATH="${INDEX_BUNDLE_PATH:-/data/index-bundle.json.gz}"

if [ ! -f "$SEARCH_DB_PATH" ] && [ -f "$INDEX_BUNDLE_PATH" ]; then
  echo "Initializing SQLite search index from $INDEX_BUNDLE_PATH"
  nt-mcp import-index "$INDEX_BUNDLE_PATH"
fi

exec nt-mcp serve --transport streamable-http
