# Python Code for the CRUD Module

# Updated to include error handling for connection issues and CRUD operations
import os
import math
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient
from bson.objectid import ObjectId
from pymongo.errors import PyMongoError
from copy import deepcopy

# Custom exceptions for database configuration and operations.
# Raised when required database configuration is invalid or missing
class DatabaseConfigurationError(ValueError):
    pass

# Raised when a connection to MongoDB cannot be established
class DatabaseConnectionError(RuntimeError):
    pass

# Raised when a database operation cannot be completed
class DatabaseOperationError(RuntimeError):
    pass

# Raised when the data provided for a database operation is invalid
class DatabaseValidationError(ValueError):
    pass

# The AnimalShelter class provides CRUD operations for managing animal records in a MongoDB collection.
class AnimalShelter(object):

    # Supported string fields in the animal shelter dataset.
    STRING_FIELDS = frozenset({
        "age_upon_outcome",
        "animal_id",
        "animal_type",
        "breed",
        "color",
        "date_of_birth",
        "datetime",
        "monthyear",
        "name",
        "outcome_subtype",
        "outcome_type",
        "sex_upon_outcome"
    })

    # Supported integer fields.
    INTEGER_FIELDS = frozenset({
        "1"
    })

    # Supported numeric fields.
    NUMERIC_FIELDS = frozenset({
        "age_upon_outcome_in_weeks",
        "location_lat",
        "location_long"
    })

    # Fields that may legitimately contain null values.
    NULLABLE_FIELDS = frozenset({
        "name",
        "outcome_subtype",
        "outcome_type"
    })

    # All fields supported by database queries.
    ALLOWED_FIELDS = (
        STRING_FIELDS
        | INTEGER_FIELDS
        | NUMERIC_FIELDS
        | frozenset({"_id"})
    )

    # Fields permitted in create and update operations.
    WRITABLE_FIELDS = (
        ALLOWED_FIELDS - frozenset({"_id"})
    )

    # Minimum fields required when creating a new animal record.
    REQUIRED_CREATE_FIELDS = frozenset({
        "animal_id",
        "animal_type",
        "breed",
        "sex_upon_outcome",
        "age_upon_outcome_in_weeks"
    })

    # MongoDB operators supported by the application.
    ALLOWED_QUERY_OPERATORS = frozenset({
        "$eq",
        "$in",
        "$gt",
        "$gte",
        "$lt",
        "$lte"
    })

    # Operators used for numeric range comparisons.
    RANGE_QUERY_OPERATORS = frozenset({
        "$gt",
        "$gte",
        "$lt",
        "$lte"
    })

    # Fields that support numeric range comparisons.
    RANGE_QUERY_FIELDS = (
        INTEGER_FIELDS | NUMERIC_FIELDS
    )

    # Maximum number of values allowed in an $in query.
    MAX_IN_VALUES = 100

    # Maximum permitted string length.
    MAX_STRING_LENGTH = 1024

    # Maximum documents permitted in one bulk write operation.
    MAX_BULK_RECORDS = 100

    # Pagination configuration
    DEFAULT_PAGE = 1
    DEFAULT_PAGE_SIZE = 10
    MAX_PAGE_SIZE = 100
    MAX_PAGE_OFFSET = 100_000

    # Sorting configuration
    SORTABLE_FIELDS = ALLOWED_FIELDS
    ALLOWED_SORT_DIRECTIONS = frozenset({1, -1})
    MAX_SORT_FIELDS = 3
    DEFAULT_SORT = (("_id", 1),)

    # The constructor initializes the MongoDB client, database, and collection references.
    def __init__(self):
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

    # Validate a field name and its corresponding value for database operations
    @classmethod
    def _validate_field_value(cls, field, value, *, for_write=False):

        # Reject unsupported field names.
        if field not in cls.ALLOWED_FIELDS:
            raise DatabaseValidationError(
                "Unsupported database field."
            )

        # Prevent direct modification of MongoDB identifiers.
        if for_write and field not in cls.WRITABLE_FIELDS:
            raise DatabaseValidationError(
                "The specified field cannot be modified."
            )

        # Handle permitted null values.
        if value is None:
            if field in cls.NULLABLE_FIELDS:
                return

            raise DatabaseValidationError(
                f"Field '{field}' does not permit null values."
            )

        # Validate MongoDB identifiers.
        if field == "_id":
            if not isinstance(value, ObjectId):
                raise DatabaseValidationError(
                    "The '_id' field requires a valid ObjectId."
                )

            return

        # Validate string fields.
        if field in cls.STRING_FIELDS:

            if not isinstance(value, str):
                raise DatabaseValidationError(
                    f"Field '{field}' requires a string value."
                )

            # Verify that the string can be encoded for BSON storage.
            try:
                value.encode("utf-8")
            except UnicodeEncodeError:
                raise DatabaseValidationError(
                    f"Field '{field}' contains invalid Unicode characters."
                ) from None

            if len(value) > cls.MAX_STRING_LENGTH:
                raise DatabaseValidationError(
                    f"Field '{field}' exceeds the maximum string length."
                )

            if for_write and not value.strip():
                raise DatabaseValidationError(
                    f"Field '{field}' cannot contain an empty string."
                )

            return

        # Validate integer fields.
        if field in cls.INTEGER_FIELDS:

            if type(value) is not int:
                raise DatabaseValidationError(
                    f"Field '{field}' requires an integer value."
                )

            # Ensure compatibility with BSON signed 64-bit integers.
            if not -(2**63) <= value <= (2**63 - 1):
                raise DatabaseValidationError(
                    f"Field '{field}' exceeds the supported integer range."
                )

            if for_write and value < 0:
                raise DatabaseValidationError(
                    f"Field '{field}' cannot be negative."
                )

            return

        # Validate numeric fields.
        if field in cls.NUMERIC_FIELDS:

            # Explicitly reject Boolean values.
            if type(value) not in (int, float):
                raise DatabaseValidationError(
                    f"Field '{field}' requires a numeric value."
                )

            # Reject integers that cannot be encoded as BSON.
            if type(value) is int:
                if not -(2**63) <= value <= (2**63 - 1):
                    raise DatabaseValidationError(
                        f"Field '{field}' exceeds the supported numeric range."
                    )

            # Reject NaN and positive or negative infinity.
            if not math.isfinite(value):
                raise DatabaseValidationError(
                    f"Field '{field}' requires a finite numeric value."
                )

            # Apply domain-specific restrictions to written data.
            if for_write:

                if field == "age_upon_outcome_in_weeks" and value < 0:
                    raise DatabaseValidationError(
                        "Animal age cannot be negative."
                    )

                if field == "location_lat" and not -90 <= value <= 90:
                    raise DatabaseValidationError(
                        "Latitude must be between -90 and 90."
                    )

                if field == "location_long" and not -180 <= value <= 180:
                    raise DatabaseValidationError(
                        "Longitude must be between -180 and 180."
                    )

            return

    # Validate the consistency of numeric range conditions.
    @classmethod
    def _validate_range_conditions(cls, field, conditions):

        # Reject multiple lower-bound operators.
        if "$gt" in conditions and "$gte" in conditions:
            raise DatabaseValidationError(
                f"Field '{field}' contains multiple lower bounds."
            )

        # Reject multiple upper-bound operators.
        if "$lt" in conditions and "$lte" in conditions:
            raise DatabaseValidationError(
                f"Field '{field}' contains multiple upper bounds."
            )

        lower_operator = None
        upper_operator = None

        # Determine the lower-bound operator.
        if "$gt" in conditions:
            lower_operator = "$gt"

        elif "$gte" in conditions:
            lower_operator = "$gte"

        # Determine the upper-bound operator.
        if "$lt" in conditions:
            upper_operator = "$lt"

        elif "$lte" in conditions:
            upper_operator = "$lte"

        # A single boundary is valid.
        if lower_operator is None or upper_operator is None:
            return

        lower_value = conditions[lower_operator]
        upper_value = conditions[upper_operator]

        # Reject reversed numeric ranges.
        if lower_value > upper_value:
            raise DatabaseValidationError(
                f"Field '{field}' contains an invalid numeric range."
            )

        # Equal boundaries are valid only when both are inclusive.
        if lower_value == upper_value:
            if lower_operator == "$gt" or upper_operator == "$lt":
                raise DatabaseValidationError(
                    f"Field '{field}' contains an empty numeric range."
                )

    # Validate a MongoDB query before database execution.
    @classmethod
    def _validate_query(cls, query, *, allow_empty=True):

        # Queries must be dictionaries.
        if not isinstance(query, dict):
            raise DatabaseValidationError(
                "Database queries must be dictionaries."
            )

        # Determine whether an empty query is permitted.
        if not query:
            if allow_empty:
                return

            raise DatabaseValidationError(
                "An empty query is not permitted for this operation."
            )

        # Validate each field and its associated condition.
        for field, condition in query.items():

            # Reject unsupported or invalid field names.
            if not isinstance(field, str) or field not in cls.ALLOWED_FIELDS:
                raise DatabaseValidationError(
                    "Unsupported database field in query."
                )

            # Direct equality condition.
            if not isinstance(condition, dict):

                cls._validate_field_value(
                    field,
                    condition
                )

                continue

            # Reject empty operator dictionaries.
            if not condition:
                raise DatabaseValidationError(
                    f"Field '{field}' contains an empty query condition."
                )

            # Verify that all operators are supported.
            for operator in condition:

                if operator not in cls.ALLOWED_QUERY_OPERATORS:
                    raise DatabaseValidationError(
                        f"Field '{field}' contains an unsupported query operator."
                    )

            # Equality and membership conditions must stand alone.
            if "$eq" in condition or "$in" in condition:

                if len(condition) != 1:
                    raise DatabaseValidationError(
                        f"Field '{field}' contains incompatible query operators."
                    )

            # Validate each operator and its associated value.
            for operator, value in condition.items():

                if operator == "$eq":

                    cls._validate_field_value(
                        field,
                        value
                    )

                elif operator == "$in":

                    # Membership queries require a nonempty list.
                    if not isinstance(value, list) or not value:
                        raise DatabaseValidationError(
                            f"Field '{field}' requires a nonempty list for $in."
                        )

                    # Restrict excessively large membership queries.
                    if len(value) > cls.MAX_IN_VALUES:
                        raise DatabaseValidationError(
                            f"Field '{field}' exceeds the maximum $in list size."
                        )

                    # Validate every individual membership value.
                    for item in value:

                        cls._validate_field_value(
                            field,
                            item
                        )

                elif operator in cls.RANGE_QUERY_OPERATORS:

                    # Range comparisons are restricted to numeric fields.
                    if field not in cls.RANGE_QUERY_FIELDS:
                        raise DatabaseValidationError(
                            f"Field '{field}' does not support numeric ranges."
                        )

                    cls._validate_field_value(
                        field,
                        value
                    )

            # Validate the relationship between numeric boundaries.
            if any(
                operator in cls.RANGE_QUERY_OPERATORS
                for operator in condition
            ):
                cls._validate_range_conditions(
                    field,
                    condition
                )

    # Validate the data provided for create or update operations
    @classmethod
    def _validate_write_data(cls, data, *, require_complete=False):

        # Write data must be supplied as a dictionary.
        if not isinstance(data, dict):
            raise DatabaseValidationError(
                "Animal record data must be a dictionary."
            )

        # Reject empty create or update data.
        if not data:
            raise DatabaseValidationError(
                "Animal record data cannot be empty."
            )

        # Validate every supplied field and value.
        for field, value in data.items():

            # Reject invalid or unsupported field names.
            if not isinstance(field, str) or field not in cls.ALLOWED_FIELDS:
                raise DatabaseValidationError(
                    "Unsupported database field in write data."
                )

            # Prevent modification of protected database fields.
            if field not in cls.WRITABLE_FIELDS:
                raise DatabaseValidationError(
                    "The specified field cannot be modified."
                )

            # Reuse the existing field-value validation rules.
            cls._validate_field_value(
                field,
                value,
                for_write=True
            )

        # Require minimum record information for create operations.
        if require_complete:

            missing_fields = (
                cls.REQUIRED_CREATE_FIELDS - data.keys()
            )

            if missing_fields:
                raise DatabaseValidationError(
                    "Missing required animal record fields: "
                    + ", ".join(sorted(missing_fields))
                )

    # Validate and normalize a unique MongoDB record identifier
    @classmethod
    def _validate_record_id(cls, record_id):

        if isinstance(record_id, ObjectId):
            return record_id

        if isinstance(record_id, str):

            if (
                len(record_id) == 24
                and ObjectId.is_valid(record_id)
            ):
                return ObjectId(record_id)

        raise DatabaseValidationError(
            "A valid MongoDB ObjectId or "
            "24-character hexadecimal identifier is required."
        )

    # Require explicit confirmation for bulk write operations.
    @classmethod
    def _validate_bulk_confirmation(cls, confirm):

        if confirm is not True:
            raise DatabaseValidationError(
                "Bulk operations require explicit confirmation."
            )

    # Retrieve a bounded snapshot of matching document IDs for bulk operations
    def _get_bulk_record_ids(self, query):

        self._validate_query(
            query,
            allow_empty=False
        )

        try:
            cursor = (
                self.collection.find(
                    query,
                    {"_id": 1}
                )
                .sort("_id", 1)
                .limit(self.MAX_BULK_RECORDS + 1)
            )

            records = list(cursor)

        except PyMongoError:
            raise DatabaseOperationError(
                "Unable to identify records for the bulk operation."
            ) from None

        if len(records) > self.MAX_BULK_RECORDS:
            raise DatabaseValidationError(
                f"Bulk operations cannot affect more than "
                f"{self.MAX_BULK_RECORDS} records at once."
            )

        return [
            self._validate_record_id(record["_id"])
            for record in records
        ]


    # Validate pagination parameters and calculate the offset.
    @classmethod
    def _validate_pagination(cls, page, page_size):

        if type(page) is not int:
            raise DatabaseValidationError(
                "Page number must be an integer."
            )

        if page < 1:
            raise DatabaseValidationError(
                "Page number must be at least 1."
            )

        if type(page_size) is not int:
            raise DatabaseValidationError(
                "Page size must be an integer."
            )

        if not 1 <= page_size <= cls.MAX_PAGE_SIZE:
            raise DatabaseValidationError(
                f"Page size must be between 1 and "
                f"{cls.MAX_PAGE_SIZE}."
            )

        offset = (page - 1) * page_size

        if offset > cls.MAX_PAGE_OFFSET:
            raise DatabaseValidationError(
                f"Pagination offset cannot exceed "
                f"{cls.MAX_PAGE_OFFSET:,} records."
            )

        return offset


    # Validate sorting instructions and ensure deterministic ordering.
    @classmethod
    def _validate_sort(cls, sort):

        # Preserve the existing default sorting behavior.
        if sort is None:
            return list(cls.DEFAULT_SORT)

        # Require a list or tuple of sorting instructions.
        if not isinstance(sort, (list, tuple)):
            raise DatabaseValidationError(
                "Sort instructions must be a list or tuple."
            )

        # Reject empty sorting instructions.
        if not sort:
            raise DatabaseValidationError(
                "Sort instructions cannot be empty."
            )

        # Limit the number of user-requested sort fields.
        if len(sort) > cls.MAX_SORT_FIELDS:
            raise DatabaseValidationError(
                f"Sorting cannot contain more than "
                f"{cls.MAX_SORT_FIELDS} fields."
            )

        validated_sort = []
        used_fields = set()

        for instruction in sort:

            # Each instruction must contain a field and direction.
            if (
                not isinstance(instruction, (list, tuple))
                or len(instruction) != 2
            ):
                raise DatabaseValidationError(
                    "Each sort instruction must contain "
                    "a field and direction."
                )

            field, direction = instruction

            # Reject unsupported fields.
            if (
                not isinstance(field, str)
                or field not in cls.SORTABLE_FIELDS
            ):
                raise DatabaseValidationError(
                    "Unsupported sorting field."
                )

            # Reject repeated sorting fields.
            if field in used_fields:
                raise DatabaseValidationError(
                    "Duplicate sorting fields are not allowed."
                )

            # Reject invalid directions, including Boolean values.
            if (
                type(direction) is not int
                or direction not in cls.ALLOWED_SORT_DIRECTIONS
            ):
                raise DatabaseValidationError(
                    "Sort direction must be 1 or -1."
                )

            validated_sort.append((field, direction))
            used_fields.add(field)

        # Ensure records with equal sort values have a stable order.
        if "_id" not in used_fields:
            validated_sort.append(("_id", 1))

        return validated_sort


    # Validate and safely combine database filter conditions.
    @classmethod
    def _compose_query(
        cls,
        base_query,
        additional_filter=None
    ):

        # Validate the original query independently.
        cls._validate_query(
            base_query,
            allow_empty=True
        )

        # Preserve the existing behavior when no additional
        # filter is supplied.
        if additional_filter is None:
            return deepcopy(base_query)

        # Validate the additional filter independently.
        cls._validate_query(
            additional_filter,
            allow_empty=True
        )

        # Copy both queries to protect caller-owned data.
        validated_base = deepcopy(base_query)

        validated_filter = deepcopy(additional_filter)

        # If neither query contains conditions, return all records.
        if not validated_base and not validated_filter:
            return {}

        # If the base query is empty, use the additional filter.
        if not validated_base:
            return validated_filter

        # If the additional filter is empty, use the base query.
        if not validated_filter:
            return validated_base

        # Preserve all conditions without overwriting shared fields.
        return {
            "$and": [
                validated_base,
                validated_filter
            ]
        }

    # Creates a new document in the MongoDB collection
    def create(self, data):

        # Validate the data before submitting it to MongoDB.
        self._validate_write_data(
            data,
            require_complete=True
        )

        try:
            # Copy the supplied dictionary so MongoDB does not
            # add the generated _id to the caller's original data.
            result = self.collection.insert_one(data.copy())

            return bool(result.inserted_id)

        except PyMongoError:
            raise DatabaseOperationError(
                "Unable to create the animal record."
            ) from None

    # Reads documents from the MongoDB collection based on the provided query
    def read(self, query):

        # Empty queries remain permitted for read operations.
        self._validate_query(
            query,
            allow_empty=True
        )

        try:
            cursor = self.collection.find(query)

            return list(cursor)

        except PyMongoError:
            raise DatabaseOperationError(
                "Unable to retrieve animal records."
            ) from None

    # Reads documents from the MongoDB collection based on the provided query with pagination support
    def read_paginated(self, query, page=DEFAULT_PAGE, page_size=DEFAULT_PAGE_SIZE, *, sort=None, additional_filter=None):

        validated_query = self._compose_query(query, additional_filter)

        offset = self._validate_pagination(page, page_size)

        validated_sort = self._validate_sort(sort)

        try:
            total_records = self.collection.count_documents(validated_query)

            total_pages = (total_records + page_size - 1) // page_size

            if offset >= total_records:
                records = []

            else:

                cursor = self.collection.find(validated_query)

                # Preserve existing single-field cursor behavior.
                if len(validated_sort) == 1:

                    field, direction = validated_sort[0]

                    cursor = cursor.sort(field, direction)

                else:

                    cursor = cursor.sort(validated_sort)

                cursor = (
                    cursor
                    .skip(offset)
                    .limit(page_size)
                )

                records = list(cursor)

            return {
                "records": records,
                "page": page,
                "page_size": page_size,
                "total_records": total_records,
                "total_pages": total_pages,
                "has_previous": (
                    total_pages > 0 and page > 1
                ),
                "has_next": (
                    page < total_pages
                    and offset + page_size <= self.MAX_PAGE_OFFSET
                )
            }

        except PyMongoError:
            raise DatabaseOperationError(
                "Unable to retrieve paginated animal records."
            ) from None

    # Calculate breed distribution across all matching animal outcome records
    # using MongoDB aggregation.
    #
    # The base query and optional additional filter are independently
    # validated and safely composed.
    #
    # Results are sorted by descending record count, followed by ascending
    # breed value.
    #
    # Args:
    #     query: Base database query.
    #     additional_filter: Optional additional criteria that narrow the base
    #         query.
    #
    # Returns:
    #     A list of dictionaries containing breed values and their matching
    #     record counts. Returns an empty list when no records match.
    #
    # Raises:
    #     DatabaseValidationError: If the base query or additional filter is
    #         invalid.
    #     DatabaseOperationError: If the aggregation operation fails.
    def get_breed_distribution(self,query, *, additional_filter=None):

        validated_query = self._compose_query(query, additional_filter)

        pipeline = [
            {
                "$match": validated_query
            },
            {
                "$group": {
                    "_id": "$breed",
                    "count": {
                        "$sum": 1
                    }
                }
            },
            {
                "$sort": {
                    "count": -1,
                    "_id": 1
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "breed": "$_id",
                    "count": 1
                }
            }
        ]

        try:

            return list(
                self.collection.aggregate(pipeline)
            )

        except PyMongoError:

            raise DatabaseOperationError(
                "Unable to calculate animal breed distribution."
            ) from None
        
    # Updates a single document in the MongoDB collection based on the provided record ID and data
    def update(self, record_id, data):

        validated_id = self._validate_record_id(record_id)

        self._validate_write_data(
            data,
            require_complete=False
        )

        try:
            result = self.collection.update_one(
                {"_id": validated_id},
                {"$set": data},
                upsert=False
            )

            return result.modified_count

        except PyMongoError:
            raise DatabaseOperationError(
                "Unable to update the animal record."
            ) from None

    # Deletes a single document from the MongoDB collection based on the provided record ID
    def delete(self, record_id):

        validated_id = self._validate_record_id(record_id)

        try:
            result = self.collection.delete_one(
                {"_id": validated_id}
            )

            return result.deleted_count

        except PyMongoError:
            raise DatabaseOperationError(
                "Unable to delete the animal record."
            ) from None

    # Bulk update operation for multiple documents in the MongoDB collection based on the provided query and data
    def bulk_update(self, query, data, *, confirm=False):

        # Require explicit confirmation.
        self._validate_bulk_confirmation(confirm)

        # Validate the selection criteria and update data.
        self._validate_query(
            query,
            allow_empty=False
        )

        self._validate_write_data(
            data,
            require_complete=False
        )

        # Preserve validated inputs for the operation.
        validated_query = deepcopy(query)
        validated_data = deepcopy(data)

        # Retrieve a bounded snapshot of matching identifiers.
        record_ids = self._get_bulk_record_ids(
            validated_query
        )

        # Avoid unnecessary writes when no records match.
        if not record_ids:
            return 0

        # Restrict the update to selected identifiers that
        # still satisfy the original query.
        bounded_query = {
            "$and": [
                validated_query,
                {"_id": {"$in": record_ids}}
            ]
        }

        try:
            result = self.collection.update_many(
                bounded_query,
                {"$set": validated_data},
                upsert=False
            )

            return result.modified_count

        except PyMongoError:
            raise DatabaseOperationError(
                "Unable to update the selected animal records."
            ) from None

    # Bulk delete operation for multiple documents in the MongoDB collection based on the provided query
    def bulk_delete(self, query, *, confirm=False):

        # Require explicit confirmation.
        self._validate_bulk_confirmation(confirm)

        # Validate the selection criteria.
        self._validate_query(
            query,
            allow_empty=False
        )

        # Preserve the validated query.
        validated_query = deepcopy(query)

        # Retrieve a bounded snapshot of matching identifiers.
        record_ids = self._get_bulk_record_ids(
            validated_query
        )

        # Avoid unnecessary writes when no records match.
        if not record_ids:
            return 0

        # Restrict deletion to selected identifiers that
        # still satisfy the original query.
        bounded_query = {
            "$and": [
                validated_query,
                {"_id": {"$in": record_ids}}
            ]
        }

        try:
            result = self.collection.delete_many(
                bounded_query
            )

            return result.deleted_count

        except PyMongoError:
            raise DatabaseOperationError(
                "Unable to delete the selected animal records."
            ) from None

        