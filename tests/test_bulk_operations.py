# Automated tests for the bulk operations of the AnimalShelter class
from copy import deepcopy
from unittest.mock import Mock

import pytest
from bson.objectid import ObjectId

from pymongo.errors import (
    PyMongoError,
    OperationFailure,
    AutoReconnect
)

from CRUD_Python_Module import (
    AnimalShelter,
    DatabaseValidationError,
    DatabaseOperationError
)


QUERY = {"animal_id": "A704287"}

CHANGES = {"name": "Updated Name"}

ERROR_TYPES = [
    PyMongoError,
    OperationFailure,
    AutoReconnect
]


@pytest.fixture
def db():
    shelter = AnimalShelter.__new__(AnimalShelter)
    shelter.collection = Mock()
    return shelter


def configure_selection(db, size):
    """Configure a mocked cursor containing matching IDs."""

    identifiers = [
        ObjectId() for _ in range(size)
    ]

    cursor = Mock()

    cursor.sort.return_value = cursor

    cursor.limit.return_value = [
        {"_id": record_id}
        for record_id in identifiers
    ]

    db.collection.find.return_value = cursor

    return identifiers, cursor


def assert_no_writes(db):
    """Verify that no database write methods were called."""

    db.collection.insert_one.assert_not_called()
    db.collection.update_one.assert_not_called()
    db.collection.update_many.assert_not_called()
    db.collection.delete_one.assert_not_called()
    db.collection.delete_many.assert_not_called()


def invoke_bulk_operation(db, method, query, **kwargs):
    """Invoke the requested public bulk operation."""

    if method == "bulk_update":
        return db.bulk_update(
            query,
            CHANGES.copy(),
            **kwargs
        )

    return db.bulk_delete(query, **kwargs)


# --------------------------------------------------
# Bulk operation configuration and confirmation
# --------------------------------------------------

def test_maximum_bulk_record_limit():

    assert AnimalShelter.MAX_BULK_RECORDS == 100


def test_explicit_confirmation():

    AnimalShelter._validate_bulk_confirmation(True)


@pytest.mark.parametrize(
    "confirmation",
    [
        False,
        None,
        1,
        0,
        "True",
        "yes",
        "",
        [],
        [True],
        {},
        {"confirm": True},
        1.0
    ]
)
def test_invalid_bulk_confirmation(confirmation):

    with pytest.raises(DatabaseValidationError) as error:

        AnimalShelter._validate_bulk_confirmation(
            confirmation
        )

    assert str(error.value) == (
        "Bulk operations require explicit confirmation."
    )


# --------------------------------------------------
# Bounded record selection
# --------------------------------------------------

@pytest.mark.parametrize(
    "size",
    [0, 1, 50, 99, 100]
)
def test_valid_bulk_selection_size(db, size):

    identifiers, cursor = configure_selection(db, size)

    assert db._get_bulk_record_ids(QUERY) == identifiers

    db.collection.find.assert_called_once_with(
        QUERY,
        {"_id": 1}
    )

    cursor.sort.assert_called_once_with("_id", 1)

    cursor.limit.assert_called_once_with(101)

    assert_no_writes(db)


def test_oversized_bulk_selection(db):

    _, cursor = configure_selection(db, 101)

    with pytest.raises(DatabaseValidationError) as error:

        db._get_bulk_record_ids(QUERY)

    assert str(error.value) == (
        "Bulk operations cannot affect more than "
        "100 records at once."
    )

    cursor.limit.assert_called_once_with(101)

    assert_no_writes(db)


@pytest.mark.parametrize(
    "query",
    [
        {},
        None,
        "Dog",
        [],
        {"invalid_field": "Dog"},
        {"animal_type": {"$ne": "Dog"}},
        {"animal_type": {"$in": []}},
        {"age_upon_outcome_in_weeks": "52"},
        {"$where": "return true"},
        {"animal_type.value": "Dog"}
    ]
)
def test_invalid_bulk_selection_query(db, query):

    with pytest.raises(DatabaseValidationError):

        db._get_bulk_record_ids(query)

    assert not db.collection.mock_calls


@pytest.mark.parametrize("error_type", ERROR_TYPES)
def test_bulk_selection_database_failure(db, error_type):

    db.collection.find.side_effect = error_type(
        "Simulated sensitive database error"
    )

    with pytest.raises(DatabaseOperationError) as error:

        db._get_bulk_record_ids(QUERY)

    assert str(error.value) == (
        "Unable to identify records for the bulk operation."
    )

    assert "sensitive" not in str(error.value)

    assert error.value.__suppress_context__ is True

    assert_no_writes(db)


