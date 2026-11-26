# Python Code for the CRUD Module

# Updated to include error handling for connection issues and CRUD operations
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient
from bson.objectid import ObjectId
from pymongo.errors import PyMongoError

# Custom exceptions for database configuration and operations.
class DatabaseConfigurationError(ValueError):
    """Raised when required database configuration is invalid or missing."""
    pass


class DatabaseConnectionError(RuntimeError):
    """Raised when a connection to MongoDB cannot be established."""
    pass


class DatabaseOperationError(RuntimeError):
    """Raised when a database operation cannot be completed."""
    pass

class AnimalShelter(object): 
    """ CRUD operations for Animal collection in MongoDB """ 

    def __init__(self):
        """Initialize and validate the MongoDB connection."""

        # Load configuration from the project's .env file.
        # Existing environment variables take precedence.
        env_path = Path(__file__).resolve().parent / ".env"
        load_dotenv(dotenv_path=env_path, override=False)

        # Retrieve database configuration from environment variables.
        mongo_uri = os.getenv("MONGO_URI")
        database_name = os.getenv("MONGO_DATABASE")
        collection_name = os.getenv("MONGO_COLLECTION")

        # Verify that all required configuration values are available.
        required_config = {
            "MONGO_URI": mongo_uri,
            "MONGO_DATABASE": database_name,
            "MONGO_COLLECTION": collection_name
        }

        missing_config = [
            name for name, value in required_config.items()
            if not value or not value.strip()
        ]

        if missing_config:
            raise DatabaseConfigurationError(
                "Missing required database configuration: "
                + ", ".join(missing_config)
            )

        # Initialize the client reference for safe error cleanup.
        self.client = None

        try:
            # Initialize the MongoDB client.
            self.client = MongoClient(
                mongo_uri,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000
            )

            # Explicitly verify that MongoDB is reachable.
            self.client.admin.command("ping")

            # Initialize database and collection references.
            self.database = self.client[database_name]
            self.collection = self.database[collection_name]

        except (PyMongoError, ValueError):
            # Release resources if initialization fails.
            if self.client is not None:
                self.client.close()

            # Raise a sanitized exception without exposing connection details.
            raise DatabaseConnectionError(
                "Unable to establish a MongoDB connection "
                "or initialize the configured database."
            ) from None

    # Close the MongoDB connection when the instance is no longer needed.
    def close(self):
        if self.client is not None:
            self.client.close()
            self.client = None

    # Implement context management to ensure proper resource cleanup.
    def __enter__(self):
        return self

    # Automatically close the connection when leaving a context.
    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

        # Do not suppress exceptions raised inside the context.
        return False

    # Creates a new document in the MongoDB collection
    def create(self, data):
        # Verify that the supplied data is a dictionary.
        if data is None or not isinstance(data, dict):
            return False

        # Attempt to insert the document into the collection and return success status
        try:
            result = self.collection.insert_one(data)
            return bool(result.inserted_id)

        # Handle any exceptions that occur during the insert operation and raise a custom error
        except PyMongoError:
            raise DatabaseOperationError(
                "Unable to create the animal record."
            ) from None

    # Reads documents from the MongoDB collection based on the provided query
    def read(self, query):
        # Verify that the supplied query is a dictionary.
        if query is None or not isinstance(query, dict):
            return []

        # Attempt to retrieve documents matching the query and return them as a list and handle any exceptions that occur during the read operation
        try:
            cursor = self.collection.find(query)
            return list(cursor)
        except PyMongoError:
            raise DatabaseOperationError(
                "Unable to retrieve animal records."
            ) from None
    
    # Updates documents in the MongoDB collection based on the provided query and data
    def update(self, query, data):
        # Verify that the supplied query and data are dictionaries.
        if (
            query is None
            or not isinstance(query, dict)
            or not isinstance(data, dict)
        ):
            return 0

        # Attempt to update documents matching the query with the provided data and return the count of modified documents and handle any exceptions that occur during the update operation
        try:
            result = self.collection.update_many(
                query,
                {"$set": data}
            )

            return result.modified_count
        except PyMongoError:
            raise DatabaseOperationError(
                "Unable to update animal records."
            ) from None

    # Deletes documents from the MongoDB collection based on the provided query
    def delete(self, query):
        # Verify that the supplied query is a dictionary.
        if query is None or not isinstance(query, dict):
            return 0

        # Attempt to delete documents matching the query and return the count of deleted documents and handle any exceptions that occur during the delete operation
        try:
            result = self.collection.delete_many(query)
            return result.deleted_count
        except PyMongoError:
            raise DatabaseOperationError(
                "Unable to delete animal records."
            ) from None