"""Travel agent on MongoDB Atlas Agent Engine."""

from typing import Annotated, Dict, List, TypedDict

from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import interrupt

from trip_planner.app import app
from trip_planner.llm import build_llm
from trip_planner.system_message import MEMORY_PROMPT, SYSTEM_PROMPT
from trip_planner.tools import DATABASE, restrict_to_catalog


# Define the graph state
# We will track chat messages and the user's approval for write actions
class GraphState(TypedDict):
    messages: Annotated[list, add_messages]
    approved: bool


# Define the human-in-the-loop node
def confirm_node(state: GraphState) -> Dict:
    """Pause for human approval and record the decision to the graph state."""
    # Get all the `create_booking` tool calls from the last message in the graph state
    bookings = [
        call for call in state["messages"][-1].tool_calls if call["name"] == "create_booking"
    ]
    # Suspend the graph using the `interrupt` function in LangGraph and surface the booking(s) for approval
    answer = interrupt(
        {
            "question": "Create this booking? Reply with y or n.",
            "bookings": [call["args"] for call in bookings],
        }
    )
    # Write the user's approval decision to the `approved` attribute of the graph state
    return {"approved": str(answer).strip().lower() == "y"}


# Define conditional routing function
def route_tools(state: GraphState):
    """Route to `confirm` for a booking, to `tools` for other tool calls, and to END otherwise."""
    # Get the last AI message from the graph state
    ai_message = state["messages"][-1]
    # If there are no tool calls, route to END
    if not getattr(ai_message, "tool_calls", None):
        return END
    # If the last AI message contains a `create_booking` tool call, route to the `confirm` node
    if any(call["name"] == "create_booking" for call in ai_message.tool_calls):
        return "confirm"
    # For any other tool calls, route to the `tools` node
    return "tools"


# TODO: Mark the app's entrypoint. Agent Engine calls this function to build the graph that handles each request.
# Hint: See Example: https://www.mongodb.com/docs/agentengine/sdk/python/packages/agent-engine-sdk-langgraph/docs/api/runtime/#app
@app.entrypoint
def build_agent():
    # TODO: Route LLM calls through Agent Engine.
    # Hint: https://www.mongodb.com/docs/agentengine/sdk/python/packages/agent-engine-sdk-langgraph/docs/api/runtime/#llm
    # Hint: The LLM instance is defined in the `build_llm()` function.
    llm = app.llm(build_llm())

    # TODO: Get the tools from `app`.
    # Hint: https://www.mongodb.com/docs/agentengine/sdk/python/packages/agent-engine-sdk-langgraph/docs/api/runtime/#get_tools
    tools = app.get_tools()

    tools_map = {tool.name: tool for tool in tools}

    # Create a prompt template which includes the system prompt and a placeholder for the `messages`
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT + MEMORY_PROMPT),
            MessagesPlaceholder(variable_name="messages"),
        ]
    )
    # Pre-fill `top_k`, `tool_names` and `database` in the prompt template
    prompt = prompt.partial(top_k=5, tool_names=", ".join(tools_map), database=DATABASE)

    # TODO: Get the tool schemas from `app`.
    # Hint: https://www.mongodb.com/docs/agentengine/sdk/python/packages/agent-engine-sdk-langgraph/docs/api/runtime/#get_tool_schemas
    bind_tools = llm.bind_tools(app.get_tool_schemas())

    # Chain the `prompt` with the tool-augmented LLM
    llm_with_tools = prompt | bind_tools

    # Define the agent node
    def agent_node(state: GraphState) -> Dict[str, List]:
        messages = state["messages"]
        # Get the most recent user message
        user_message = next(m.text for m in reversed(messages) if isinstance(m, HumanMessage))
        # Search long-term memory for context relevant to the user's message
        memories = app.memory.build_context(query=user_message, max_tokens=2000).formatted_context
        # Invoke the tool-augmented LLM with the `memories` and `messages`
        result = llm_with_tools.invoke(
            {"memories": memories or "No memories yet.", "messages": messages}
        )
        return {"messages": [result]}

    # Define the tool node
    def tool_node(state: GraphState, config: RunnableConfig) -> Dict[str, List]:
        result = []
        # Get the list of tool calls from messages
        tool_calls = state["messages"][-1].tool_calls
        for tool_call in tool_calls:
            # Run the `create_booking` tool only if the user approved it
            if tool_call["name"] == "create_booking" and not state.get("approved"):
                result.append(
                    ToolMessage(
                        content=(
                            "The traveler did NOT approve this booking. Nothing was saved. "
                            "Ask them what they would like to change."
                        ),
                        tool_call_id=tool_call["id"],
                    )
                )
                continue
            # Limit MongoDB MCP calls to the catalog, and send any error back to the LLM
            try:
                tool_call = restrict_to_catalog(tool_call)
            except ValueError as e:
                result.append(
                    ToolMessage(content=f"Error: {e}", tool_call_id=tool_call["id"], status="error")
                )
                continue
            # Get the tool from `tools_map` using the `name` attribute of the `tool_call`
            tool = tools_map[tool_call["name"]]
            # Invoke the `tool` with the whole `tool_call` and the runtime `config`.
            # It returns a ToolMessage, which Agent Engine uses to pause and resume tool calls.
            result.append(tool.invoke(tool_call, config))
        return {"messages": result}

    # Instantiate the graph and add the nodes
    graph = StateGraph(GraphState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.add_node("confirm", confirm_node)
    # Add the fixed edges
    graph.add_edge(START, "agent")
    graph.add_edge("tools", "agent")
    graph.add_edge("confirm", "tools")
    # Add the conditional edges from the `agent` node
    graph.add_conditional_edges(
        "agent",
        route_tools,
        {"tools": "tools", "confirm": "confirm", END: END},
    )

    # TODO: Use Agent Engine's checkpointer to persist state and short-term memory.
    # Hint: https://www.mongodb.com/docs/agentengine/sdk/python/packages/agent-engine-sdk-langgraph/docs/api/runtime/#checkpointer
    return graph.compile(checkpointer=app.checkpointer())


def main() -> None:
    """Run the travel agent."""
    # TODO: Start the agent's runtime.
    # Hint: https://www.mongodb.com/docs/agentengine/sdk/python/packages/agent-engine-sdk-langgraph/docs/api/runtime/#run
    app.run()


if __name__ == "__main__":
    main()