def test_bulk_selection_cursor_iteration_failure(db):

    def failing_cursor():

        yield {"_id": ObjectId()}

        raise AutoReconnect(
            "Simulated sensitive cursor error"
        )

    cursor = Mock()

    cursor.sort.return_value = cursor

    cursor.limit.return_value = failing_cursor()

    db.collection.find.return_value = cursor

    with pytest.raises(DatabaseOperationError) as error:

        db._get_bulk_record_ids(QUERY)

    assert str(error.value) == (
        "Unable to identify records for the bulk operation."
    )

    assert "sensitive" not in str(error.value)

    assert error.value.__suppress_context__ is True

    assert_no_writes(db)


# --------------------------------------------------
# Successful public bulk operations
# --------------------------------------------------

@pytest.mark.parametrize("size", [1, 3, 100])
def test_successful_bulk_update(db, size):

    identifiers, cursor = configure_selection(db, size)

    db.collection.update_many.return_value = Mock(
        modified_count=size
    )

    assert db.bulk_update(
        QUERY,
        CHANGES,
        confirm=True
    ) == size

    db.collection.find.assert_called_once_with(
        QUERY,
        {"_id": 1}
    )

    cursor.sort.assert_called_once_with("_id", 1)

    cursor.limit.assert_called_once_with(101)

    db.collection.update_many.assert_called_once_with(
        {
            "$and": [
                QUERY,
                {"_id": {"$in": identifiers}}
            ]
        },
        {"$set": CHANGES},
        upsert=False
    )

    db.collection.update_one.assert_not_called()

    db.collection.delete_many.assert_not_called()


@pytest.mark.parametrize("size", [1, 3, 100])
def test_successful_bulk_delete(db, size):

    identifiers, cursor = configure_selection(db, size)

    db.collection.delete_many.return_value = Mock(
        deleted_count=size
    )

    assert db.bulk_delete(
        QUERY,
        confirm=True
    ) == size

    db.collection.find.assert_called_once_with(
        QUERY,
        {"_id": 1}
    )

    cursor.sort.assert_called_once_with("_id", 1)

    cursor.limit.assert_called_once_with(101)

    db.collection.delete_many.assert_called_once_with(
        {
            "$and": [
                QUERY,
                {"_id": {"$in": identifiers}}
            ]
        }
    )

    db.collection.delete_one.assert_not_called()

    db.collection.update_many.assert_not_called()


@pytest.mark.parametrize(
    "method",
    ["bulk_update", "bulk_delete"]
)
def test_bulk_operation_without_matches(db, method):

    configure_selection(db, 0)

    assert invoke_bulk_operation(
        db,
        method,
        QUERY,
        confirm=True
    ) == 0

    assert_no_writes(db)


@pytest.mark.parametrize("modified_count", [0, 1, 2, 3])
def test_bulk_update_returns_actual_count(
    db,
    modified_count
):

    configure_selection(db, 3)

    db.collection.update_many.return_value = Mock(
        modified_count=modified_count
    )

    assert db.bulk_update(
        QUERY,
        CHANGES,
        confirm=True
    ) == modified_count


@pytest.mark.parametrize("deleted_count", [0, 1, 2, 3])
def test_bulk_delete_returns_actual_count(
    db,
    deleted_count
):

    configure_selection(db, 3)

    db.collection.delete_many.return_value = Mock(
        deleted_count=deleted_count
    )

    assert db.bulk_delete(
        QUERY,
        confirm=True
    ) == deleted_count


def test_bulk_update_preserves_inputs(db):

    query = {
        "animal_type": {"$in": ["Dog", "Cat"]}
    }

    changes = {
        "name": "Updated Name",
        "age_upon_outcome_in_weeks": 52
    }

    original_query = deepcopy(query)
    original_changes = deepcopy(changes)

    configure_selection(db, 3)

    db.collection.update_many.return_value = Mock(
        modified_count=3
    )

    db.bulk_update(
        query,
        changes,
        confirm=True
    )

    assert query == original_query
    assert changes == original_changes

    args = db.collection.update_many.call_args.args

    assert args[0]["$and"][0] is not query

    assert (
        args[0]["$and"][0]["animal_type"]["$in"]
        is not query["animal_type"]["$in"]
    )

    assert args[1]["$set"] is not changes


def test_bulk_delete_preserves_query(db):

    query = {
        "animal_type": {"$in": ["Dog", "Cat"]}
    }

    original_query = deepcopy(query)

    configure_selection(db, 3)

    db.collection.delete_many.return_value = Mock(
        deleted_count=3
    )

    db.bulk_delete(query, confirm=True)

    assert query == original_query

    args = db.collection.delete_many.call_args.args

    assert args[0]["$and"][0] is not query

    assert (
        args[0]["$and"][0]["animal_type"]["$in"]
        is not query["animal_type"]["$in"]
    )


