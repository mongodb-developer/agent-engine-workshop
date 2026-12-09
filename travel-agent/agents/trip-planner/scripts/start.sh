#!/usr/bin/env bash
# Start the MongoDB MCP server and the local stack, then load the catalog.
# Extra arguments go to `agentengine dev up`.
set -euo pipefail
cd "$(dirname "$0")/.."

APP=$(awk '/^name:/ {print $2; exit}' agent.yaml)
NETWORK="${APP}_default"
MCP_CONTAINER="${APP}-mcp"
MCP_IMAGE="mongodb/mongodb-mcp-server:3.4.0"

if ! docker network inspect "$NETWORK" >/dev/null 2>&1; then
  docker network create \
    --label com.docker.compose.project="$APP" \
    --label com.docker.compose.network=default \
    "$NETWORK" >/dev/null
fi

# The agent loads its MCP tools at startup, so the server goes on the stack's
# network first. It publishes no host port.
docker rm -f "$MCP_CONTAINER" >/dev/null 2>&1 || true
docker run -d --name "$MCP_CONTAINER" --restart unless-stopped \
  --network "$NETWORK" --network-alias mcp.mongodb \
  -e MDB_MCP_CONNECTION_STRING="mongodb://mongodb:27017/?directConnection=true" \
  -e MDB_MCP_READ_ONLY=true \
  -e MDB_MCP_TRANSPORT=http \
  -e MDB_MCP_HTTP_HOST=0.0.0.0 \
  -e MDB_MCP_HTTP_PORT=3000 \
  -e MDB_MCP_DANGEROUS_HOST_BINDING=true \
  -e MDB_MCP_TELEMETRY=disabled \
  "$MCP_IMAGE" >/dev/null
echo "Started MongoDB MCP server ($MCP_CONTAINER)"

agentengine dev up "$@"
uv run --frozen python scripts/seed_data.py
