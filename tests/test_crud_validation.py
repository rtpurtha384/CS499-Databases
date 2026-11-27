# Automated tests for integrated CRUD validation and behavior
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


@pytest.fixture
def valid_record():
    return {
        "animal_id": "A123456",
        "animal_type": "Dog",
        "breed": "Labrador Retriever Mix",
        "sex_upon_outcome": "Intact Female",
        "age_upon_outcome_in_weeks": 52
    }


@pytest.mark.parametrize(
    "method,args",
    [
        ("create", (None,)),
        ("create", ({},)),
        ("create", ({"animal_id": "A123456"},)),
        ("read", (None,)),
        ("read", ({"unknown_field": "Dog"},)),
        ("read", ({"animal_type": {"$ne": "Dog"}},)),
        ("read", ({"age_upon_outcome_in_weeks": "52"},)),
        ("update", ({}, {"name": "Max"})),
        ("update", (RECORD_ID, {})),
        (
            "update",
            (RECORD_ID, {"age_upon_outcome_in_weeks": -1})
        ),
        ("update", (RECORD_ID, {"_id": ObjectId()})),
        ("update", (RECORD_ID, {"$set": {"name": "Max"}})),
        ("delete", ({},)),
        ("delete", (None,)),
        ("delete", ({"animal_type": {"$ne": "Dog"}},)),
        ("delete", ({"unknown_field": "Dog"},))
    ]
)
def test_invalid_crud_request(db, method, args):

    with pytest.raises(DatabaseValidationError):
        getattr(db, method)(*args)

    assert not db.collection.mock_calls


def test_valid_create(db, valid_record):

    db.collection.insert_one.return_value = Mock(
        inserted_id=RECORD_ID
    )

    assert db.create(valid_record) is True

    db.collection.insert_one.assert_called_once_with(
        valid_record
    )


def test_create_preserves_input(db, valid_record):

    original = deepcopy(valid_record)

    def simulate_insert(data):
        data["_id"] = RECORD_ID
        return Mock(inserted_id=RECORD_ID)

    db.collection.insert_one.side_effect = simulate_insert

    assert db.create(valid_record) is True
    assert valid_record == original
    assert "_id" not in valid_record


def test_valid_read(db, valid_record):

    query = {"animal_type": "Dog"}

    db.collection.find.return_value = [valid_record]

    assert db.read(query) == [valid_record]

    db.collection.find.assert_called_once_with(query)


def test_empty_read_query(db, valid_record):

    db.collection.find.return_value = [valid_record]

    assert db.read({}) == [valid_record]

    db.collection.find.assert_called_once_with({})


def test_read_no_matching_records(db):

    db.collection.find.return_value = []

    assert db.read({"animal_id": "NONEXISTENT"}) == []


def test_valid_update(db):

    changes = {"name": "Max"}

    db.collection.update_one.return_value = Mock(
        modified_count=1
    )

    assert db.update(RECORD_ID, changes) == 1

    db.collection.update_one.assert_called_once_with(
        {"_id": RECORD_ID},
        {"$set": changes},
        upsert=False
    )

    db.collection.update_many.assert_not_called()


def test_update_no_modifications(db):

    db.collection.update_one.return_value = Mock(
        modified_count=0
    )

    assert db.update(RECORD_ID, {"name": "Max"}) == 0


def test_valid_delete(db):

    db.collection.delete_one.return_value = Mock(
        deleted_count=1
    )

    assert db.delete(RECORD_ID) == 1

    db.collection.delete_one.assert_called_once_with(
        {"_id": RECORD_ID}
    )

    db.collection.delete_many.assert_not_called()


def test_delete_no_matching_records(db):

    db.collection.delete_one.return_value = Mock(
        deleted_count=0
    )

    assert db.delete(RECORD_ID) == 0


def test_update_preserves_input(db):

    changes = {"name": "Max"}
    original = deepcopy(changes)

    db.collection.update_one.return_value = Mock(
        modified_count=1
    )

    assert db.update(RECORD_ID, changes) == 1
    assert changes == original