# --------------------------------------------------
# Public bulk operation safety
# --------------------------------------------------

@pytest.mark.parametrize(
    "method",
    ["bulk_update", "bulk_delete"]
)
def test_bulk_operation_requires_confirmation(db, method):

    with pytest.raises(DatabaseValidationError):

        invoke_bulk_operation(db, method, QUERY)

    assert not db.collection.mock_calls


@pytest.mark.parametrize(
    "method",
    ["bulk_update", "bulk_delete"]
)
@pytest.mark.parametrize(
    "confirmation",
    [False, None, 1, "True", "yes"]
)
def test_public_bulk_rejects_invalid_confirmation(
    db,
    method,
    confirmation
):

    with pytest.raises(DatabaseValidationError):

        invoke_bulk_operation(
            db,
            method,
            QUERY,
            confirm=confirmation
        )

    assert not db.collection.mock_calls


@pytest.mark.parametrize(
    "method",
    ["bulk_update", "bulk_delete"]
)
@pytest.mark.parametrize(
    "query",
    [
        {},
        None,
        {"invalid_field": "Dog"},
        {"animal_type": {"$ne": "Dog"}},
        {"animal_type": {"$in": []}},
        {"$where": "return true"}
    ]
)
def test_public_bulk_rejects_invalid_query(
    db,
    method,
    query
):

    with pytest.raises(DatabaseValidationError):

        invoke_bulk_operation(
            db,
            method,
            query,
            confirm=True
        )

    assert not db.collection.mock_calls


@pytest.mark.parametrize(
    "changes",
    [
        None,
        {},
        {"_id": ObjectId()},
        {"age_upon_outcome_in_weeks": -1},
        {"$set": {"name": "Updated Name"}},
        {"invalid_field": "Dog"},
        {"location_lat": 91},
        {"location_long": -181}
    ]
)
def test_bulk_update_rejects_invalid_data(db, changes):

    with pytest.raises(DatabaseValidationError):

        db.bulk_update(
            QUERY,
            changes,
            confirm=True
        )

    assert not db.collection.mock_calls


@pytest.mark.parametrize(
    "method",
    ["bulk_update", "bulk_delete"]
)
def test_public_bulk_rejects_oversized_selection(
    db,
    method
):

    _, cursor = configure_selection(db, 101)

    with pytest.raises(DatabaseValidationError) as error:

        invoke_bulk_operation(
            db,
            method,
            QUERY,
            confirm=True
        )

    assert str(error.value) == (
        "Bulk operations cannot affect more than "
        "100 records at once."
    )

    cursor.limit.assert_called_once_with(101)

    assert_no_writes(db)


# --------------------------------------------------
# Public bulk operation database errors
# --------------------------------------------------

@pytest.mark.parametrize(
    "method",
    ["bulk_update", "bulk_delete"]
)
@pytest.mark.parametrize("error_type", ERROR_TYPES)
def test_public_bulk_selection_failure(
    db,
    method,
    error_type
):

    db.collection.find.side_effect = error_type(
        "Simulated sensitive selection error"
    )

    with pytest.raises(DatabaseOperationError) as error:

        invoke_bulk_operation(
            db,
            method,
            QUERY,
            confirm=True
        )

    assert str(error.value) == (
        "Unable to identify records for the bulk operation."
    )

    assert "sensitive" not in str(error.value)

    assert error.value.__suppress_context__ is True

    assert_no_writes(db)


@pytest.mark.parametrize("error_type", ERROR_TYPES)
@pytest.mark.parametrize(
    "method,write_method,expected_message",
    [
        (
            "bulk_update",
            "update_many",
            "Unable to update the selected animal records."
        ),
        (
            "bulk_delete",
            "delete_many",
            "Unable to delete the selected animal records."
        )
    ]
)
def test_public_bulk_write_failure(
    db,
    method,
    write_method,
    expected_message,
    error_type
):

    configure_selection(db, 3)

    database_method = getattr(
        db.collection,
        write_method
    )

    database_method.side_effect = error_type(
        "Simulated sensitive write error"
    )

    with pytest.raises(DatabaseOperationError) as error:

        invoke_bulk_operation(
            db,
            method,
            QUERY,
            confirm=True
        )

    assert str(error.value) == expected_message

    assert "sensitive" not in str(error.value)

    assert error.value.__suppress_context__ is True

    database_method.assert_called_once()