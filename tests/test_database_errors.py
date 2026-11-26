# Automated tests for sanitized database operation errors
from unittest.mock import Mock

import pytest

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


@pytest.fixture
def db():
    """Create an isolated CRUD instance with a mocked collection."""

    instance = AnimalShelter.__new__(AnimalShelter)
    instance.collection = Mock()

    return instance


BASE_RECORD = {
    "animal_id": "A123456",
    "animal_type": "Dog",
    "breed": "German Shepherd",
    "sex_upon_outcome": "Intact Male",
    "age_upon_outcome_in_weeks": 52
}


@pytest.mark.parametrize(
    "method,collection_method,args,expected_message",
    [
        (
            "create",
            "insert_one",
            (BASE_RECORD.copy(),),
            "Unable to create the animal record."
        ),
        (
            "read",
            "find",
            ({"animal_id": "A123456"},),
            "Unable to retrieve animal records."
        ),
        (
            "update",
            "update_many",
            (
                {"animal_id": "A123456"},
                {"name": "Max"}
            ),
            "Unable to update animal records."
        ),
        (
            "delete",
            "delete_many",
            ({"animal_id": "A123456"},),
            "Unable to delete animal records."
        )
    ]
)
@pytest.mark.parametrize(
    "error_type",
    [
        PyMongoError,
        OperationFailure,
        AutoReconnect
    ]
)
def test_database_operation_errors(
    db,
    method,
    collection_method,
    args,
    expected_message,
    error_type
):
    """Verify database failures produce sanitized exceptions."""

    database_method = getattr(
        db.collection,
        collection_method
    )

    database_method.side_effect = error_type(
        "Simulated sensitive database error"
    )

    operation = getattr(db, method)

    with pytest.raises(DatabaseOperationError) as error:

        operation(*args)

    assert str(error.value) == expected_message

    assert "sensitive" not in str(error.value)

    assert error.value.__suppress_context__ is True

    database_method.assert_called_once()


def test_cursor_iteration_failure(db):
    """Verify failures during cursor iteration are handled."""

    def failing_cursor():

        yield {"animal_type": "Dog"}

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
    """Verify validation errors are not treated as database errors."""

    db.collection.find.side_effect = PyMongoError(
        "Database operation should not execute"
    )

    with pytest.raises(DatabaseValidationError):

        db.read({"invalid_field": "Dog"})

    db.collection.find.assert_not_called()


def test_empty_read_result_is_not_an_error(db):
    """Verify a successful empty result remains distinguishable."""

    db.collection.find.return_value = iter([])

    result = db.read({
        "animal_id": "NONEXISTENT"
    })

    assert result == []