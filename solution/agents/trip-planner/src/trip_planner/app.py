"""The Agent Engine App, shared by main.py and tools.py."""

from agent_engine_sdk_langgraph import App

# Create the Agent Engine App. The agent gets its LLM, tools, checkpointer and memory from it.
app = App(app_name="trip-planner")
