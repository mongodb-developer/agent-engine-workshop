# Travel Agent

A LangGraph travel agent on MongoDB Atlas Agent Engine. It searches flights and
listings with the MongoDB MCP server, books them once the traveler approves, and
remembers traveler preferences across conversations.

It's the travel-agent template from
[agent-engine-examples](https://github.com/mongodb/agent-engine-examples),
changed to run on one machine with Gemini:

- `agent.yaml` uses the open-source MongoDB MCP server, which `scripts/start.sh`
  runs against the local Atlas cluster, instead of Atlas Managed MCP.
- `tools.py` passes the MCP server's `"preconfigured"` connection to every
  MongoDB tool.
- `llm.py` and `project-config.yaml` use Gemini.
- `uv.lock` is committed and pins every package. Run `uv lock` after changing
  `pyproject.toml`.
