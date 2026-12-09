# /// script
# requires-python = ">=3.11"
# dependencies = ["pymongo>=4.9", "python-dotenv>=1.0"]
# ///
"""Load the flights and listings in data/ into MongoDB.

Reads MONGODB_URI and MONGODB_DATABASE from the environment or from .env in the
current directory. With no MONGODB_URI, it uses the local Atlas cluster that
`agentengine dev up` starts on port 27017 (see dev.yaml). Re-running replaces the
flights and listings collections and rebuilds their indexes.
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import ASCENDING, DESCENDING, MongoClient

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

load_dotenv(Path.cwd() / ".env")
LOCAL_URI = "mongodb://localhost:27017/?directConnection=true"
database = MongoClient(os.environ.get("MONGODB_URI") or LOCAL_URI)[
    os.environ.get("MONGODB_DATABASE", "travel_agent")
]
# One index per query shape: the agent's searches, and the lookups in tools.py.
INDEXES = {
    "flights": [
        [("from_city", ASCENDING), ("to_city", ASCENDING), ("price_usd", ASCENDING)],
        [("flight_number", ASCENDING), ("to_city", ASCENDING)],
    ],
    "listings": [
        [("address.market", ASCENDING), ("accommodates", ASCENDING), ("price", ASCENDING)],
        [("name", ASCENDING), ("address.market", ASCENDING)],
    ],
    "bookings": [
        [("user_id", ASCENDING), ("created_at", DESCENDING)],
    ],
}

for name in ("flights", "listings"):
    docs = json.loads((DATA_DIR / f"{name}.json").read_text())
    database[name].drop()
    database[name].insert_many(docs)
    print(f"Loaded {len(docs)} documents into {database.name}.{name}")

for name, indexes in INDEXES.items():
    for keys in indexes:
        database[name].create_index(keys)
    print(f"Indexed {database.name}.{name}")
