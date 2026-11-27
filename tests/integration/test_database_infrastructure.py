# Integration tests for the AnimalShelter class
import os
import pytest
from bson.objectid import ObjectId
from CRUD_Python_Module import AnimalShelter


pytestmark = pytest.mark.integration


def test_isolated_database_configuration(integration_db):

    assert integration_db.database.name == "aac_cs499_test"

    assert integration_db.collection.name.startswith(
        "animals_test_"
    )

    assert os.environ["MONGO_DATABASE"] == "aac_cs499_test"

    assert (
        os.environ["MONGO_COLLECTION"]
        == integration_db.collection.name
    )

    assert integration_db.client.admin.command("ping")["ok"] == 1


def test_new_collection_is_empty(integration_db):

    assert integration_db.collection.count_documents({}) == 0

    assert integration_db.read({}) == []


def test_synthetic_record_factory(animal_factory):

    first = animal_factory()
    second = animal_factory()

    assert first["animal_id"].startswith("TEST-")

    assert first["animal_id"] != second["animal_id"]

    assert first["animal_type"] == "Dog"

    assert first["age_upon_outcome_in_weeks"] == 52

    AnimalShelter._validate_write_data(
        first,
        require_complete=True
    )


def test_synthetic_record_overrides(animal_factory):

    record = animal_factory(
        animal_id="TEST-DUPLICATE",
        animal_type="Cat",
        breed="Domestic Shorthair Mix",
        name=None
    )

    assert record["animal_id"] == "TEST-DUPLICATE"

    assert record["animal_type"] == "Cat"

    assert record["breed"] == "Domestic Shorthair Mix"

    assert record["name"] is None

    AnimalShelter._validate_write_data(
        record,
        require_complete=True
    )


def test_live_record_creation(
    integration_db,
    animal_factory
):

    record = animal_factory()

    assert integration_db.create(record) is True

    assert integration_db.collection.count_documents({}) == 1

    results = integration_db.read({
        "animal_id": record["animal_id"]
    })

    assert len(results) == 1

    assert isinstance(results[0]["_id"], ObjectId)

    for field, value in record.items():

        assert results[0][field] == value

    assert "_id" not in record


def test_collection_isolation(integration_db):

    # Records created by previous tests must not be present.
    assert integration_db.collection.count_documents({}) == 0

    assert integration_db.read({}) == []