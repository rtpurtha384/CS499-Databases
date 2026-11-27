# Automated tests for sanitized database operation errors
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
    DatabaseOperationError,
    DatabaseValidationError
)


RECORD_ID = ObjectId("507f1f77bcf86cd799439011")

VALID_RECORD = {
    "animal_id": "A123456",
    "animal_type": "Dog",
    "breed": "Labrador Retriever Mix",
    "sex_upon_outcome": "Intact Female",
    "age_upon_outcome_in_weeks": 52
}


@pytest.fixture
def db():
    shelter = AnimalShelter.__new__(AnimalShelter)
    shelter.collection = Mock()
    return shelter


@pytest.mark.parametrize(
    "error_type",
    [
        PyMongoError,
        OperationFailure,
        AutoReconnect
    ]
)
@pytest.mark.parametrize(
    "method,collection_method,args,expected_message",
    [
        (
            "create",
            "insert_one",
            (VALID_RECORD,),
            "Unable to create the animal record."
        ),
        (
            "read",
            "find",
            ({"animal_type": "Dog"},),
            "Unable to retrieve animal records."
        ),
        (
            "update",
            "update_one",
            (RECORD_ID, {"name": "Max"}),
            "Unable to update the animal record."
        ),
        (
            "delete",
            "delete_one",
            (RECORD_ID,),
            "Unable to delete the animal record."
        )
    ]
)
def test_database_operation_failure(
    db,
    error_type,
    method,
    collection_method,
    args,
    expected_message
):

    database_method = getattr(
        db.collection,
        collection_method
    )

    database_method.side_effect = error_type(
        "Simulated sensitive database error"
    )

    with pytest.raises(DatabaseOperationError) as error:
        getattr(db, method)(*args)

    assert str(error.value) == expected_message
    assert "sensitive" not in str(error.value)
    assert error.value.__suppress_context__ is True

    database_method.assert_called_once()


def test_cursor_iteration_failure(db):

    def failing_cursor():

        yield VALID_RECORD.copy()

        raise AutoReconnect(
            "Simulated sensitive cursor error"
        )

    db.collection.find.return_value = failing_cursor()

    with pytest.raises(DatabaseOperationError) as error:
        db.read({"animal_type": "Dog"})

    assert str(error.value) == (
        "Unable to retrieve animal records."
    )

    assert "sensitive" not in str(error.value)
    assert error.value.__suppress_context__ is True


def test_validation_failure_remains_distinct(db):

    with pytest.raises(DatabaseValidationError):
        db.read({"invalid_field": "Dog"})

    assert not db.collection.mock_calls


def test_empty_read_result_is_not_an_error(db):

    db.collection.find.return_value = []

    assert db.read({"animal_id": "NONEXISTENT"}) == []