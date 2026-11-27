# Integration test fixtures for the AnimalShelter class
from uuid import uuid4

import pytest

from CRUD_Python_Module import AnimalShelter


TEST_MONGO_URI = "mongodb://localhost:27017/"
TEST_DATABASE_NAME = "aac_cs499_test"
TEST_COLLECTION_PREFIX = "animals_test_"


@pytest.fixture
def integration_db(monkeypatch):
    """Provide an isolated MongoDB collection for one test."""

    collection_name = (
        TEST_COLLECTION_PREFIX + uuid4().hex
    )

    # Temporarily override the application configuration.
    monkeypatch.setenv(
        "MONGO_URI",
        TEST_MONGO_URI
    )

    monkeypatch.setenv(
        "MONGO_DATABASE",
        TEST_DATABASE_NAME
    )

    monkeypatch.setenv(
        "MONGO_COLLECTION",
        collection_name
    )

    db = AnimalShelter()

    safe_namespace = False

    try:

        # Verify the namespace before allowing any writes.
        if (
            db.database.name != TEST_DATABASE_NAME
            or db.collection.name != collection_name
            or not collection_name.startswith(
                TEST_COLLECTION_PREFIX
            )
        ):
            pytest.fail(
                "Unsafe integration test database configuration."
            )

        safe_namespace = True

        # Ensure the generated collection does not already exist.
        if collection_name in db.database.list_collection_names():

            safe_namespace = False

            pytest.fail(
                "Integration test collection already exists."
            )

        # Explicitly create the isolated test collection.
        db.database.create_collection(collection_name)

        assert db.collection.count_documents({}) == 0

        # Provide the database access layer to the test.
        yield db

    finally:

        try:

            # Remove only the collection assigned to this test.
            if (
                safe_namespace
                and db.database.name == TEST_DATABASE_NAME
                and db.collection.name == collection_name
                and collection_name.startswith(
                    TEST_COLLECTION_PREFIX
                )
            ):
                db.collection.drop()

        finally:

            db.close()


@pytest.fixture
def animal_factory():
    """Generate synthetic animal records for integration tests."""

    def make_animal(
        animal_id=None,
        **overrides
    ):

        record = {
            "animal_id": (
                animal_id
                if animal_id is not None
                else f"TEST-{uuid4().hex}"
            ),
            "animal_type": "Dog",
            "breed": "German Shepherd",
            "sex_upon_outcome": "Intact Male",
            "age_upon_outcome_in_weeks": 52,
            "name": "Integration Test Animal",
            "location_lat": 30.75,
            "location_long": -97.48
        }

        record.update(overrides)

        return record

    return make_animal
