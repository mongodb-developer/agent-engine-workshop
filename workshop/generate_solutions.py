#!/usr/bin/env python3
"""Regenerate workshop/solutions/ from travel-agent/ and workshop/starter/.

Each solution is the state of the exercise files after one challenge. Writing
them by hand means a copy of every fix per stage, so they are derived instead:
from the finished agent in travel-agent/, with later challenges' changes
undone. Code that only the pre-migration agent has, such as load_mcp_tools,
is taken from the starter.

    python3 workshop/generate_solutions.py            # write
    python3 workshop/generate_solutions.py --check    # fail if stale

--check also fails if the starter's unchanged code has drifted from the
finished agent's.
"""

import argparse
import ast
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
FINISHED = REPO / "travel-agent"
STARTER = REPO / "workshop" / "starter"
SOLUTIONS = REPO / "workshop" / "solutions"

AGENT = "agents/trip-planner"
MAIN = f"{AGENT}/src/trip_planner/main.py"
TOOLS = f"{AGENT}/src/trip_planner/tools.py"
MANIFEST = f"{AGENT}/agent.yaml"
CONFIG = "project-config.yaml"
EXERCISE_FILES = (MAIN, TOOLS, MANIFEST, CONFIG)


def replace(text: str, old: str, new: str) -> str:
    """Replace exactly one occurrence, or stop: the code this keys on has changed."""
    if text.count(old) != 1:
        raise SystemExit(
            f"Expected exactly one occurrence of:\n{old}\n"
            "The code this script keys on has changed. Update the script to match."
        )
    return text.replace(old, new)


def top_level(source: str, name: str) -> str:
    """Return the source of the top-level function, class, or assignment called `name`."""
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name == name:
            return ast.get_source_segment(source, node)
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == name for t in node.targets
        ):
            return ast.get_source_segment(source, node)
    raise KeyError(name)


def without_memory(main: str) -> str:
    """Undo challenge 6: no recall, no memories in the state or the prompt."""
    main = replace(
        main,
        "from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolCall, ToolMessage",
        "from langchain_core.messages import AIMessage, AnyMessage, ToolCall, ToolMessage",
    )
    main = replace(
        main,
        "from trip_planner.system_message import MEMORY_PROMPT, SYSTEM_PROMPT",
        "from trip_planner.system_message import SYSTEM_PROMPT",
    )
    main = replace(main, "    memories: str\n", "")
    main = replace(main, top_level(main, "recall") + "\n\n\n", "")
    main = replace(main, '("system", SYSTEM_PROMPT + MEMORY_PROMPT),', '("system", SYSTEM_PROMPT),')
    return replace(
        main,
        '''    def agent_node(state: TravelAgentState) -> dict:
        messages = state["messages"]
        # Recall once per user turn; the tool-calling steps that follow reuse it
        memories = state.get("memories")
        if memories is None or isinstance(messages[-1], HumanMessage):
            memories = recall(messages)
        response = llm_with_tools.invoke({"messages": messages, "memories": memories})
        return {"messages": [response], "memories": memories}
''',
        '''    def agent_node(state: TravelAgentState) -> dict:
        response = llm_with_tools.invoke({"messages": state["messages"]})
        return {"messages": [response]}
''',
    )


def with_mcp_client_in_code(main: str, starter_main: str) -> str:
    """Undo challenge 3: the agent connects to the MCP server itself."""
    load_mcp_tools = top_level(starter_main, "load_mcp_tools")
    main = replace(main, "import logging\n", "import asyncio\nimport logging\nimport os\n")
    main = replace(
        main,
        "from langchain_core.runnables import RunnableConfig\n",
        "from langchain_core.runnables import RunnableConfig\n"
        "from langchain_core.tools import BaseTool\n"
        "from langchain_mcp_adapters.client import MultiServerMCPClient\n",
    )
    main = replace(main, "\n\n@app.entrypoint\n", f"\n\n{load_mcp_tools}\n\n\n@app.entrypoint\n")
    main = replace(main, "    tools = app.get_tools()\n", "    tools = app.get_tools() + load_mcp_tools()\n")
    main = replace(main, "llm.bind_tools(app.get_tool_schemas())", "llm.bind_tools(tools)")
    main = replace(main, "    def tool_node(", "    async def tool_node(")
    return replace(
        main,
        'results.append(tools_map[tool_call["name"]].invoke(tool_call, config))',
        'results.append(await tools_map[tool_call["name"]].ainvoke(tool_call, config))',
    )


