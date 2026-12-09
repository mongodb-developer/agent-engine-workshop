# Travel Agent

A LangGraph travel agent that searches flights and listings through the MongoDB
MCP server, books them once the traveler approves, and saves its runs to
MongoDB. In this workshop you migrate it to MongoDB Atlas Agent Engine.

The places to change are marked `TODO(challenge N)` in the code and
`<PLACEHOLDER>` in the YAML files. Each challenge tells you what to write.

| File | What it is |
|---|---|
| `agents/trip-planner/src/trip_planner/main.py` | The LangGraph graph, and how it runs |
| `agents/trip-planner/src/trip_planner/tools.py` | The booking tools, and the check on MCP calls |
| `agents/trip-planner/src/trip_planner/llm.py` | The Gemini model |
| `agents/trip-planner/agent.yaml` | The Agent Engine manifest, which you fill in |
| `project-config.yaml` | Memory settings, which you fill in |
| `agents/trip-planner/dev.yaml` | The local stack's ports and cluster |
| `agents/trip-planner/scripts/start.sh` | Starts the MCP server and the local stack, then loads the catalog |
