"""Lazy PyMongo access; importing the API never requires a live database."""
import os
from functools import lru_cache

DESCENDING = -1


class DatabaseConfigurationError(RuntimeError):
    """Raised when required database configuration is absent."""


@lru_cache(maxsize=1)
def get_client():
    from pymongo import MongoClient
    uri = os.getenv("MONGODB_URI")
    if not uri:
        raise DatabaseConfigurationError("MONGODB_URI is not configured")
    return MongoClient(uri, serverSelectionTimeoutMS=3000, connectTimeoutMS=3000)


def get_database():
    name = os.getenv("MONGODB_DB_NAME")
    if not name:
        raise DatabaseConfigurationError("MONGODB_DB_NAME is not configured")
    return get_client()[name]


def get_predictions():
    collection = get_database().predictions
    collection.create_index([("ticker", 1), ("created_at", DESCENDING)])
    collection.create_index([("created_at", DESCENDING)])
    return collection


def check_database():
    get_client().admin.command("ping")
    return True
