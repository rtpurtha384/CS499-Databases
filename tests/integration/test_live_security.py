# Automated integration tests for the security and validation features of the AnimalShelter class
from unittest.mock import patch
import pytest
from bson.objectid import ObjectId
from CRUD_Python_Module import (
    DatabaseValidationError,
    DatabaseConfigurationError,
    DatabaseConnectionError,
    AnimalShelter
)


pytestmark = pytest.mark.integration


def snapshot(db):

    return list(
        db.collection.find({}).sort("_id", 1)
    )


@pytest.fixture
def populated_db(integration_db, animal_factory):

    for _ in range(3):

        assert integration_db.create(
            animal_factory()
        ) is True

    assert integration_db.create(
        animal_factory(
            animal_type="Cat",
            breed="Domestic Shorthair Mix"
        )
    ) is True

    return integration_db


@pytest.mark.parametrize(
    "query",
    [
        {"$where": "return true"},
        {"animal_type": {"$ne": "Dog"}},
        {"animal_type": {"$regex": ".*"}},
        {"animal_type": {"$exists": True}},
        {"$or": [{"animal_type": "Dog"}]},
        {"invalid_field": "Dog"},
        {"animal_type.value": "Dog"}
    ]
)
def test_unsupported_read_queries(
    populated_db,
    query
):
    before = snapshot(populated_db)

    with pytest.raises(DatabaseValidationError):

        populated_db.read(query)

    assert snapshot(populated_db) == before


@pytest.mark.parametrize(
    "record_id",
    [
        {},
        None,
        {"animal_type": "Dog"},
        {"$ne": None},
        "TEST-ANIMAL-ID",
        ""
    ]
)
def test_invalid_single_record_update(
    populated_db,
    record_id
):
    before = snapshot(populated_db)

    with pytest.raises(DatabaseValidationError):

        populated_db.update(
            record_id,
            {"name": "Rejected Update"}
        )

    assert snapshot(populated_db) == before


@pytest.mark.parametrize(
    "record_id",
    [
        {},
        None,
        {"animal_type": "Dog"},
        {"$ne": None},
        "TEST-ANIMAL-ID",
        ""
    ]
)
def test_invalid_single_record_delete(
    populated_db,
    record_id
):
    before = snapshot(populated_db)

    with pytest.raises(DatabaseValidationError):

        populated_db.delete(record_id)

    assert snapshot(populated_db) == before


@pytest.mark.parametrize(
    "changes",
    [
        {"_id": ObjectId()},
        {"$set": {"name": "Rejected"}},
        {"invalid_field": "Rejected"},
        {"age_upon_outcome_in_weeks": -1},
        {"location_lat": 91},
        {"location_long": -181},
        {"name": ""},
        {"age_upon_outcome_in_weeks": float("nan")}
    ]
)
def test_invalid_update_data(
    populated_db,
    changes
):
    before = snapshot(populated_db)

    record_id = before[0]["_id"]

    with pytest.raises(DatabaseValidationError):

        populated_db.update(record_id, changes)

    assert snapshot(populated_db) == before


@pytest.mark.parametrize(
    "method",
    ["bulk_update", "bulk_delete"]
)
@pytest.mark.parametrize(
    "confirmation",
    [False, None, 1, "True"]
)
def test_invalid_bulk_confirmation(
    populated_db,
    method,
    confirmation
):
    before = snapshot(populated_db)

    query = {"animal_type": "Dog"}

    with pytest.raises(DatabaseValidationError):

        if method == "bulk_update":

            populated_db.bulk_update(
                query,
                {"name": "Rejected Update"},
                confirm=confirmation
            )

        else:

            populated_db.bulk_delete(
                query,
                confirm=confirmation
            )

    assert snapshot(populated_db) == before


@pytest.mark.parametrize(
    "method",
    ["bulk_update", "bulk_delete"]
)
@pytest.mark.parametrize(
    "query",
    [
        {},
        {"$where": "return true"},
        {"animal_type": {"$ne": "Dog"}},
        {"animal_type": {"$regex": ".*"}}
    ]
)
def test_unsafe_bulk_queries(
    populated_db,
    method,
    query
):
    before = snapshot(populated_db)

    with pytest.raises(DatabaseValidationError):

        if method == "bulk_update":

            populated_db.bulk_update(
                query,
                {"name": "Rejected Update"},
                confirm=True
            )

        else:

            populated_db.bulk_delete(
                query,
                confirm=True
            )

    assert snapshot(populated_db) == before