def without_memory_feature(manifest: str) -> str:
    """Undo challenge 6 in agent.yaml."""
    return replace(
        manifest,
        "# Memory requires VOYAGE_API_KEY. Memory settings are in project-config.yaml at the project root.\n"
        "features:\n  memory: true\n",
        "",
    )


def build() -> dict[str, dict[str, str]]:
    finished = {f: (FINISHED / f).read_text() for f in EXERCISE_FILES}
    starter = {f: (STARTER / f).read_text() for f in EXERCISE_FILES}
    main_03 = without_memory(finished[MAIN])
    return {
        "02-wrap-with-app": {
            MAIN: with_mcp_client_in_code(main_03, starter[MAIN]),
            TOOLS: finished[TOOLS],
            MANIFEST: starter[MANIFEST],
            CONFIG: starter[CONFIG],
        },
        "03-agent-yaml": {
            MAIN: main_03,
            TOOLS: finished[TOOLS],
            MANIFEST: without_memory_feature(finished[MANIFEST]),
            CONFIG: starter[CONFIG],
        },
        "06-memory": finished,
    }


def starter_drift() -> list[str]:
    """Code the migration doesn't touch must match between the starter and the finished agent."""
    shared = {
        TOOLS: (
            "MAX_RESULTS", "CATALOG_COLLECTIONS", "BLOCKED_STAGES", "MCP_LIST_COLLECTIONS",
            "MCP_COLLECTION_SCHEMA", "MCP_AGGREGATE", "MCP_CONNECTION_ID", "database_name",
            "get_database", "pipeline_keys", "restrict_to_catalog", "find_one_match",
            "validate_booking",
        ),
        MAIN: ("pending_tool_calls",),
    }
    drift = []
    for path, names in shared.items():
        starter, finished = (STARTER / path).read_text(), (FINISHED / path).read_text()
        drift += [f"{path}: {n}" for n in names if top_level(starter, n) != top_level(finished, n)]
    return drift


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if anything is out of date")
    args = parser.parse_args()

    stale = []
    for stage, files in build().items():
        for path, content in files.items():
            if path.endswith(".py"):
                ast.parse(content)  # never ship a solution that does not parse
            target = SOLUTIONS / stage / path
            if args.check:
                if not target.exists() or target.read_text() != content:
                    stale.append(f"{stage}/{path}")
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content)
                print(f"wrote {target.relative_to(REPO)}")

    expected = {f"{stage}/{path}" for stage, files in build().items() for path in files}
    extra = [
        str(p.relative_to(SOLUTIONS))
        for p in SOLUTIONS.rglob("*")
        if p.is_file()
        and "__pycache__" not in p.parts
        and str(p.relative_to(SOLUTIONS)) not in expected
    ]

    problems = []
    if stale:
        problems.append("Out of date: " + ", ".join(stale) + "\nRun: python3 workshop/generate_solutions.py")
    if extra:
        problems.append("Not generated by this script: " + ", ".join(extra))
    if drift := starter_drift():
        problems.append(
            "The starter differs from travel-agent/ in code the migration doesn't touch: "
            + ", ".join(drift)
        )
    if args.check and problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    if drift:
        print(problems[-1], file=sys.stderr)
        return 1
    if args.check:
        print("Solutions are up to date, and the starter matches the finished agent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
