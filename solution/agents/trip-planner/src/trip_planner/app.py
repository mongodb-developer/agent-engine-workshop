"""The Agent Engine App, shared by main.py and tools.py."""

from agent_engine_sdk_langgraph import App

# TODO: Create an instance of the App class. This is used to register the agent's tools and graph with Agent Engine.
# Hint: See Example: https://www.mongodb.com/docs/agentengine/sdk/python/packages/agent-engine-sdk-langgraph/docs/api/runtime/#app
app = App(app_name="trip-planner")
