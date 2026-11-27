# Automated tests for the single-record safety features of the AnimalShelter class
from copy import deepcopy
from unittest.mock import Mock

import pytest
from bson.objectid import ObjectId

from CRUD_Python_Module import (
    AnimalShelter,
    DatabaseValidationError
)


RECORD_ID = ObjectId("507f1f77bcf86cd799439011")


@pytest.fixture
def db():
    shelter = AnimalShelter.__new__(AnimalShelter)
    shelter.collection = Mock()
    return shelter


@pytest.mark.parametrize(
    "record_id",
    [
        RECORD_ID,
        str(RECORD_ID),
        str(RECORD_ID).upper(),
        "507F1f77BCf86cd799439011"
    ]
)
def test_update_normalizes_identifier(db, record_id):

    changes = {"name": "Max"}

    db.collection.update_one.return_value = Mock(
        modified_count=1
    )

    assert db.update(record_id, changes) == 1

    db.collection.update_one.assert_called_once_with(
        {"_id": RECORD_ID},
        {"$set": changes},
        upsert=False
    )

    db.collection.update_many.assert_not_called()


@pytest.mark.parametrize(
    "record_id",
    [
        RECORD_ID,
        str(RECORD_ID),
        str(RECORD_ID).upper(),
        "507F1f77BCf86cd799439011"
    ]
)
def test_delete_normalizes_identifier(db, record_id):

    db.collection.delete_one.return_value = Mock(
        deleted_count=1
    )

    assert db.delete(record_id) == 1

    db.collection.delete_one.assert_called_once_with(
        {"_id": RECORD_ID}
    )

    db.collection.delete_many.assert_not_called()


@pytest.mark.parametrize(
    "record_id",
    [
        None,
        "",
        {},
        {"animal_type": "Dog"},
        {"_id": RECORD_ID},
        {"$ne": None},
        "A123456",
        "g" * 24,
        [RECORD_ID],
        True
    ]
)
def test_update_rejects_unsafe_identifier(db, record_id):

    with pytest.raises(DatabaseValidationError):
        db.update(record_id, {"name": "Max"})

    assert not db.collection.mock_calls


@pytest.mark.parametrize(
    "record_id",
    [
        None,
        "",
        {},
        {"animal_type": "Dog"},
        {"_id": RECORD_ID},
        {"$ne": None},
        "A123456",
        "g" * 24,
        [RECORD_ID],
        True
    ]
)
def test_delete_rejects_unsafe_identifier(db, record_id):

    with pytest.raises(DatabaseValidationError):
        db.delete(record_id)

    assert not db.collection.mock_calls


@pytest.mark.parametrize(
    "changes",
    [
        None,
        {},
        {"_id": ObjectId()},
        {"age_upon_outcome_in_weeks": -7},
        {"$set": {"name": "Max"}},
        {"invalid_field": "Max"},
        {"location_lat": 91},
        {"location_long": -181}
    ]
)
def test_update_rejects_invalid_data(db, changes):

    with pytest.raises(DatabaseValidationError):
        db.update(RECORD_ID, changes)

    assert not db.collection.mock_calls


@pytest.mark.parametrize(
    "modified_count",
    [0, 1]
)
def test_update_returns_modified_count(db, modified_count):

    db.collection.update_one.return_value = Mock(
        modified_count=modified_count
    )

    assert db.update(
        RECORD_ID,
        {"name": "Max"}
    ) == modified_count


@pytest.mark.parametrize(
    "deleted_count",
    [0, 1]
)
def test_delete_returns_deleted_count(db, deleted_count):

    db.collection.delete_one.return_value = Mock(
        deleted_count=deleted_count
    )

    assert db.delete(RECORD_ID) == deleted_count


def test_update_preserves_original_data(db):

    changes = {
        "name": "Max",
        "age_upon_outcome_in_weeks": 52
    }

    original = deepcopy(changes)

    db.collection.update_one.return_value = Mock(
        modified_count=1
    )

    db.update(RECORD_ID, changes)

    assert changes == original


def test_update_never_creates_missing_record(db):

    db.collection.update_one.return_value = Mock(
        matched_count=0,
        modified_count=0
    )

    assert db.update(RECORD_ID, {"name": "Max"}) == 0

    db.collection.update_one.assert_called_once_with(
        {"_id": RECORD_ID},
        {"$set": {"name": "Max"}},
        upsert=False
    )

    db.collection.insert_one.assert_not_called()
    db.collection.update_many.assert_not_called()


def test_standard_operations_never_use_bulk_methods(db):

    db.collection.update_one.return_value = Mock(
        modified_count=1
    )

    db.collection.delete_one.return_value = Mock(
        deleted_count=1
    )

    db.update(RECORD_ID, {"name": "Max"})
    db.delete(RECORD_ID)

    db.collection.update_many.assert_not_called()
    db.collection.delete_many.assert_not_called()

    assert db.collection.update_one.call_count == 1
    assert db.collection.delete_one.call_count == 1