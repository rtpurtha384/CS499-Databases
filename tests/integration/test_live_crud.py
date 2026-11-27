# Automated integration tests for the AnimalShelter class
from copy import deepcopy
import pytest
from bson.objectid import ObjectId
from CRUD_Python_Module import DatabaseValidationError

pytestmark = pytest.mark.integration

def test_create_and_read_record(
    integration_db,
    animal_factory
):
    record = animal_factory()
    original = deepcopy(record)

    assert integration_db.create(record) is True

    results = integration_db.read({
        "animal_id": record["animal_id"]
    })

    assert len(results) == 1
    assert isinstance(results[0]["_id"], ObjectId)

    for field, value in original.items():
        assert results[0][field] == value

    assert record == original
    assert "_id" not in record


def test_read_multiple_records(
    integration_db,
    animal_factory
):
    for _ in range(3):
        assert integration_db.create(
            animal_factory()
        ) is True

    assert len(integration_db.read({})) == 3

    assert len(integration_db.read({
        "animal_type": "Dog"
    })) == 3


def test_read_nonmatching_query(integration_db):

    assert integration_db.read({
        "animal_id": "TEST-NONEXISTENT"
    }) == []


@pytest.mark.parametrize(
    "use_string_id",
    [False, True]
)
def test_update_single_record(
    integration_db,
    animal_factory,
    use_string_id
):
    record = animal_factory()

    assert integration_db.create(record) is True

    stored = integration_db.read({
        "animal_id": record["animal_id"]
    })[0]

    record_id = stored["_id"]

    identifier = (
        str(record_id)
        if use_string_id
        else record_id
    )

    changes = {
        "name": "Updated Integration Animal",
        "age_upon_outcome_in_weeks": 78
    }

    original_changes = deepcopy(changes)

    assert integration_db.update(
        identifier,
        changes
    ) == 1

    updated = integration_db.read({
        "_id": record_id
    })[0]

    assert updated["name"] == changes["name"]

    assert updated["age_upon_outcome_in_weeks"] == 78

    assert updated["breed"] == record["breed"]

    assert updated["animal_id"] == record["animal_id"]

    assert updated["_id"] == record_id

    assert changes == original_changes

    assert integration_db.collection.count_documents({}) == 1


def test_update_nonexistent_record(integration_db):

    assert integration_db.update(
        ObjectId(),
        {"name": "Nonexistent Animal"}
    ) == 0

    assert integration_db.collection.count_documents({}) == 0


def test_update_unchanged_record(
    integration_db,
    animal_factory
):
    record = animal_factory()

    integration_db.create(record)

    stored = integration_db.read({})[0]

    assert integration_db.update(
        stored["_id"],
        {"name": record["name"]}
    ) == 0

    assert integration_db.read({})[0] == stored


@pytest.mark.parametrize(
    "use_string_id",
    [False, True]
)
def test_delete_single_record(
    integration_db,
    animal_factory,
    use_string_id
):
    integration_db.create(animal_factory())

    stored = integration_db.read({})[0]

    identifier = (
        str(stored["_id"])
        if use_string_id
        else stored["_id"]
    )

    assert integration_db.delete(identifier) == 1

    assert integration_db.read({}) == []


def test_delete_nonexistent_record(
    integration_db,
    animal_factory
):
    integration_db.create(animal_factory())

    before = integration_db.read({})

    assert integration_db.delete(ObjectId()) == 0

    assert integration_db.read({}) == before


def test_update_duplicate_animal_id(
    integration_db,
    animal_factory
):
    shared_id = "TEST-DUPLICATE"

    for name in ["First", "Second", "Third"]:

        integration_db.create(
            animal_factory(
                animal_id=shared_id,
                name=name
            )
        )

    records = integration_db.read({
        "animal_id": shared_id
    })

    assert len(records) == 3

    target = next(
        record for record in records
        if record["name"] == "Second"
    )

    assert integration_db.update(
        target["_id"],
        {"name": "Updated Second"}
    ) == 1

    results = integration_db.read({
        "animal_id": shared_id
    })

    assert len(results) == 3

    assert {record["name"] for record in results} == {
        "First",
        "Updated Second",
        "Third"
    }


def test_delete_duplicate_animal_id(
    integration_db,
    animal_factory
):
    shared_id = "TEST-DUPLICATE"

    for name in ["First", "Second", "Third"]:

        integration_db.create(
            animal_factory(
                animal_id=shared_id,
                name=name
            )
        )

    records = integration_db.read({
        "animal_id": shared_id
    })

    target = next(
        record for record in records
        if record["name"] == "Second"
    )

    assert integration_db.delete(target["_id"]) == 1

    remaining = integration_db.read({
        "animal_id": shared_id
    })

    assert len(remaining) == 2

    assert {record["name"] for record in remaining} == {
        "First",
        "Third"
    }


def test_invalid_create_preserves_collection(
    integration_db,
    animal_factory
):
    integration_db.create(animal_factory())

    before = integration_db.read({})

    with pytest.raises(DatabaseValidationError):

        integration_db.create({
            "animal_id": "TEST-INCOMPLETE"
        })

    assert integration_db.read({}) == before