def test_bulk_update_invalid_data(populated_db):

    before = snapshot(populated_db)

    with pytest.raises(DatabaseValidationError):

        populated_db.bulk_update(
            {"animal_type": "Dog"},
            {"_id": ObjectId()},
            confirm=True
        )

    assert snapshot(populated_db) == before


def test_missing_database_configuration(
    integration_db,
    monkeypatch
):
    monkeypatch.setenv("MONGO_DATABASE", "")

    with pytest.raises(DatabaseConfigurationError):

        AnimalShelter()


def test_invalid_connection_configuration(
    integration_db,
    monkeypatch
):
    monkeypatch.setenv(
        "MONGO_URI",
        "invalid-mongodb-uri"
    )

    with pytest.raises(DatabaseConnectionError) as error:

        AnimalShelter()

    assert "invalid-mongodb-uri" not in str(error.value)

    assert error.value.__suppress_context__ is True


def test_bulk_update_rechecks_selection_criteria(
    populated_db
):
    query = {"animal_type": "Dog"}

    original_selection = (
        populated_db._get_bulk_record_ids
    )

    selected = original_selection(query)

    target_id = selected[0]

    def selection_with_changed_record(criteria):

        identifiers = original_selection(criteria)

        # Simulate a document changing after selection.
        populated_db.collection.update_one(
            {"_id": target_id},
            {"$set": {"animal_type": "Cat"}}
        )

        return identifiers

    with patch.object(
        populated_db,
        "_get_bulk_record_ids",
        side_effect=selection_with_changed_record
    ):

        assert populated_db.bulk_update(
            query,
            {"name": "Updated Dog"},
            confirm=True
        ) == 2

    target = populated_db.read({
        "_id": target_id
    })[0]

    assert target["animal_type"] == "Cat"

    assert target["name"] == "Integration Test Animal"


def test_bulk_delete_rechecks_selection_criteria(
    populated_db
):
    query = {"animal_type": "Dog"}

    original_selection = (
        populated_db._get_bulk_record_ids
    )

    selected = original_selection(query)

    target_id = selected[0]

    def selection_with_changed_record(criteria):

        identifiers = original_selection(criteria)

        # Simulate a document changing after selection.
        populated_db.collection.update_one(
            {"_id": target_id},
            {"$set": {"animal_type": "Cat"}}
        )

        return identifiers

    with patch.object(
        populated_db,
        "_get_bulk_record_ids",
        side_effect=selection_with_changed_record
    ):

        assert populated_db.bulk_delete(
            query,
            confirm=True
        ) == 2

    assert len(populated_db.read({
        "_id": target_id
    })) == 1

    assert populated_db.collection.count_documents({}) == 2


@pytest.mark.parametrize(
    "method",
    ["bulk_update", "bulk_delete"]
)
def test_bulk_operation_excludes_new_matches(
    populated_db,
    animal_factory,
    method
):
    query = {"animal_type": "Dog"}

    original_selection = (
        populated_db._get_bulk_record_ids
    )

    new_record = animal_factory(
        name="New Matching Animal"
    )

    def selection_with_new_record(criteria):

        identifiers = original_selection(criteria)

        # Simulate a new matching record being inserted
        # after the original selection was completed.
        assert populated_db.create(new_record) is True

        return identifiers

    with patch.object(
        populated_db,
        "_get_bulk_record_ids",
        side_effect=selection_with_new_record
    ):

        if method == "bulk_update":

            assert populated_db.bulk_update(
                query,
                {"name": "Updated Dog"},
                confirm=True
            ) == 3

        else:

            assert populated_db.bulk_delete(
                query,
                confirm=True
            ) == 3

    results = populated_db.read({
        "animal_id": new_record["animal_id"]
    })

    assert len(results) == 1

    assert results[0]["name"] == "New Matching Animal"

    assert results[0]["animal_type"] == "Dog"
