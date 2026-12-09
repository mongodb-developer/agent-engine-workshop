"""Travel agent built with LangGraph, running on Atlas Agent Engine."""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, AnyMessage, ToolCall, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import interrupt
from agent_engine_sdk_langgraph import App

from trip_planner.llm import build_llm
from trip_planner.system_message import SYSTEM_PROMPT
from trip_planner.tools import database_name, register, restrict_to_catalog

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-8s | %(message)s")
logger = logging.getLogger(__name__)
load_dotenv()

app = App(app_name="trip-planner")

register(app)


class TravelAgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    approved: bool  # the traveler's decision on a pending booking


def pending_tool_calls(state: TravelAgentState) -> list[ToolCall]:
    """Return the tool calls in the latest message, if the LLM made any."""
    last = state["messages"][-1]
    return last.tool_calls if isinstance(last, AIMessage) else []


def load_mcp_tools() -> list[BaseTool]:
    """Connect to the MongoDB MCP server and return its tools, named mongodb__<tool>."""
    client = MultiServerMCPClient(
        {"mongodb": {"transport": "streamable_http", "url": os.environ["MDB_MCP_URL"]}}
    )
    tools = asyncio.run(client.get_tools())
    for t in tools:
        t.name = "mongodb__" + t.name.replace("-", "_")
    return tools


@app.entrypoint
def build_agent() -> CompiledStateGraph:
    """Build the LangGraph agent."""
    logger.info("Building trip-planner graph")
    llm = app.llm(build_llm())
    tools = app.get_tools() + load_mcp_tools()
    tools_map = {t.name: t for t in tools}
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder(variable_name="messages"),
        ]
    ).partial(
        top_k=5,
        tool_names=", ".join(tools_map),
        database=database_name(),
    )
    llm_with_tools = prompt | llm.bind_tools(tools)

    def agent_node(state: TravelAgentState) -> dict:
        response = llm_with_tools.invoke({"messages": state["messages"]})
        return {"messages": [response]}

    async def tool_node(state: TravelAgentState, config: RunnableConfig) -> dict:
        results = []
        for tool_call in pending_tool_calls(state):
            if tool_call["name"] == "create_booking" and not state.get("approved"):
                results.append(
                    ToolMessage(
                        content=(
                            "The traveler did NOT approve this booking. Nothing was saved. "
                            "Ask them what they would like to change."
                        ),
                        name=tool_call["name"],
                        tool_call_id=tool_call["id"],
                    )
                )
                continue
            try:
                tool_call = restrict_to_catalog(tool_call)
            except ValueError as e:
                args = tool_call["args"]
                logger.warning(
                    "Blocked %s call on %s.%s: %s",
                    tool_call["name"],
                    args.get("database"),
                    args.get("collection"),
                    e,
                )
                results.append(
                    ToolMessage(
                        content=f"Error: {e}",
                        name=tool_call["name"],
                        tool_call_id=tool_call["id"],
                        status="error",
                    )
                )
                continue
            results.append(await tools_map[tool_call["name"]].ainvoke(tool_call, config))
        return {"messages": results}

    def confirm_node(state: TravelAgentState) -> dict:
        pending = [call for call in pending_tool_calls(state) if call["name"] == "create_booking"]
        answer = interrupt(
            {
                "question": "Create this booking? Reply with y or n.",
                "bookings": [call["args"] for call in pending],
            }
        )
        return {"approved": str(answer).strip().lower() == "y"}

    def route_tools(state: TravelAgentState) -> str:
        tool_calls = pending_tool_calls(state)
        if not tool_calls:
            return END
        if any(call["name"] == "create_booking" for call in tool_calls):
            return "confirm"
        return "tools"

    builder = StateGraph(TravelAgentState)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", tool_node)
    builder.add_node("confirm", confirm_node)
    builder.add_edge(START, "agent")
    builder.add_edge("tools", "agent")
    builder.add_edge("confirm", "tools")
    builder.add_conditional_edges(
        "agent", route_tools, {"tools": "tools", "confirm": "confirm", END: END}
    )
    return builder.compile(checkpointer=app.checkpointer())


def main() -> None:
    """Run the travel agent."""
    app.run()


if __name__ == "__main__":
    main()
