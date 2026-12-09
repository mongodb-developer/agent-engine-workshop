# Agent Engine Workshop

Run a LangGraph agent on MongoDB Atlas Agent Engine.

- `solution/`: the finished agent.
- `template/`: the four files attendees fill in, with `<CODE_BLOCK_N>`
  placeholders where `solution/` has Agent Engine code. The lab lays them over
  `solution/`.

The lab's challenges hold the answers, and their checks compare against
`solution/`. When you change code in `solution/` outside a placeholder, make the
same change in `template/`, then run `instruqt track test` before you tag.

The lab image clones this repo at a tag. To release a change, tag it and bump
`WORKSHOP_REF` in the image's `setup.sh`.

The travel agent is adapted from the travel-agent template in
[agent-engine-examples](https://github.com/mongodb/agent-engine-examples), under
the same [license](LICENSE). It's changed to run on one machine with Gemini:

- `agent.yaml` uses the open-source MongoDB MCP server, which `scripts/start.sh`
  runs against the local Atlas cluster, instead of Atlas Managed MCP.
- `tools.py` passes the MCP server's `"preconfigured"` connection to every
  MongoDB tool.
- `llm.py` and `project-config.yaml` use Gemini.
- `uv.lock` is committed and pins every package. Run `uv lock` after changing
  `pyproject.toml`.
