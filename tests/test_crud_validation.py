# Automated tests for integrated CRUD validation and behavior
from copy import deepcopy
from unittest.mock import Mock

import pytest

from bson.objectid import ObjectId

from CRUD_Python_Module import (
    AnimalShelter,
    DatabaseValidationError
)


@pytest.fixture
def db():
    """Create an isolated CRUD instance with a mocked collection."""

    instance = AnimalShelter.__new__(AnimalShelter)
    instance.collection = Mock()

    return instance


@pytest.fixture
def valid_record():
    """Provide a valid animal record for create operations."""

    return {
        "animal_id": "A123456",
        "animal_type": "Dog",
        "breed": "German Shepherd",
        "sex_upon_outcome": "Intact Male",
        "age_upon_outcome_in_weeks": 52
    }


@pytest.mark.parametrize(
    "method,args",
    [
        # Invalid create operations.
        ("create", (None,)),
        ("create", ({},)),
        ("create", ({"name": "Max"},)),

        # Invalid read operations.
        ("read", (None,)),
        ("read", ({"invalid_field": "Dog"},)),
        ("read", ({"animal_type": {"$ne": "Dog"}},)),
        ("read", ({"age_upon_outcome_in_weeks": "52"},)),

        # Invalid update operations.
        ("update", ({}, {"name": "Max"})),
        ("update", ({"animal_id": "A123456"}, {})),
        (
            "update",
            (
                {"animal_id": "A123456"},
                {"age_upon_outcome_in_weeks": -7}
            )
        ),
        (
            "update",
            (
                {"animal_id": "A123456"},
                {"_id": ObjectId()}
            )
        ),
        (
            "update",
            (
                {"animal_id": "A123456"},
                {"$set": {"name": "Max"}}
            )
        ),

        # Invalid delete operations.
        ("delete", ({},)),
        ("delete", (None,)),
        ("delete", ({"animal_type": {"$ne": "Dog"}},)),
        ("delete", ({"invalid_field": "Dog"},))
    ]
)
def test_invalid_crud_requests(db, method, args):
    """Verify invalid requests never reach the database."""

    operation = getattr(db, method)

    with pytest.raises(DatabaseValidationError):
        operation(*args)

    assert not db.collection.mock_calls


def test_valid_create(db, valid_record):
    """Verify valid records are submitted to insert_one."""

    db.collection.insert_one.return_value = Mock(
        inserted_id=ObjectId()
    )

    assert db.create(valid_record) is True

    db.collection.insert_one.assert_called_once_with(
        valid_record
    )


def test_create_preserves_input(db, valid_record):
    """Verify insertion does not modify the caller's dictionary."""

    original_record = deepcopy(valid_record)
    generated_id = ObjectId()

    def simulated_insert(document):

        document["_id"] = generated_id

        return Mock(inserted_id=generated_id)

    db.collection.insert_one.side_effect = simulated_insert

    assert db.create(valid_record) is True
    assert valid_record == original_record
    assert "_id" not in valid_record

    submitted_record = (
        db.collection.insert_one.call_args.args[0]
    )

    assert submitted_record is not valid_record
    assert submitted_record["_id"] == generated_id


def test_valid_read(db):
    """Verify a valid query reaches the find method."""

    query = {"animal_type": "Dog"}

    expected_records = [
        {"animal_type": "Dog", "name": "Max"}
    ]

    db.collection.find.return_value = iter(
        expected_records
    )

    assert db.read(query) == expected_records

    db.collection.find.assert_called_once_with(query)


def test_empty_read_query(db):
    """Verify empty queries remain supported for reads."""

    db.collection.find.return_value = iter([
        {"animal_type": "Dog"},
        {"animal_type": "Cat"}
    ])

    assert len(db.read({})) == 2

    db.collection.find.assert_called_once_with({})


def test_read_no_matching_records(db):
    """Verify a successful query can return an empty list."""

    query = {"animal_id": "NONEXISTENT"}

    db.collection.find.return_value = iter([])

    assert db.read(query) == []

    db.collection.find.assert_called_once_with(query)


def test_valid_update(db):
    """Verify valid update data reaches update_many."""

    query = {"animal_id": "A123456"}
    changes = {"name": "Max"}

    db.collection.update_many.return_value = Mock(
        modified_count=1
    )

    assert db.update(query, changes) == 1

    db.collection.update_many.assert_called_once_with(
        query,
        {"$set": changes}
    )


def test_update_no_modifications(db):
    """Verify updates without modifications return zero."""

    query = {"animal_id": "A123456"}
    changes = {"name": "Max"}

    db.collection.update_many.return_value = Mock(
        modified_count=0
    )

    assert db.update(query, changes) == 0

    db.collection.update_many.assert_called_once_with(
        query,
        {"$set": changes}
    )


def test_valid_delete(db):
    """Verify a valid deletion query reaches delete_many."""

    query = {"animal_id": "A123456"}

    db.collection.delete_many.return_value = Mock(
        deleted_count=1
    )

    assert db.delete(query) == 1

    db.collection.delete_many.assert_called_once_with(
        query
    )


def test_delete_no_matching_records(db):
    """Verify deletion without matching records returns zero."""

    query = {"animal_id": "NONEXISTENT"}

    db.collection.delete_many.return_value = Mock(
        deleted_count=0
    )

    assert db.delete(query) == 0

    db.collection.delete_many.assert_called_once_with(
        query
    )


def test_update_preserves_input(db):
    """Verify updating does not modify supplied dictionaries."""

    query = {"animal_id": "A123456"}
    changes = {"name": "Max"}

    original_query = deepcopy(query)
    original_changes = deepcopy(changes)

    db.collection.update_many.return_value = Mock(
        modified_count=1
    )

    assert db.update(query, changes) == 1

    assert query == original_query
    assert changes == original_changes