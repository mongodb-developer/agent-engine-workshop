# Travel Agent

A LangGraph travel agent running on MongoDB Atlas Agent Engine. It searches
flights and listings through the MongoDB MCP server, creates bookings after the
traveler approves them, and remembers traveler preferences across conversations.

This is the finished state of the workshop: the agent after it has been migrated
to Agent Engine. It's adapted from the travel-agent template in
[agent-engine-examples](https://github.com/mongodb/agent-engine-examples) to run
entirely on one machine, with Gemini.

## How it runs locally

| Piece | Local | When deployed |
|---|---|---|
| Cluster | Atlas Local container started by `agentengine dev up` | Your Atlas cluster |
| MongoDB MCP server | Open-source MCP server container started by `scripts/start.sh` | Atlas Managed MCP |
| LLM | Gemini (`src/trip_planner/llm.py`) | Gemini |

The MCP server connects to the local cluster read-only. The agent passes
`"preconfigured"` as the connection ID of every MongoDB tool, and
`restrict_to_catalog` in `tools.py` limits it to the `flights` and `listings`
collections.

## Run it

Requirements: Docker, [uv](https://docs.astral.sh/uv/), and the `agentengine`
CLI. Local development needs no Agent Engine sign-in.

```bash
cd agents/trip-planner
cp env.example .env   # then set LLM_API_KEY (Gemini) and VOYAGE_API_KEY
scripts/start.sh      # MCP server, `agentengine dev up`, then the sample data and indexes
```

Open the playground at `http://localhost:3000`. Stop the stack with
`agentengine dev stop`.

## Package versions

`agents/trip-planner/uv.lock` pins every package. The local stack installs from
it with `uv sync --frozen`. After changing dependencies in `pyproject.toml`, run
`uv lock` and commit the new lock file.

## Layout

```text
travel-agent/
├── project-config.yaml        # memory settings shared by all agents
└── agents/
    └── trip-planner/
        ├── agent.yaml         # entrypoint, MCP server, sandboxes, egress
        ├── dev.yaml           # local stack: ports, local cluster
        ├── env.example
        ├── pyproject.toml
        ├── uv.lock
        ├── data/              # flights.json, listings.json
        ├── scripts/
        │   ├── seed_data.py
        │   └── start.sh
        └── src/trip_planner/
            ├── llm.py
            ├── main.py
            ├── system_message.py
            └── tools.py
```
