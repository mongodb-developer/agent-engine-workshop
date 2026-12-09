# Travel Agent

A LangGraph travel agent that searches flights and listings with the MongoDB MCP
server and books them once the traveler approves. In this workshop you migrate it
to MongoDB Atlas Agent Engine.

Fill in the `TODO(challenge N)` comments in the code and the `<PLACEHOLDER>`
values in the YAML files. Each challenge tells you which ones.

| File | What it is |
|---|---|
| `agents/trip-planner/src/trip_planner/main.py` | The graph, and how it runs |
| `agents/trip-planner/src/trip_planner/tools.py` | The booking tools, and the check on MCP calls |
| `agents/trip-planner/agent.yaml` | The Agent Engine manifest |
| `project-config.yaml` | Memory settings |
