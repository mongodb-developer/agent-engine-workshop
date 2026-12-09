#!/usr/bin/env bash
# Start the local stack with the MongoDB MCP server next to it, then load the
# sample catalog. Extra arguments are passed to `agentengine dev up`.
#
# The agent discovers its MCP tools when it starts, so the MCP server must be
# running first. It also has to be on the stack's Docker network, which
# `agentengine dev up` normally creates. This script creates that network
# first, with the labels Docker Compose expects, so the MCP server can start
# before the agent.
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

# Read-only MCP server for the local Atlas cluster. It publishes no host port:
# only containers on the stack's network can reach it, which is why binding to
# 0.0.0.0 inside the container is acceptable here.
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
