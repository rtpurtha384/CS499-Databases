# Automated integration tests for the bulk operations of the AnimalShelter class
from copy import deepcopy
import pytest
from CRUD_Python_Module import DatabaseValidationError

pytestmark = pytest.mark.integration

def seed_records(
    db,
    animal_factory,
    size,
    animal_type="Dog"
):
    # Insert synthetic records through the public CRUD API

    for _ in range(size):

        assert db.create(
            animal_factory(
                animal_type=animal_type
            )
        ) is True


def snapshot(db):
    """Retrieve documents in deterministic identifier order."""

    return list(
        db.collection.find({}).sort("_id", 1)
    )


def test_bulk_update_matching_records(
    integration_db,
    animal_factory
):
    seed_records(integration_db, animal_factory, 3)
    seed_records(integration_db, animal_factory, 2, "Cat")

    original_cats = integration_db.read({
        "animal_type": "Cat"
    })

    assert integration_db.bulk_update(
        {"animal_type": "Dog"},
        {"name": "Updated Dog"},
        confirm=True
    ) == 3

    dogs = integration_db.read({
        "animal_type": "Dog"
    })

    assert len(dogs) == 3

    assert all(
        record["name"] == "Updated Dog"
        for record in dogs
    )

    assert integration_db.read({
        "animal_type": "Cat"
    }) == original_cats

    assert integration_db.collection.count_documents({}) == 5


def test_bulk_delete_matching_records(
    integration_db,
    animal_factory
):
    seed_records(integration_db, animal_factory, 3)
    seed_records(integration_db, animal_factory, 2, "Cat")

    original_cats = integration_db.read({
        "animal_type": "Cat"
    })

    assert integration_db.bulk_delete(
        {"animal_type": "Dog"},
        confirm=True
    ) == 3

    assert integration_db.read({
        "animal_type": "Dog"
    }) == []

    assert integration_db.read({}) == original_cats


@pytest.mark.parametrize(
    "method",
    ["bulk_update", "bulk_delete"]
)
def test_bulk_operation_without_matches(
    integration_db,
    animal_factory,
    method
):
    seed_records(integration_db, animal_factory, 3)

    before = snapshot(integration_db)

    query = {"animal_type": "Cat"}

    if method == "bulk_update":

        result = integration_db.bulk_update(
            query,
            {"name": "Updated Cat"},
            confirm=True
        )

    else:

        result = integration_db.bulk_delete(
            query,
            confirm=True
        )

    assert result == 0

    assert snapshot(integration_db) == before


def test_bulk_update_unchanged_records(
    integration_db,
    animal_factory
):
    seed_records(integration_db, animal_factory, 3)

    before = snapshot(integration_db)

    assert integration_db.bulk_update(
        {"animal_type": "Dog"},
        {"name": "Integration Test Animal"},
        confirm=True
    ) == 0

    assert snapshot(integration_db) == before


@pytest.mark.parametrize(
    "method",
    ["bulk_update", "bulk_delete"]
)
def test_bulk_operation_at_maximum_size(
    integration_db,
    animal_factory,
    method
):
    seed_records(integration_db, animal_factory, 100)

    # Add a nonmatching document to verify preservation.
    seed_records(integration_db, animal_factory, 1, "Cat")

    original_cats = integration_db.read({
        "animal_type": "Cat"
    })

    query = {"animal_type": "Dog"}

    if method == "bulk_update":

        assert integration_db.bulk_update(
            query,
            {"name": "Maximum Batch Update"},
            confirm=True
        ) == 100

        dogs = integration_db.read(query)

        assert len(dogs) == 100

        assert all(
            record["name"] == "Maximum Batch Update"
            for record in dogs
        )

        assert integration_db.collection.count_documents({}) == 101

    else:

        assert integration_db.bulk_delete(
            query,
            confirm=True
        ) == 100

        assert integration_db.read(query) == []

        assert integration_db.collection.count_documents({}) == 1

    assert integration_db.read({
        "animal_type": "Cat"
    }) == original_cats


@pytest.mark.parametrize(
    "method",
    ["bulk_update", "bulk_delete"]
)
def test_bulk_operation_exceeding_maximum_size(
    integration_db,
    animal_factory,
    method
):
    seed_records(integration_db, animal_factory, 101)

    before = snapshot(integration_db)

    query = {"animal_type": "Dog"}

    with pytest.raises(
        DatabaseValidationError,
        match="cannot affect more than 100 records"
    ):

        if method == "bulk_update":

            integration_db.bulk_update(
                query,
                {"name": "Rejected Update"},
                confirm=True
            )

        else:

            integration_db.bulk_delete(
                query,
                confirm=True
            )

    # Verify complete document contents, not only counts.
    assert snapshot(integration_db) == before


def test_bulk_update_preserves_caller_inputs(
    integration_db,
    animal_factory
):
    seed_records(integration_db, animal_factory, 3)

    query = {
        "animal_type": {"$in": ["Dog", "Cat"]}
    }

    changes = {
        "name": "Updated Animal",
        "age_upon_outcome_in_weeks": 104
    }

    original_query = deepcopy(query)
    original_changes = deepcopy(changes)

    assert integration_db.bulk_update(
        query,
        changes,
        confirm=True
    ) == 3

    assert query == original_query

    assert changes == original_changes


def test_bulk_delete_preserves_caller_query(
    integration_db,
    animal_factory
):
    seed_records(integration_db, animal_factory, 3)

    query = {
        "animal_type": {"$in": ["Dog", "Cat"]}
    }

    original_query = deepcopy(query)

    assert integration_db.bulk_delete(
        query,
        confirm=True
    ) == 3

    assert query == original_query

    assert integration_db.read({}) == []