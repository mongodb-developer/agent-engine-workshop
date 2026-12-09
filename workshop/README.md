# Workshop files

The lab starts from the travel agent as a plain LangGraph app, before it was
migrated to Agent Engine, and attendees do the migration. Those files live here,
so the VM image never hand-edits anything and the exercise is version-controlled
alongside the finished agent.

## Layout

| Path | What it is |
|---|---|
| `starter/` | What attendees start from. Copied over `travel-agent/` at image build time. |
| `solutions/` | The exercise files after each challenge that changes code. For instructors and for testing the track's checks. |
| `generate_solutions.py` | Regenerates `solutions/` from `travel-agent/` and `starter/`. |

`travel-agent/` itself stays complete and runnable: it is the finished agent.

## The starter

The starter changes four files. Everything else comes from `travel-agent/`.

| File | Before the migration |
|---|---|
| `main.py` | `MongoDBSaver`, the MCP client in code (`load_mcp_tools`), an async tool node, and a terminal chat loop |
| `tools.py` | LangChain `@tool` functions that read the user from the run's config |
| `agent.yaml` | A skeleton with `<PLACEHOLDER>` values |
| `project-config.yaml` | Memory settings with the extraction model left as placeholders |

Code markers are `TODO(challenge N)` comments; YAML markers are `<PLACEHOLDER>`
values. CI asserts the starter still has them, because losing one means shipping
an answer, and that `travel-agent/` has none.

The starter is written by hand. Code the migration doesn't touch, such as
`restrict_to_catalog`, must match `travel-agent/` exactly; `--check` compares
them.

## Solutions are generated, not written

Change `travel-agent/` (or the starter), then regenerate:

```bash
python3 workshop/generate_solutions.py
```

CI runs `--check`, which fails if a solution was edited directly or is stale.

| Solution | Challenge |
|---|---|
| `02-wrap-with-app/` | Wrap the agent with `App`: `app.llm`, `@app.tool()`, `app.checkpointer()`, `@app.entrypoint`, `app.run()` |
| `03-agent-yaml/` | Declare it in `agent.yaml`, and take the MCP tools from the App |
| `06-memory/` | Long-term memory. This is `travel-agent/` |

The other challenges change no code.

## Dependencies

`pyproject.toml` and `uv.lock` are the finished agent's, and the starter keeps
them. They already include the Agent Engine SDK and no longer include
`langgraph-checkpoint-mongodb` or `langchain-mcp-adapters`, so the starter's two
imports of those show as unresolved in the editor until the migration removes
them. This keeps the lock, and the VM's package cache, the same for the whole lab.

## Releases

The VM image clones this repo at a tag. After merging a change the lab needs,
tag it (`v0.1.0`, `v0.2.0`, ...) and bump the tag in the image's `setup.sh`.
