"""The booking tool, and the limits on MongoDB MCP tool calls."""

import json
import os
from datetime import datetime, timezone
from typing import Literal

from langchain_core.messages import ToolCall
from pymongo import MongoClient

from trip_planner.app import app

DATABASE = os.environ.get("MONGODB_DATABASE", "travel_agent")
# Connects on first use. Agent Engine sets MONGODB_URI for the local Atlas cluster.
mongodb_client = MongoClient(os.environ.get("MONGODB_URI") or None, appname="trip-planner")
bookings = mongodb_client[DATABASE]["bookings"]

# Collections the MongoDB MCP tools may read
CATALOG_COLLECTIONS = ["flights", "listings"]
# Stages that write data or read other collections
BLOCKED_STAGES = ["$out", "$merge", "$lookup", "$graphLookup", "$unionWith"]
MAX_RESULTS = 20


# Define a custom tool to save booking details to MongoDB
# TODO: Register the tool with Agent Engine.
# Hint: See Example: https://www.mongodb.com/docs/agentengine/sdk/python/packages/agent-engine-sdk-langgraph/docs/api/runtime/#app
<CODE_BLOCK_2>
def create_booking(
    booking_type: Literal["flight", "accommodation"],
    traveler_name: str,
    destination: str,
    item_name: str,
    price_usd: float,
    travelers: int = 1,
) -> str:
    """Save booking details to the bookings collection.

    Args:
        booking_type: Either "flight" or "accommodation".
        traveler_name: Full name of the traveler making the booking.
        destination: Destination city, e.g. "Barcelona".
        item_name: Flight number for flights, or listing name for accommodation.
        price_usd: Total price of this booking in USD.
        travelers: Number of travelers. Defaults to 1.
    """
    # Build the booking document to insert into MongoDB
    booking = {
        # The user who made the request, so each traveler's bookings stay separate
        "user_id": app.get_current_user_id(),
        "booking_type": booking_type,
        "traveler_name": traveler_name,
        "destination": destination,
        "item_name": item_name,
        "price_usd": price_usd,
        "travelers": travelers,
        "created_at": datetime.now(timezone.utc),
    }
    # Insert the `booking` document into the `bookings` collection
    bookings.insert_one(booking)
    return f"Booked {booking_type} to {destination}: {item_name}. Total price ${price_usd:.2f} for {travelers} travelers."


def restrict_to_catalog(tool_call: ToolCall) -> ToolCall:
    """Limit MongoDB MCP tool calls to reading flights and listings.

    Without this check, the agent could read other travelers' bookings.

    Returns:
        The tool call to run, with a $limit stage added to aggregations.

    Raises:
        ValueError: If the call reads outside the catalog or uses a blocked stage.
    """
    name, args = tool_call["name"], tool_call["args"]
    # Only check the MongoDB MCP tools
    if not name.startswith("mongodb__"):
        return tool_call
    if args.get("database") != DATABASE:
        raise ValueError(f'You can only read the "{DATABASE}" database.')
    if name == "mongodb__list_collections":
        return tool_call
    if args.get("collection") not in CATALOG_COLLECTIONS:
        raise ValueError(f"You can only read these collections: {', '.join(CATALOG_COLLECTIONS)}.")
    if name != "mongodb__aggregate":
        return tool_call
    pipeline = args.get("pipeline")
    if not isinstance(pipeline, list):
        raise ValueError("The pipeline must be a list of stages.")
    # Look for blocked stages anywhere in the pipeline, including nested stages such as $facet
    pipeline_text = json.dumps(pipeline)
    if blocked := [stage for stage in BLOCKED_STAGES if f'"{stage}"' in pipeline_text]:
        raise ValueError(f"These stages are not allowed: {', '.join(blocked)}.")
    # Cap the results, even if the pipeline has no $limit
    return {**tool_call, "args": {**args, "pipeline": [*pipeline, {"$limit": MAX_RESULTS}]}}
